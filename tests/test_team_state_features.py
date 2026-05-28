from __future__ import annotations

import pandas as pd

from wc26.features.team_match_long import build_team_match_long
from wc26.features.team_state import add_team_state_features, latest_team_state


def test_team_state_features_use_prior_matches_only() -> None:
    matches = pd.DataFrame(
        [
            {"date": "2025-01-01", "competition": "Friendly", "team_a": "A", "team_b": "B", "goals_a": 4, "goals_b": 0},
            {"date": "2025-01-10", "competition": "Friendly", "team_a": "A", "team_b": "C", "goals_a": 2, "goals_b": 1},
        ]
    )
    long_df = build_team_match_long(matches)

    out = add_team_state_features(long_df, rolling_window=5)
    team_a_second = out[(out["team"] == "A") & (out["opponent"] == "C")].iloc[0]

    assert team_a_second["rolling_goals_for"] == 4.0
    assert team_a_second["rolling_goals_against"] == 0.0


def test_team_state_features_include_opponent_adjusted_columns() -> None:
    long_df = build_team_match_long(
        pd.DataFrame(
            [
                {"date": "2025-01-01", "competition": "Friendly", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0},
                {"date": "2025-01-02", "competition": "Friendly", "team_a": "C", "team_b": "D", "goals_a": 0, "goals_b": 3},
                {"date": "2025-01-10", "competition": "Friendly", "team_a": "A", "team_b": "D", "goals_a": 1, "goals_b": 1},
            ]
        )
    )

    out = add_team_state_features(long_df, rolling_window=3)

    assert "opp_adjusted_attack" in out.columns
    assert "opp_adjusted_defense" in out.columns
    assert out["opp_adjusted_attack"].notna().all()


def test_latest_team_state_returns_latest_row_per_team() -> None:
    long_df = build_team_match_long(
        pd.DataFrame(
            [
                {"date": "2025-01-01", "competition": "Friendly", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
                {"date": "2025-02-01", "competition": "Friendly", "team_a": "A", "team_b": "C", "goals_a": 2, "goals_b": 0},
            ]
        )
    )
    state = add_team_state_features(long_df)

    latest = latest_team_state(state, as_of_date="2025-01-15")

    assert set(latest["team"]) == {"A", "B"}
    assert latest["as_of_date"].astype(str).unique().tolist() == ["2025-01-15"]


def test_latest_team_state_includes_latest_completed_match_for_future_state() -> None:
    long_df = build_team_match_long(
        pd.DataFrame(
            [
                {"date": "2025-01-01", "competition": "Friendly", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
                {"date": "2025-02-01", "competition": "Friendly", "team_a": "A", "team_b": "C", "goals_a": 5, "goals_b": 0},
            ]
        )
    )
    state = add_team_state_features(long_df, rolling_window=5)

    latest = latest_team_state(state, as_of_date="2025-03-01")
    team_a = latest[latest["team"] == "A"].iloc[0]

    assert team_a["date"].strftime("%Y-%m-%d") == "2025-02-01"
    assert team_a["rolling_goals_for"] == 3.0


def test_latest_team_state_respects_configured_rolling_window() -> None:
    long_df = build_team_match_long(
        pd.DataFrame(
            [
                {"date": "2025-01-01", "competition": "Friendly", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
                {"date": "2025-02-01", "competition": "Friendly", "team_a": "A", "team_b": "C", "goals_a": 5, "goals_b": 0},
                {"date": "2025-03-01", "competition": "Friendly", "team_a": "A", "team_b": "D", "goals_a": 9, "goals_b": 0},
            ]
        )
    )
    state = add_team_state_features(long_df, rolling_window=2)

    latest = latest_team_state(state, as_of_date="2025-04-01")
    team_a = latest[latest["team"] == "A"].iloc[0]

    assert team_a["rolling_goals_for"] == 7.0
