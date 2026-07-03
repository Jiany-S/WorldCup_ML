"""Validation helpers for historical World Cup replay input packs."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


GROUP_STAGES = {"group", "group_stage"}
KNOCKOUT_STAGES = {"round_of_16", "quarter_final", "semi_final", "third_place", "final"}


@dataclass(frozen=True)
class HistoricalWorldCupValidationResult:
    """Validation result for a historical World Cup data pack."""

    errors: tuple[str, ...]
    warnings: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        """Return True when no blocking errors were found."""
        return not self.errors


def validate_historical_world_cup_pack(
    fixtures: pd.DataFrame,
    teams: pd.DataFrame,
    actual_results: pd.DataFrame,
    pre_tournament_features: pd.DataFrame,
    *,
    tournament_start: pd.Timestamp | None = None,
) -> HistoricalWorldCupValidationResult:
    """Validate cross-file integrity for a historical World Cup replay pack."""
    errors: list[str] = []
    warnings: list[str] = []
    _require_columns(fixtures, {"fixture_id", "date", "stage", "team_a", "team_b"}, "fixtures.csv", errors)
    _require_columns(teams, {"team"}, "teams.csv", errors)
    _require_columns(actual_results, {"fixture_id", "team_a", "team_b", "goals_a", "goals_b"}, "actual_results.csv", errors)
    _require_columns(pre_tournament_features, {"team"}, "pre_tournament_features.csv", errors)
    if errors:
        return HistoricalWorldCupValidationResult(tuple(errors), tuple(warnings))

    fixture_ids = fixtures["fixture_id"].astype(str)
    duplicate_ids = sorted(fixture_ids[fixture_ids.duplicated()].unique())
    if duplicate_ids:
        errors.append(f"duplicate fixture_id values: {duplicate_ids}")

    team_set = set(teams["team"].astype(str))
    fixture_teams = set(fixtures["team_a"].astype(str)).union(set(fixtures["team_b"].astype(str)))
    missing_fixture_teams = sorted(fixture_teams - team_set)
    if missing_fixture_teams:
        errors.append(f"fixtures contain teams not present in teams.csv: {missing_fixture_teams}")

    result_ids = set(actual_results["fixture_id"].astype(str))
    missing_result_ids = sorted(result_ids - set(fixture_ids))
    if missing_result_ids:
        errors.append(f"actual_results fixture_id values not found in fixtures.csv: {missing_result_ids}")

    fixture_lookup = fixtures.set_index("fixture_id")
    result_pairs = actual_results[["fixture_id", "team_a", "team_b"]].copy()
    for row in result_pairs.itertuples(index=False):
        fixture_id = str(row.fixture_id)
        if fixture_id not in fixture_lookup.index:
            continue
        fixture = fixture_lookup.loc[fixture_id]
        expected = {str(fixture["team_a"]), str(fixture["team_b"])}
        observed = {str(row.team_a), str(row.team_b)}
        if expected != observed:
            errors.append(f"actual_results team pair does not match fixture_id {fixture_id}: expected {sorted(expected)}, got {sorted(observed)}")

    stage_key = fixtures["stage"].astype(str).map(_stage_key)
    group_rows = fixtures[stage_key.isin(GROUP_STAGES)]
    if "group" not in fixtures.columns:
        errors.append("fixtures.csv must include group labels for group-stage fixtures")
    elif group_rows["group"].isna().any() or group_rows["group"].astype(str).str.strip().eq("").any():
        errors.append("group-stage fixtures must have non-empty group labels")

    actual_with_stage = actual_results.merge(fixtures[["fixture_id", "stage"]], on="fixture_id", how="left")
    actual_stage_key = actual_with_stage["stage"].astype(str).map(_stage_key)
    knockout = actual_with_stage[actual_stage_key.isin(KNOCKOUT_STAGES)]
    if not knockout.empty:
        if "knockout_winner" not in knockout.columns:
            errors.append("knockout actual_results rows must include knockout_winner")
        else:
            missing_winners = knockout["knockout_winner"].isna() | knockout["knockout_winner"].astype(str).str.strip().eq("")
            if missing_winners.any():
                ids = knockout.loc[missing_winners, "fixture_id"].astype(str).tolist()
                errors.append(f"knockout fixtures missing knockout_winner: {ids}")

    feature_teams = set(pre_tournament_features["team"].astype(str))
    if feature_teams != team_set:
        errors.append(
            "pre_tournament_features teams must exactly match teams.csv; "
            f"missing={sorted(team_set - feature_teams)}, extra={sorted(feature_teams - team_set)}"
        )

    if tournament_start is not None:
        for col in pre_tournament_features.columns:
            if "date" not in col.lower() and "as_of" not in col.lower():
                continue
            values = pd.to_datetime(pre_tournament_features[col], errors="coerce").dropna()
            if not values.empty and (values >= tournament_start).any():
                errors.append(f"pre_tournament_features column {col} contains dates on/after tournament start {tournament_start.date()}")

    return HistoricalWorldCupValidationResult(tuple(errors), tuple(warnings))


def _require_columns(frame: pd.DataFrame, required: set[str], name: str, errors: list[str]) -> None:
    missing = required - set(frame.columns)
    if missing:
        errors.append(f"{name} missing required columns: {sorted(missing)}")


def _stage_key(value: object) -> str:
    return str(value).strip().lower().replace(" ", "_").replace("-", "_")
