"""Build fixture-team Sportmonks feature rows from normalized provider outputs."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.providers import sportmonks_transform as transform
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

TEAM_MATCH_COLUMNS = [
    "provider",
    "provider_fixture_id",
    "date",
    "starting_at",
    "league_id",
    "season_id",
    "team_id",
    "team_name",
    "opponent_team_id",
    "opponent_team_name",
    "home_away",
    "state_name",
    "goals_for",
    "goals_against",
    "goals_source",
    "score_status",
    "xg_for",
    "xg_against",
    "shots_for",
    "shots_against",
    "shots_on_target_for",
    "shots_on_target_against",
    "possession_pct_for",
    "possession_pct_against",
    "corners_for",
    "corners_against",
    "yellow_cards_for",
    "yellow_cards_against",
    "red_cards_for",
    "red_cards_against",
    "lineup_players",
    "starters_count",
    "total_minutes_known",
    "pressure_for",
    "pressure_against",
    "has_fixture",
    "has_statistics",
    "has_lineups",
    "has_xg",
    "has_pressure",
    "xg_source",
    "event_source_coverage_score",
    "sportmonks_coverage_score",
]

COVERAGE_COLUMNS = [
    "metric",
    "rows",
    "covered_rows",
    "coverage_rate",
    "notes",
]

DEFAULT_STATISTIC_NAME_MAPPINGS = {
    "goals": ["goals", "goal", "score", "total goals"],
    "shots": ["shots", "shots total", "total shots"],
    "shots_on_target": ["shots on target", "shots on goal", "on target"],
    "possession_pct": ["ball possession", "possession", "possession percentage"],
    "corners": ["corners", "corner kicks"],
    "yellow_cards": ["yellow cards", "yellowcards", "yellow card"],
    "red_cards": ["red cards", "redcards", "red card"],
}

STAT_FEATURES = list(DEFAULT_STATISTIC_NAME_MAPPINGS)


def build_team_match_features(
    input_dir: str | Path,
    *,
    prefix: str = "sportmonks",
    statistic_name_mappings: dict[str, list[str]] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build one Sportmonks feature row per fixture-team when fixtures are available."""
    frames = _load_tables(input_dir, prefix)
    _reject_forbidden_columns(frames)
    mappings = statistic_name_mappings or DEFAULT_STATISTIC_NAME_MAPPINGS
    team_rows = _base_fixture_team_rows(frames["fixtures"])
    if team_rows.empty:
        empty = pd.DataFrame(columns=TEAM_MATCH_COLUMNS)
        return empty, _coverage_frame(empty)

    stats = _statistics_wide(frames["fixture_statistics"], mappings)
    lineups = _lineups_wide(frames["lineups"])
    xg = _xg_wide(frames["xg_team"])
    pressure = _pressure_wide(frames["pressure"])

    features = team_rows.merge(stats, on=["provider_fixture_id", "team_id"], how="left")
    features = features.merge(lineups, on=["provider_fixture_id", "team_id"], how="left")
    features = features.merge(xg, on=["provider_fixture_id", "team_id"], how="left")
    features = features.merge(pressure, on=["provider_fixture_id", "team_id"], how="left")

    features = _add_against_columns(features)
    features = _finalize_features(features)
    return features[TEAM_MATCH_COLUMNS], _coverage_frame(features)


def _load_tables(input_dir: str | Path, prefix: str) -> dict[str, pd.DataFrame]:
    root = Path(input_dir)
    specs = {
        "fixtures": transform.FIXTURE_COLUMNS,
        "fixture_statistics": transform.STATISTICS_COLUMNS,
        "lineups": transform.LINEUP_COLUMNS,
        "xg_team": transform.XG_TEAM_COLUMNS,
        "pressure": transform.PRESSURE_COLUMNS,
    }
    frames = {}
    for key, columns in specs.items():
        path = root / f"{prefix}_{key}.csv"
        frames[key] = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=columns)
    return frames


def _reject_forbidden_columns(frames: dict[str, pd.DataFrame]) -> None:
    for name, frame in frames.items():
        forbidden = []
        for col in frame.columns:
            lowered = str(col).lower()
            if lowered.startswith("has_"):
                continue
            if any(marker in lowered for marker in transform.FORBIDDEN_FIELD_MARKERS):
                forbidden.append(col)
        if forbidden:
            raise ValueError(f"Forbidden odds/betting columns in Sportmonks {name}: {forbidden}")


