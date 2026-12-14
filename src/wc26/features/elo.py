"""Internal Elo-style team ratings built from local match results."""

from __future__ import annotations

from dataclasses import dataclass
import pandas as pd

from wc26.utils.ids import canonical_match_id
from wc26.utils.parsing import parse_bool


RATING_OUTPUT_COLUMNS = [
    "date",
    "team",
    "rating",
    "rating_rank",
    "source",
    "rating_type",
    "matches_played",
    "last_match_id",
    "competition",
]


@dataclass
class EloState:
    """Mutable team Elo state."""

    rating: float
    matches_played: int = 0
    last_match_id: str | None = None
    competition: str | None = None


def expected_score(rating_diff: float) -> float:
    """Return Elo expected score for team A from rating difference."""
    return 1.0 / (10 ** (-rating_diff / 400.0) + 1.0)


def goal_difference_multiplier(goal_diff: int) -> float:
    """Return World Football Elo-style goal-difference multiplier."""
    diff = abs(int(goal_diff))
    if diff <= 1:
        return 1.0
    if diff == 2:
        return 1.5
    return (11.0 + diff) / 8.0


def k_value_for_competition(competition: object) -> int:
    """Choose an Elo K value from competition/tournament text."""
    text = str(competition or "").lower()
    if "friendly" in text:
        return 20
    if "qualif" in text or "qualification" in text:
        return 40
    if "world cup" in text and "qualif" not in text:
        return 60
    major_terms = (
        "uefa euro",
        "european championship",
        "copa america",
        "copa américa",
        "african cup",
        "africa cup",
        "afcon",
        "asian cup",
        "gold cup",
        "oceania nations",
        "confederations cup",
        "finalissima",
        "nations league",
    )
    if any(term in text for term in major_terms):
        return 50
    return 30


def match_result_score(goals_a: int, goals_b: int) -> float:
    """Return team A match score: win=1, draw=0.5, loss=0."""
    if goals_a > goals_b:
        return 1.0
    if goals_a < goals_b:
        return 0.0
    return 0.5


def elo_delta(
    rating_a: float,
    rating_b: float,
    goals_a: int,
    goals_b: int,
    *,
    competition: object,
    neutral_site: bool,
    home_advantage: float = 100.0,
) -> int:
    """Calculate rounded Elo point delta for team A."""
    home_adjustment = 0.0 if neutral_site else float(home_advantage)
    expected = expected_score(float(rating_a) - float(rating_b) + home_adjustment)
    result = match_result_score(int(goals_a), int(goals_b))
    multiplier = goal_difference_multiplier(int(goals_a) - int(goals_b))
    k_value = k_value_for_competition(competition)
    return int(round(k_value * multiplier * (result - expected)))


def update_elo_match(
    rating_a: float,
    rating_b: float,
    goals_a: int,
    goals_b: int,
    *,
    competition: object,
    neutral_site: bool,
    home_advantage: float = 100.0,
) -> tuple[float, float, int]:
    """Return updated team A/team B ratings and team A rounded delta."""
    delta = elo_delta(
        rating_a,
        rating_b,
        goals_a,
        goals_b,
        competition=competition,
        neutral_site=neutral_site,
        home_advantage=home_advantage,
    )
    return float(rating_a + delta), float(rating_b - delta), delta


def _empty_ratings() -> pd.DataFrame:
    return pd.DataFrame(columns=RATING_OUTPUT_COLUMNS)


def _match_id_for(row: pd.Series) -> str:
    if "match_id" in row.index and pd.notna(row["match_id"]) and str(row["match_id"]).strip():
        return str(row["match_id"])
    return canonical_match_id(
        match_date=row["date"],
        competition=row["competition"],
        team_a=row["team_a"],
        team_b=row["team_b"],
        source=row.get("source"),
        source_match_id=row.get("source_match_id"),
    )


