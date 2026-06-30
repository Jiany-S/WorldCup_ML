"""Provider-neutral event-data validation helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from wc26.features.player_data import COVERAGE_COLUMNS


EVENT_REQUIRED_COLUMNS = (
    "match_id",
    "date",
    "team",
    "opponent",
    "player",
    "event_type",
    "period",
    "timestamp_seconds",
    "x",
    "y",
    "end_x",
    "end_y",
    "outcome",
    "body_part",
    "is_shot",
    "is_goal",
    "source",
)
EVENT_OPTIONAL_COLUMNS = (
    "shot_type",
    "assist_type",
    "under_pressure",
    "play_pattern",
    "possession_id",
    "competition",
    "provider_match_id",
    "provider_event_id",
)
TEMPLATE_MARKERS = ("example", "template", "placeholder")
TEMPLATE_SCAN_MAX_CELLS = 20_000


def looks_like_template(df: pd.DataFrame, path: str | Path | None = None) -> bool:
    """Return true when event data appears to contain template/example rows."""
    if path is not None:
        path_text = Path(path).as_posix().lower()
        if "/data/templates/" in path_text or path_text.endswith("_template.csv"):
            return True
    if df.empty:
        return False
    sample = _template_scan_sample(df)
    marker_pattern = "|".join(TEMPLATE_MARKERS)
    for column in sample.columns:
        values = sample[column].dropna()
        if values.empty:
            continue
        text = values.astype("string").str.lower()
        if text.str.contains(marker_pattern, regex=True).any():
            return True
    return False


def _template_scan_sample(df: pd.DataFrame, max_cells: int = TEMPLATE_SCAN_MAX_CELLS) -> pd.DataFrame:
    """Return a bounded row sample for template detection without stacking a full frame."""
    if df.empty or len(df.columns) == 0:
        return df.head(0)
    total_cells = len(df) * len(df.columns)
    if total_cells <= max_cells:
        return df
    max_rows = max(1, max_cells // len(df.columns))
    return df.head(max_rows)


def _coverage_row(
    *,
    entity_type: str,
    entity_name: str,
    source: str,
    expected_fields: Iterable[str],
    present_fields: Iterable[str],
    missing_fields: Iterable[str],
    coverage_score: float,
    blocking_for_report: bool,
    notes: str,
) -> dict[str, object]:
    return {
        "entity_type": entity_type,
        "entity_name": entity_name,
        "source": source,
        "expected_fields": "|".join(expected_fields),
        "present_fields": "|".join(present_fields),
        "missing_fields": "|".join(missing_fields),
        "coverage_score": round(float(coverage_score), 4),
        "blocking_for_report": bool(blocking_for_report),
        "notes": notes,
    }


def _required_column_report(events: pd.DataFrame) -> dict[str, object]:
    present = [col for col in EVENT_REQUIRED_COLUMNS if col in events.columns]
    missing = sorted(set(EVENT_REQUIRED_COLUMNS) - set(events.columns))
    return _coverage_row(
        entity_type="event_schema",
        entity_name="events_canonical",
        source="local_csv",
        expected_fields=EVENT_REQUIRED_COLUMNS,
        present_fields=present,
        missing_fields=missing,
        coverage_score=len(present) / len(EVENT_REQUIRED_COLUMNS),
        blocking_for_report=bool(missing),
        notes="required event columns present" if not missing else "missing required event columns",
    )


def _numeric_range_report(events: pd.DataFrame, column: str, low: float, high: float) -> dict[str, object]:
    values = pd.to_numeric(events[column], errors="coerce")
    invalid = int((values.isna() | ~values.between(low, high)).sum())
    return _coverage_row(
        entity_type="event_value_range",
        entity_name=column,
        source="local_csv",
        expected_fields=[f"{low} <= {column} <= {high}"],
        present_fields=[] if invalid else [column],
        missing_fields=[column] if invalid else [],
        coverage_score=1.0 if invalid == 0 else 0.0,
        blocking_for_report=invalid > 0,
        notes=f"{invalid} invalid {column} values",
    )


def _boolean_report(events: pd.DataFrame, column: str) -> dict[str, object]:
    normalized = events[column].astype("string").str.strip().str.lower()
    valid_values = {"1", "true", "t", "yes", "y", "0", "false", "f", "no", "n"}
    invalid = int((normalized.isna() | ~normalized.isin(valid_values)).sum())
    return _coverage_row(
        entity_type="event_boolean",
        entity_name=column,
        source="local_csv",
        expected_fields=["boolean-like values"],
        present_fields=[] if invalid else [column],
        missing_fields=[column] if invalid else [],
        coverage_score=1.0 if invalid == 0 else 0.0,
        blocking_for_report=invalid > 0,
        notes=f"{invalid} invalid {column} values",
    )


def _opponent_report(events: pd.DataFrame) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    opponent_text = events["opponent"].astype("string").str.strip()
    team_text = events["team"].astype("string")
    missing_opponent = int((events["opponent"].isna() | opponent_text.eq("")).sum())
    same_team_opponent = int(team_text.eq(opponent_text).sum())
    rows.append(
        _coverage_row(
            entity_type="event_opponent_mapping",
            entity_name="opponent",
            source="local_csv",
            expected_fields=["opponent present", "opponent differs from team"],
            present_fields=[] if missing_opponent or same_team_opponent else ["opponent"],
            missing_fields=["opponent"] if missing_opponent else [],
            coverage_score=1.0 if missing_opponent == 0 and same_team_opponent == 0 else 0.0,
            blocking_for_report=missing_opponent > 0 or same_team_opponent > 0,
            notes=f"{missing_opponent} missing opponents; {same_team_opponent} rows where opponent equals team",
        )
    )
    if missing_opponent or same_team_opponent:
        rows.append(
            _coverage_row(
                entity_type="event_match_team_mapping",
                entity_name="two_team_matches",
                source="local_csv",
                expected_fields=["each match has two teams when complete", "opponent is the other team"],
                present_fields=[],
                missing_fields=["opponent"] if missing_opponent else ["opponent differs from team"],
                coverage_score=0.0,
                blocking_for_report=True,
                notes="skipped opponent mapping detail because opponent values are missing or self-referential",
            )
        )
        return rows

    bad_matches: list[str] = []
    partial_matches: list[str] = []
    for match_id, group in events.groupby("match_id"):
        teams = set(group["team"].dropna().astype(str))
        opponents = set(group["opponent"].dropna().astype(str))
        if len(teams) == 2:
            expected_opponents = {team: next(iter(teams - {team})) for team in teams}
            expected = group["team"].astype(str).map(expected_opponents)
            if group["opponent"].astype(str).ne(expected).any():
                bad_matches.append(str(match_id))
        else:
            partial_matches.append(str(match_id))
    rows.append(
        _coverage_row(
            entity_type="event_match_team_mapping",
            entity_name="two_team_matches",
            source="local_csv",
            expected_fields=["each match has two teams when complete", "opponent is the other team"],
            present_fields=[] if bad_matches else ["team", "opponent"],
            missing_fields=bad_matches,
            coverage_score=1.0 if not bad_matches else 0.0,
            blocking_for_report=bool(bad_matches),
            notes=f"{len(bad_matches)} matches with invalid opponent mapping; {len(partial_matches)} partial/single-team matches",
        )
    )
    return rows


def validate_events_frame(events: pd.DataFrame, *, path: str | Path | None = None, strict: bool = True) -> pd.DataFrame:
    """Validate canonical event rows and return a coverage report."""
    if looks_like_template(events, path):
        raise ValueError("Event data appears to contain template/example rows")

    rows: list[dict[str, object]] = [_required_column_report(events)]
    missing = set(EVENT_REQUIRED_COLUMNS) - set(events.columns)
    if missing:
        report = pd.DataFrame(rows, columns=list(COVERAGE_COLUMNS))
        if strict:
            raise ValueError(f"Missing required event columns: {sorted(missing)}")
        return report

    parsed_dates = pd.to_datetime(events["date"], errors="coerce")
    invalid_dates = int(parsed_dates.isna().sum())
    rows.append(
        _coverage_row(
            entity_type="event_dates",
            entity_name="date",
            source="local_csv",
            expected_fields=["parseable date"],
            present_fields=[] if invalid_dates else ["date"],
            missing_fields=["date"] if invalid_dates else [],
            coverage_score=1.0 if invalid_dates == 0 else 0.0,
            blocking_for_report=invalid_dates > 0,
            notes=f"{invalid_dates} invalid event dates",
        )
    )
    for col, low, high in (
        ("x", 0.0, 120.0),
        ("end_x", 0.0, 120.0),
        ("y", 0.0, 80.0),
        ("end_y", 0.0, 80.0),
        ("timestamp_seconds", 0.0, float("inf")),
    ):
        rows.append(_numeric_range_report(events, col, low, high))
    rows.append(_boolean_report(events, "is_shot"))
    rows.append(_boolean_report(events, "is_goal"))
    rows.extend(_opponent_report(events))

    match_team = events[["match_id", "team"]].dropna(subset=["match_id", "team"]).drop_duplicates(["match_id", "team"])
    rows.append(
        _coverage_row(
            entity_type="event_match_coverage",
            entity_name="matches",
            source="local_csv",
            expected_fields=["match_id"],
            present_fields=sorted(events["match_id"].dropna().astype(str).unique()),
            missing_fields=[],
            coverage_score=1.0,
            blocking_for_report=False,
            notes=f"{events['match_id'].nunique()} matches with event rows",
        )
    )
    rows.append(
        _coverage_row(
            entity_type="event_team_coverage",
            entity_name="teams",
            source="local_csv",
            expected_fields=["team"],
            present_fields=sorted(events["team"].dropna().astype(str).unique()),
            missing_fields=[],
            coverage_score=1.0,
            blocking_for_report=False,
            notes=f"{len(match_team)} match-team event rows",
        )
    )
    report = pd.DataFrame(rows, columns=list(COVERAGE_COLUMNS))
    if strict and report["blocking_for_report"].astype(bool).any():
        blocking = report[report["blocking_for_report"].astype(bool)]
        raise ValueError(f"Event data validation failed: {blocking['notes'].tolist()}")
    return report
