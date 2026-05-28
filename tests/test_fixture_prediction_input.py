from __future__ import annotations

import pandas as pd

from wc26.features.fixture_inputs import build_fixture_prediction_input
from wc26.features.team_match_long import build_team_match_long
from wc26.features.team_state import add_team_state_features
from wc26.ingestion.fixtures import normalize_fixture_frame


def test_build_fixture_prediction_input_attaches_state_and_ratings() -> None:
    history = pd.DataFrame(
        [
            {"date": "2025-01-01", "competition": "Friendly", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0},
            {"date": "2025-02-01", "competition": "Friendly", "team_a": "A", "team_b": "C", "goals_a": 1, "goals_b": 1},
        ]
    )
    state = add_team_state_features(build_team_match_long(history))
    ratings = pd.DataFrame(
        [
            {"date": "2025-01-01", "team": "A", "rating": 1000},
            {"date": "2025-01-01", "team": "B", "rating": 900},
        ]
    )
    fixtures = normalize_fixture_frame(pd.DataFrame([{"stage": "group", "team_a": "A", "team_b": "B"}]))

    out = build_fixture_prediction_input(fixtures, state, ratings, as_of_date="2025-03-01")

    assert "rolling_goals_for_a" in out.columns
    assert "rolling_goals_for_b" in out.columns
    assert out.loc[0, "rating_a"] == 1000
    assert out.loc[0, "rating_b"] == 900
    assert str(out.loc[0, "feature_as_of_date"]) == "2025-03-01"
