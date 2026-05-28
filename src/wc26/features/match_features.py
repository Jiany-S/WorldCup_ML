"""Match-level feature table construction."""

from __future__ import annotations

import pandas as pd

from wc26.features.rolling_form import add_rolling_goal_form


BASE_COLUMNS = ["team_a", "team_b", "date", "competition", "goals_a", "goals_b"]
OPTIONAL_CONTEXT_COLUMNS = ["neutral_site", "venue", "stage", "source", "source_match_id"]


def build_match_features(matches: pd.DataFrame, rolling_window: int = 5) -> pd.DataFrame:
    """Build a compact match feature table for baseline modeling."""
    missing = set(BASE_COLUMNS) - set(matches.columns)
    if missing:
        raise ValueError(f"Missing columns for feature build: {sorted(missing)}")

    selected_columns = BASE_COLUMNS + [col for col in OPTIONAL_CONTEXT_COLUMNS if col in matches.columns]
    feats = add_rolling_goal_form(matches[selected_columns].copy(), window=rolling_window)
    feats["goal_diff_a_minus_b"] = feats["goals_a"] - feats["goals_b"]
    feats["rolling_form_diff"] = feats["rolling_goals_for_a"] - feats["rolling_goals_for_b"]

    return feats.sort_values("date").reset_index(drop=True)