def _base_fixture_team_rows(fixtures: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for _, fixture in fixtures.iterrows():
        teams = [
            ("home", fixture.get("home_team_id"), fixture.get("home_team_name"), fixture.get("away_team_id"), fixture.get("away_team_name")),
            ("away", fixture.get("away_team_id"), fixture.get("away_team_name"), fixture.get("home_team_id"), fixture.get("home_team_name")),
        ]
        for home_away, team_id, team_name, opponent_id, opponent_name in teams:
            if pd.isna(team_id):
                continue
            rows.append(
                {
                    "provider": fixture.get("provider", "sportmonks"),
                    "provider_fixture_id": fixture.get("provider_fixture_id"),
                    "date": fixture.get("date"),
                    "starting_at": fixture.get("starting_at"),
                    "league_id": fixture.get("league_id"),
                    "season_id": fixture.get("season_id"),
                    "team_id": team_id,
                    "team_name": team_name,
                    "opponent_team_id": opponent_id,
                    "opponent_team_name": opponent_name,
                    "home_away": home_away,
                    "state_name": fixture.get("state_name"),
                    "fixture_goals_for": fixture.get("home_score") if home_away == "home" else fixture.get("away_score"),
                    "fixture_goals_against": fixture.get("away_score") if home_away == "home" else fixture.get("home_score"),
                    "fixture_goals_source": fixture.get("score_source"),
                    "fixture_score_status": fixture.get("score_status"),
                    "has_fixture": True,
                }
            )
    frame = pd.DataFrame(rows)
    if not frame.empty:
        frame["provider_fixture_id"] = _id_series(frame["provider_fixture_id"])
        frame["team_id"] = _id_series(frame["team_id"])
        frame["opponent_team_id"] = _id_series(frame["opponent_team_id"])
    return frame


def _statistics_wide(stats: pd.DataFrame, mappings: dict[str, list[str]]) -> pd.DataFrame:
    columns = ["provider_fixture_id", "team_id", *STAT_FEATURES, "has_statistics"]
    if stats.empty:
        return pd.DataFrame(columns=columns)
    clean = stats.copy()
    clean["provider_fixture_id"] = _id_series(clean["provider_fixture_id"])
    clean["team_id"] = _id_series(clean["team_id"])
    coverage = clean[["provider_fixture_id", "team_id"]].drop_duplicates().copy()
    coverage["has_statistics"] = True
    clean["mapped_stat"] = clean["statistic_name"].map(lambda value: _map_stat_name(value, mappings))
    clean = clean[clean["mapped_stat"].notna()].copy()
    if clean.empty:
        for col in STAT_FEATURES:
            coverage[col] = pd.NA
        return coverage[columns]
    clean["value"] = clean["value"].map(_numeric_value)
    wide = (
        clean.dropna(subset=["value"])
        .groupby(["provider_fixture_id", "team_id", "mapped_stat"], as_index=False)["value"]
        .sum()
        .pivot(index=["provider_fixture_id", "team_id"], columns="mapped_stat", values="value")
        .reset_index()
    )
    for col in STAT_FEATURES:
        if col not in wide.columns:
            wide[col] = pd.NA
    wide = coverage.merge(wide.drop(columns=["has_statistics"], errors="ignore"), on=["provider_fixture_id", "team_id"], how="left")
    return wide[columns]


def _map_stat_name(value: Any, mappings: dict[str, list[str]]) -> str | None:
    text = _normalize_name(value)
    if not text:
        return None
    for target, names in mappings.items():
        for name in names:
            if _normalize_name(name) == text:
                return target
    for target, names in mappings.items():
        for name in names:
            norm = _normalize_name(name)
            if norm and norm in text:
                return target
    return None


def _normalize_name(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def _numeric_value(value: Any) -> float | None:
    if isinstance(value, str):
        value = value.strip().replace("%", "")
    parsed = pd.to_numeric(value, errors="coerce")
    return None if pd.isna(parsed) else float(parsed)


def _lineups_wide(lineups: pd.DataFrame) -> pd.DataFrame:
    columns = ["provider_fixture_id", "team_id", "lineup_players", "starters_count", "total_minutes_known", "has_lineups"]
    if lineups.empty:
        return pd.DataFrame(columns=columns)
    clean = lineups.copy()
    clean["provider_fixture_id"] = _id_series(clean["provider_fixture_id"])
    clean["team_id"] = _id_series(clean["team_id"])
    clean["minutes_played"] = pd.to_numeric(clean["minutes_played"], errors="coerce")
    clean["starter_numeric"] = clean["starter"].map(_bool_value).astype(int)
    grouped = clean.groupby(["provider_fixture_id", "team_id"], as_index=False).agg(
        lineup_players=("player_id", "nunique"),
        starters_count=("starter_numeric", "sum"),
        total_minutes_known=("minutes_played", "sum"),
    )
    grouped["has_lineups"] = True
    return grouped[columns]


def _xg_wide(xg: pd.DataFrame) -> pd.DataFrame:
    columns = ["provider_fixture_id", "team_id", "xg", "xg_source", "event_source_coverage_score", "has_xg"]
    if xg.empty:
        return pd.DataFrame(columns=columns)
    clean = xg.copy()
    clean["provider_fixture_id"] = _id_series(clean["provider_fixture_id"])
    clean["team_id"] = _id_series(clean["team_id"])
    clean["xg"] = pd.to_numeric(clean["xg"], errors="coerce")
    clean["coverage_score"] = pd.to_numeric(clean["coverage_score"], errors="coerce").fillna(0.0)
    grouped = clean.groupby(["provider_fixture_id", "team_id"], as_index=False).agg(
        xg=("xg", "sum"),
        event_source_coverage_score=("coverage_score", "max"),
    )
    grouped["xg_source"] = "sportmonks"
    grouped["has_xg"] = grouped["xg"].notna()
    return grouped[columns]


def _pressure_wide(pressure: pd.DataFrame) -> pd.DataFrame:
    columns = ["provider_fixture_id", "team_id", "pressure", "has_pressure"]
    if pressure.empty:
        return pd.DataFrame(columns=columns)
    clean = pressure.copy()
    clean["provider_fixture_id"] = _id_series(clean["provider_fixture_id"])
    clean["team_id"] = _id_series(clean["team_id"])
    clean["pressure_value"] = pd.to_numeric(clean["pressure_value"], errors="coerce")
    grouped = clean.groupby(["provider_fixture_id", "team_id"], as_index=False).agg(
        pressure=("pressure_value", lambda values: values.sum(min_count=1))
    )
    grouped["has_pressure"] = grouped["pressure"].notna()
    return grouped[columns]


def _add_against_columns(features: pd.DataFrame) -> pd.DataFrame:
    against_source = features[["provider_fixture_id", "team_id", *STAT_FEATURES, "xg", "pressure"]].copy()
    against_source = against_source.rename(
        columns={
            "team_id": "opponent_team_id",
            "goals": "goals_against",
            "shots": "shots_against",
            "shots_on_target": "shots_on_target_against",
            "possession_pct": "possession_pct_against",
            "corners": "corners_against",
            "yellow_cards": "yellow_cards_against",
            "red_cards": "red_cards_against",
            "xg": "xg_against",
            "pressure": "pressure_against",
        }
    )
    features = features.merge(against_source, on=["provider_fixture_id", "opponent_team_id"], how="left")
    return features.rename(
        columns={
            "goals": "goals_for",
            "shots": "shots_for",
            "shots_on_target": "shots_on_target_for",
            "possession_pct": "possession_pct_for",
            "corners": "corners_for",
            "yellow_cards": "yellow_cards_for",
            "red_cards": "red_cards_for",
            "xg": "xg_for",
            "pressure": "pressure_for",
        }
    )


def _finalize_features(features: pd.DataFrame) -> pd.DataFrame:
    _combine_goal_sources(features)
    _validate_fixture_goal_consistency(features)
    for col in TEAM_MATCH_COLUMNS:
        if col not in features.columns:
            features[col] = pd.NA
    for col in ("has_statistics", "has_lineups", "has_xg", "has_pressure"):
        features[col] = features[col].map(_bool_value)
    features["has_fixture"] = features["has_fixture"].map(_bool_value)
    features["xg_source"] = features["xg_source"].fillna("missing")
    features["event_source_coverage_score"] = pd.to_numeric(features["event_source_coverage_score"], errors="coerce").fillna(0.0)
    coverage_parts = features[["has_fixture", "has_statistics", "has_lineups", "has_xg", "has_pressure"]].astype(float)
    features["sportmonks_coverage_score"] = coverage_parts.mean(axis=1).round(4)
    return features


def _combine_goal_sources(features: pd.DataFrame) -> None:
    fixture_for = pd.to_numeric(_column(features, "fixture_goals_for"), errors="coerce")
    fixture_against = pd.to_numeric(_column(features, "fixture_goals_against"), errors="coerce")
    stat_for = pd.to_numeric(_column(features, "goals_for"), errors="coerce")
    stat_against = pd.to_numeric(_column(features, "goals_against"), errors="coerce")
    has_fixture_score = fixture_for.notna() & fixture_against.notna()
    features["goals_for"] = fixture_for.where(has_fixture_score, stat_for)
    features["goals_against"] = fixture_against.where(has_fixture_score, stat_against)
    features["goals_source"] = "missing"
    features.loc[stat_for.notna() & stat_against.notna(), "goals_source"] = "statistics"
    features.loc[has_fixture_score, "goals_source"] = _column(features, "fixture_goals_source", "fixture").fillna("fixture")
    features["score_status"] = _column(features, "fixture_score_status").fillna(
        features["goals_source"].where(features["goals_source"].eq("statistics"), "missing")
    )


def _validate_fixture_goal_consistency(features: pd.DataFrame) -> None:
    scored = features[pd.to_numeric(_column(features, "goals_for"), errors="coerce").notna()].copy()
    if scored.empty:
        return
    for fixture_id, group in scored.groupby("provider_fixture_id"):
        if len(group) < 2:
            continue
        home = group[group["home_away"].astype(str).eq("home")]
        away = group[group["home_away"].astype(str).eq("away")]
        if home.empty or away.empty:
            continue
        h = home.iloc[0]
        a = away.iloc[0]
        if float(h["goals_for"]) != float(a["goals_against"]) or float(a["goals_for"]) != float(h["goals_against"]):
            raise ValueError(f"Inconsistent Sportmonks goals for fixture {fixture_id}")


def _column(frame: pd.DataFrame, name: str, default: object = pd.NA) -> pd.Series:
    if name in frame.columns:
        return frame[name]
    return pd.Series(default, index=frame.index)


def _coverage_frame(features: pd.DataFrame) -> pd.DataFrame:
    total = len(features)
    rows = []
    for metric, column in [
        ("statistics", "has_statistics"),
        ("lineups", "has_lineups"),
        ("xg", "has_xg"),
        ("pressure", "has_pressure"),
    ]:
        covered = int(features[column].sum()) if total and column in features else 0
        rows.append(
            {
                "metric": metric,
                "rows": int(total),
                "covered_rows": covered,
                "coverage_rate": round(covered / total, 4) if total else 0.0,
                "notes": "available" if covered else f"{metric} missing or unavailable",
            }
        )
    return pd.DataFrame(rows, columns=COVERAGE_COLUMNS)


def _bool_value(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "y"}
    return bool(value) and not pd.isna(value)


def _id_series(series: pd.Series) -> pd.Series:
    return series.astype("string")


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Sportmonks team-match feature building."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default=str(data_dir("interim")))
    parser.add_argument("--output", default=str(data_dir("processed", "sportmonks_team_match_features.csv")))
    parser.add_argument("--coverage-output", default=str(data_dir("processed", "sportmonks_team_match_feature_coverage.csv")))
    parser.add_argument("--prefix", default="sportmonks")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write Sportmonks fixture-team features and coverage."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        features, coverage = build_team_match_features(args.input_dir, prefix=args.prefix)
        write_csv_artifact(
            features,
            args.output,
            artifact_type="sportmonks_team_match_features",
            source_paths=[args.input_dir],
            params={"prefix": args.prefix},
            overwrite=True,
        )
        write_csv_artifact(
            coverage,
            args.coverage_output,
            artifact_type="sportmonks_team_match_feature_coverage",
            source_paths=[args.output],
            params={"prefix": args.prefix},
            overwrite=True,
        )
        print(f"wrote Sportmonks team-match features to {Path(args.output).resolve()}")
        print(f"feature rows: {len(features)}")
        print(f"wrote Sportmonks team-match coverage to {Path(args.coverage_output).resolve()}")

    run_script("wc26.build_sportmonks_team_match_features", _run)


if __name__ == "__main__":
    main()
