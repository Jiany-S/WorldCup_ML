"""Validation and normalization for known tournament results."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import pandas as pd

from wc26.app.scenario_state import KnownMatchResult

RESULT_COLUMNS = [
    "fixture_id",
    "match_no",
    "stage",
    "team_a",
    "team_b",
    "goals_a",
    "goals_b",
    "winner",
    "loser",
    "decided_by",
]
KNOCKOUT_STAGES = {"round_of_32", "round_of_16", "quarter_final", "semi_final", "final", "third_place"}


def normalize_known_results(known_results: pd.DataFrame | Iterable[dict[str, Any]] | None) -> pd.DataFrame:
    """Return known results in the canonical schema."""
    if known_results is None:
        return pd.DataFrame(columns=RESULT_COLUMNS)
    if isinstance(known_results, pd.DataFrame):
        frame = known_results.copy()
    else:
        rows = [row.__dict__ if isinstance(row, KnownMatchResult) else dict(row) for row in known_results]
        frame = pd.DataFrame(rows)
    for column in RESULT_COLUMNS:
        if column not in frame.columns:
            frame[column] = None
    frame = frame[RESULT_COLUMNS].copy()
    if frame.empty:
        return frame
    frame["stage"] = frame["stage"].fillna("group").astype(str).str.strip().str.lower()
    frame["team_a"] = frame["team_a"].astype(str).str.strip()
    frame["team_b"] = frame["team_b"].astype(str).str.strip()
    frame["goals_a"] = pd.to_numeric(frame["goals_a"], errors="raise").astype(int)
    frame["goals_b"] = pd.to_numeric(frame["goals_b"], errors="raise").astype(int)
    frame["match_no"] = pd.to_numeric(frame["match_no"], errors="coerce").astype("Int64")
    frame["fixture_id"] = frame["fixture_id"].where(frame["fixture_id"].notna(), None)
    frame["fixture_id"] = frame["fixture_id"].apply(lambda value: None if value in ("", "nan", "<NA>") else value)
    frame["winner"] = frame["winner"].where(frame["winner"].notna(), None)
    frame["loser"] = frame["loser"].where(frame["loser"].notna(), None)
    frame["decided_by"] = frame["decided_by"].fillna("regular_time").astype(str).str.strip().str.lower()
    return frame


def validate_known_results(known_results: pd.DataFrame, fixtures: pd.DataFrame | None = None) -> pd.DataFrame:
    """Validate known result consistency and return the normalized frame."""
    frame = normalize_known_results(known_results)
    if frame.empty:
        return frame
    if (frame["goals_a"] < 0).any() or (frame["goals_b"] < 0).any():
        raise ValueError("Known results cannot contain negative goals")
    for row in frame.itertuples(index=False):
        teams = {str(row.team_a), str(row.team_b)}
        if str(row.team_a) == "" or str(row.team_b) == "" or str(row.team_a) == str(row.team_b):
            raise ValueError("Known results must include two different teams")
        winner = None if row.winner is None or pd.isna(row.winner) or str(row.winner) == "" else str(row.winner)
        loser = None if row.loser is None or pd.isna(row.loser) or str(row.loser) == "" else str(row.loser)
        if winner is not None and winner not in teams:
            raise ValueError(f"Known result winner '{winner}' is not in match {sorted(teams)}")
        if loser is not None and loser not in teams:
            raise ValueError(f"Known result loser '{loser}' is not in match {sorted(teams)}")
        if winner is not None and loser is not None and winner == loser:
            raise ValueError("Known result winner and loser must differ")
        if row.stage in KNOCKOUT_STAGES:
            inferred = _infer_winner(str(row.team_a), str(row.team_b), int(row.goals_a), int(row.goals_b), winner)
            if inferred is None:
                raise ValueError("Knockout known results need a winner when goals are tied")
            if winner is not None and winner != inferred:
                raise ValueError("Known result winner conflicts with match score")
    _validate_duplicates(frame)
    if fixtures is not None:
        _validate_fixture_matches(frame, fixtures)
    return frame


def known_result_lookup(frame: pd.DataFrame) -> dict[str, dict[Any, dict[str, Any]]]:
    """Return lookup maps by fixture id and match number."""
    normalized = normalize_known_results(frame)
    by_fixture = {
        row.fixture_id: row._asdict()
        for row in normalized.itertuples(index=False)
        if row.fixture_id is not None and not pd.isna(row.fixture_id)
    }
    by_match_no = {
        int(row.match_no): row._asdict()
        for row in normalized.itertuples(index=False)
        if row.match_no is not pd.NA and not pd.isna(row.match_no)
    }
    by_stage_teams = {
        _stage_team_key(row.stage, row.team_a, row.team_b): row._asdict()
        for row in normalized.itertuples(index=False)
    }
    return {"fixture_id": by_fixture, "match_no": by_match_no, "stage_teams": by_stage_teams}


def result_key(row: pd.Series | dict[str, Any]) -> tuple[str, Any] | None:
    """Return the primary lock key for a fixture/result row."""
    value = row.get("fixture_id")
    if value is not None and not pd.isna(value) and str(value) != "":
        return ("fixture_id", value)
    match_no = row.get("match_no")
    if match_no is not None and not pd.isna(match_no):
        return ("match_no", int(match_no))
    return None


def _infer_winner(team_a: str, team_b: str, goals_a: int, goals_b: int, explicit: str | None) -> str | None:
    if goals_a > goals_b:
        return team_a
    if goals_b > goals_a:
        return team_b
    return explicit


def _validate_duplicates(frame: pd.DataFrame) -> None:
    for column in ("fixture_id", "match_no"):
        subset = frame[frame[column].notna() & frame[column].astype(str).ne("")]
        if subset.empty:
            continue
        duplicated = subset[column].duplicated(keep=False)
        if duplicated.any():
            raise ValueError(f"Duplicate known result for {column}: {subset.loc[duplicated, column].tolist()}")
    stage_team_keys = frame.apply(lambda row: _stage_team_key(row["stage"], row["team_a"], row["team_b"]), axis=1)
    duplicated = stage_team_keys.duplicated(keep=False)
    if duplicated.any():
        raise ValueError(f"Duplicate known result for stage/team key: {stage_team_keys[duplicated].tolist()}")


def _validate_fixture_matches(frame: pd.DataFrame, fixtures: pd.DataFrame) -> None:
    fixture_by_id = fixtures.set_index("fixture_id").to_dict(orient="index") if "fixture_id" in fixtures.columns else {}
    fixture_by_no = {}
    if "match_no" in fixtures.columns:
        numbered = fixtures[fixtures["match_no"].notna()].copy()
        if not numbered.empty:
            numbered["match_no"] = pd.to_numeric(numbered["match_no"], errors="coerce")
            numbered = numbered[numbered["match_no"].notna()]
            fixture_by_no = numbered.drop_duplicates("match_no").set_index("match_no").to_dict(orient="index")
    for row in frame.itertuples(index=False):
        fixture = None
        if row.fixture_id in fixture_by_id:
            fixture = fixture_by_id[row.fixture_id]
        elif row.match_no is not pd.NA and not pd.isna(row.match_no) and int(row.match_no) in fixture_by_no:
            fixture = fixture_by_no[int(row.match_no)]
        if fixture is None:
            stage_team_key = _stage_team_key(row.stage, row.team_a, row.team_b)
            fixture_matches = fixtures[
                fixtures.apply(
                    lambda fixture_row: _stage_team_key(
                        fixture_row.get("stage", "group"), fixture_row["team_a"], fixture_row["team_b"]
                    )
                    == stage_team_key,
                    axis=1,
                )
            ]
            if not fixture_matches.empty:
                fixture = fixture_matches.iloc[0].to_dict()
        if fixture is None:
            continue
        expected = {str(fixture["team_a"]), str(fixture["team_b"])}
        actual = {str(row.team_a), str(row.team_b)}
        if expected != actual:
            raise ValueError(f"Known result teams {sorted(actual)} do not match fixture teams {sorted(expected)}")


def _stage_team_key(stage: object, team_a: object, team_b: object) -> tuple[str, tuple[str, str]]:
    return (str(stage).strip().lower(), tuple(sorted([str(team_a).strip(), str(team_b).strip()])))
