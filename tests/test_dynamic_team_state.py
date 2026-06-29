from __future__ import annotations

import pandas as pd

from wc26.features.dynamic_team_state import DYNAMIC_TEAM_STATE_COLUMNS, build_dynamic_team_state


def _matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "Strong", "team_b": "Weak", "goals_a": 3, "goals_b": 0},
            {"date": "2025-02-01", "team_a": "Strong", "team_b": "Defensive", "goals_a": 2, "goals_b": 0},
            {"date": "2025-03-01", "team_a": "Weak", "team_b": "Defensive", "goals_a": 0, "goals_b": 1},
            {"date": "2027-01-01", "team_a": "Weak", "team_b": "Strong", "goals_a": 9, "goals_b": 0},
        ]
    )


def test_dynamic_team_state_required_columns_and_no_leakage() -> None:
    state = build_dynamic_team_state(_matches(), as_of_date="2026-01-01")

    assert list(state.columns) == DYNAMIC_TEAM_STATE_COLUMNS
    weak = state[state["team"].eq("Weak")].iloc[0]
    assert weak["recent_goals_for_per_match"] < 1.0


def test_dynamic_team_state_fallbacks_and_ordering() -> None:
    ratings = pd.DataFrame(
        [
            {"date": "2025-01-01", "team": "Strong", "rating": 2000, "rating_rank": 1},
            {"date": "2025-01-01", "team": "Weak", "rating": 1300, "rating_rank": 80},
            {"date": "2025-01-01", "team": "Defensive", "rating": 1700, "rating_rank": 30},
            {"date": "2025-01-01", "team": "NoHistory", "rating": 1500, "rating_rank": 50},
        ]
    )
    events = pd.DataFrame(
        [
            {"date": "2025-01-01", "team": "Strong", "xg_for_per90": 2.4, "xg_against_per90": 0.7, "shots_for_per90": 15, "shots_against_per90": 5, "event_source_coverage_score": 1.0},
            {"date": "2025-01-01", "team": "Weak", "xg_for_per90": 0.5, "xg_against_per90": 2.1, "shots_for_per90": 4, "shots_against_per90": 16, "event_source_coverage_score": 1.0},
        ]
    )
    state = build_dynamic_team_state(_matches(), ratings=ratings, team_event_features=events, as_of_date="2026-01-01")

    strong = state[state["team"].eq("Strong")].iloc[0]
    weak = state[state["team"].eq("Weak")].iloc[0]
    defensive = state[state["team"].eq("Defensive")].iloc[0]
    no_history = state[state["team"].eq("NoHistory")].iloc[0]
    assert strong["attack_score"] > weak["attack_score"]
    assert defensive["defense_score"] > weak["defense_score"]
    assert no_history["uncertainty_score"] > strong["uncertainty_score"]


def test_dynamic_team_state_missing_ratings_fallback() -> None:
    state = build_dynamic_team_state(_matches(), ratings=None, team_event_features=None, as_of_date="2026-01-01")

    assert state["rating_score"].between(0, 1).all()
    assert state["overall_strength_score"].between(0, 1).all()
