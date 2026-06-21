"""Match-level feature table construction."""

from __future__ import annotations

import pandas as pd

from wc26.features.rolling_form import add_rolling_goal_form
from wc26.utils.ids import canonical_match_id


BASE_COLUMNS = ["team_a", "team_b", "date", "competition", "goals_a", "goals_b"]
OPTIONAL_CONTEXT_COLUMNS = [
    "match_id",
    "tournament",
    "city",
    "country",
    "neutral_site",
    "venue",
    "stage",
    "source",
    "source_match_id",
    "xg_a",
    "xg_b",
]


def build_match_features(matches: pd.DataFrame, rolling_window: int = 5) -> pd.DataFrame:
    """Build a compact match feature table for baseline modeling."""
    missing = set(BASE_COLUMNS) - set(matches.columns)
    if missing:
        raise ValueError(f"Missing columns for feature build: {sorted(missing)}")

    working = matches.copy()
    if "match_id" not in working.columns:
        working["match_id"] = working.apply(
            lambda row: canonical_match_id(
                match_date=row["date"],
                competition=row["competition"],
                team_a=row["team_a"],
                team_b=row["team_b"],
                source=row["source"] if "source" in working.columns else None,
                source_match_id=row["source_match_id"] if "source_match_id" in working.columns else None,
            ),
            axis=1,
        )

    selected_columns = BASE_COLUMNS + [col for col in OPTIONAL_CONTEXT_COLUMNS if col in working.columns]
    feats = add_rolling_goal_form(working[selected_columns].copy(), window=rolling_window)
    feats["goal_diff_a_minus_b"] = feats["goals_a"] - feats["goals_b"]
    feats["rolling_form_diff"] = feats["rolling_goals_for_a"] - feats["rolling_goals_for_b"]
    if {"xg_a", "xg_b"}.issubset(feats.columns):
        feats["xg_diff_a_minus_b"] = feats["xg_a"] - feats["xg_b"]

    return feats.sort_values("date").reset_index(drop=True)
