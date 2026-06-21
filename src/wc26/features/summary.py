"""Summary helpers for match feature artifacts and fixture-team coverage."""

from __future__ import annotations

from typing import Any

import pandas as pd


REQUIRED_MATCH_FEATURE_COLUMNS = ("date", "team_a", "team_b", "goals_a", "goals_b")


def _team_set(df: pd.DataFrame, columns: tuple[str, str] = ("team_a", "team_b")) -> set[str]:
    teams: set[str] = set()
    for col in columns:
        if col in df.columns:
            values = df[col].dropna().astype(str).str.strip()
            teams.update(value for value in values if value)
    return teams


def summarize_match_features(matches: pd.DataFrame, fixtures: pd.DataFrame | None = None) -> dict[str, Any]:
    """Return a compact data-quality summary for match features and fixture coverage."""
    missing_required = [col for col in REQUIRED_MATCH_FEATURE_COLUMNS if col not in matches.columns]
    if missing_required:
        raise ValueError(f"Missing match feature columns: {missing_required}")

    working = matches.copy()
    working["date"] = pd.to_datetime(working["date"], errors="coerce")
    match_teams = _team_set(working)
    missing_counts = {col: int(working[col].isna().sum()) for col in REQUIRED_MATCH_FEATURE_COLUMNS}
    competitions = []
    if "competition" in working.columns:
        competitions = sorted(value for value in working["competition"].dropna().astype(str).str.strip().unique() if value)

    fixture_teams: set[str] = set()
    missing_fixture_teams: list[str] = []
    if fixtures is not None:
        fixture_teams = _team_set(fixtures)
        missing_fixture_teams = sorted(fixture_teams - match_teams)

    valid_dates = working["date"].dropna()
    return {
        "matches": int(len(working)),
        "date_min": valid_dates.min().date().isoformat() if not valid_dates.empty else None,
        "date_max": valid_dates.max().date().isoformat() if not valid_dates.empty else None,
        "teams": int(len(match_teams)),
        "competitions": competitions,
        "missing_required_counts": missing_counts,
        "latest_match_date": valid_dates.max().date().isoformat() if not valid_dates.empty else None,
        "fixture_teams": int(len(fixture_teams)),
        "fixture_teams_missing_from_history": missing_fixture_teams,
        "fixture_team_coverage_complete": fixtures is None or not missing_fixture_teams,
    }