def _rank_snapshot(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    if not rows:
        return rows
    ranked = pd.DataFrame(rows).sort_values(["rating", "team"], ascending=[False, True]).reset_index(drop=True)
    ranked["rating_rank"] = range(1, len(ranked) + 1)
    return ranked.to_dict(orient="records")


def _state_rows(
    states: dict[str, EloState],
    *,
    snapshot_date: object,
    source: str,
    rating_type: str,
    snapshot_label: str | None = None,
) -> list[dict[str, object]]:
    rows = []
    for team, state in states.items():
        row = {
            "date": pd.to_datetime(snapshot_date).date(),
            "team": team,
            "rating": int(round(state.rating)),
            "rating_rank": None,
            "source": source,
            "rating_type": rating_type,
            "matches_played": int(state.matches_played),
            "last_match_id": state.last_match_id,
            "competition": state.competition,
        }
        if snapshot_label is not None:
            row["snapshot_label"] = snapshot_label
        rows.append(row)
    return _rank_snapshot(rows)


def _changed_team_rows(
    states: dict[str, EloState],
    teams: set[str],
    *,
    snapshot_date: object,
    source: str,
    rating_type: str,
) -> list[dict[str, object]]:
    """Return changed teams using ranks computed across all current teams."""
    ranked_rows = _state_rows(
        states,
        snapshot_date=snapshot_date,
        source=source,
        rating_type=rating_type,
    )
    return [row for row in ranked_rows if str(row["team"]) in teams]


def _update_states_for_match(
    states: dict[str, EloState],
    row: pd.Series,
    *,
    initial_rating: float,
    home_advantage: float,
) -> tuple[str, str] | None:
    if pd.isna(row.get("goals_a")) or pd.isna(row.get("goals_b")):
        return None
    team_a = str(row["team_a"])
    team_b = str(row["team_b"])
    states.setdefault(team_a, EloState(float(initial_rating)))
    states.setdefault(team_b, EloState(float(initial_rating)))
    state_a = states[team_a]
    state_b = states[team_b]
    new_a, new_b, _ = update_elo_match(
        state_a.rating,
        state_b.rating,
        int(row["goals_a"]),
        int(row["goals_b"]),
        competition=row.get("competition"),
        neutral_site=parse_bool(row.get("neutral_site", False)),
        home_advantage=home_advantage,
    )
    match_id = _match_id_for(row)
    competition = str(row.get("competition") or "")
    state_a.rating = new_a
    state_a.matches_played += 1
    state_a.last_match_id = match_id
    state_a.competition = competition
    state_b.rating = new_b
    state_b.matches_played += 1
    state_b.last_match_id = match_id
    state_b.competition = competition
    return team_a, team_b


def build_elo_snapshots(
    matches: pd.DataFrame,
    *,
    initial_rating: float = 1500.0,
    home_advantage: float = 100.0,
    output_start_date: str | None = None,
    snapshot_frequency: str = "changes",
    snapshot_dates: pd.DataFrame | None = None,
    source: str = "elo",
    rating_type: str = "elo_internal",
) -> pd.DataFrame:
    """Build Elo rating snapshots from canonical match rows."""
    required = {"date", "team_a", "team_b", "goals_a", "goals_b", "competition"}
    missing = required - set(matches.columns)
    if missing:
        raise ValueError(f"Missing match columns for Elo build: {sorted(missing)}")
    if snapshot_frequency not in {"changes", "yearly"}:
        raise ValueError("snapshot_frequency must be one of: changes, yearly")

    working = matches.copy()
    working["date"] = pd.to_datetime(working["date"], errors="coerce")
    working = working.dropna(subset=["date", "team_a", "team_b", "goals_a", "goals_b"]).sort_values("date")
    output_start = pd.to_datetime(output_start_date).date() if output_start_date else None

    states: dict[str, EloState] = {}
    rows: list[dict[str, object]] = []
    yearly_targets: set[int] = set()
    if snapshot_frequency == "yearly" and not working.empty:
        first_year = int(working["date"].min().year)
        start_year = max(first_year, output_start.year) if output_start else first_year
        end_year = int(working["date"].max().year)
        yearly_targets = set(range(start_year, end_year + 1))
    custom_dates: list[tuple[pd.Timestamp, str | None]] = []
    if snapshot_dates is not None:
        if "snapshot_date" not in snapshot_dates.columns:
            raise ValueError("snapshot_dates must include snapshot_date")
        custom = snapshot_dates.copy()
        custom["snapshot_date"] = pd.to_datetime(custom["snapshot_date"], errors="raise")
        custom_dates = [
            (row.snapshot_date, getattr(row, "label", None))
            for row in custom.sort_values("snapshot_date").itertuples(index=False)
        ]
    custom_idx = 0
    emitted_years: set[int] = set()

    for row in working.itertuples(index=False):
        series = pd.Series(row._asdict())
        match_date = pd.to_datetime(series["date"]).date()

        # Close earlier days before applying this result. Include all games on a snapshot day.
        while custom_idx < len(custom_dates) and custom_dates[custom_idx][0].date() < match_date:
            target_date, label = custom_dates[custom_idx]
            if states and (output_start is None or target_date.date() >= output_start):
                rows.extend(
                    _state_rows(
                        states,
                        snapshot_date=target_date,
                        source=source,
                        rating_type=rating_type,
                        snapshot_label=label,
                    )
                )
            custom_idx += 1

        if snapshot_frequency == "yearly" and snapshot_dates is None and states:
            for year in sorted(yearly_targets - emitted_years):
                year_end = pd.Timestamp(year=year, month=12, day=31).date()
                if year_end < match_date:
                    rows.extend(_state_rows(states, snapshot_date=year_end, source=source, rating_type=rating_type))
                    emitted_years.add(year)

        updated = _update_states_for_match(
            states,
            series,
            initial_rating=initial_rating,
            home_advantage=home_advantage,
        )
        if updated is None:
            continue
        if snapshot_dates is not None:
            continue
        if snapshot_frequency == "changes":
            if output_start is None or match_date >= output_start:
                team_a, team_b = updated
                rows.extend(
                    _changed_team_rows(
                        states,
                        {team_a, team_b},
                        snapshot_date=match_date,
                        source=source,
                        rating_type=rating_type,
                    )
                )

    if snapshot_frequency == "yearly" and snapshot_dates is None and states:
        last_date = pd.to_datetime(working["date"].max()).date() if not working.empty else None
        for year in sorted(yearly_targets - emitted_years):
            year_end = pd.Timestamp(year=year, month=12, day=31).date()
            if last_date is not None and year_end >= last_date:
                rows.extend(_state_rows(states, snapshot_date=year_end, source=source, rating_type=rating_type))
                emitted_years.add(year)

    while custom_idx < len(custom_dates):
        target_date, label = custom_dates[custom_idx]
        if states and (output_start is None or target_date.date() >= output_start):
            rows.extend(
                _state_rows(states, snapshot_date=target_date, source=source, rating_type=rating_type, snapshot_label=label)
            )
        custom_idx += 1

    if not rows:
        return _empty_ratings()
    out = pd.DataFrame(rows)
    out["_snapshot_order"] = range(len(out))
    out = (
        out.sort_values(["date", "team", "_snapshot_order"])
        .drop_duplicates(["date", "team"], keep="last")
        .drop(columns=["_snapshot_order"])
    )
    base_cols = list(RATING_OUTPUT_COLUMNS)
    if "snapshot_label" in out.columns:
        base_cols.append("snapshot_label")
    return out[base_cols].sort_values(["date", "rating_rank", "team"]).reset_index(drop=True)
