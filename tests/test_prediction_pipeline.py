from __future__ import annotations

import pandas as pd

from wc26.features.fixture_inputs import build_fixture_prediction_input
from wc26.features.team_match_long import build_team_match_long
from wc26.features.team_state import add_team_state_features
from wc26.ingestion.fixtures import normalize_fixture_frame
from wc26.models.baseline_v2 import FeatureAwareBaselineModel


def test_feature_ready_fixture_input_feeds_baseline_v2_predictions() -> None:
    history = pd.DataFrame(
        [
            {"date": "2025-01-01", "competition": "Friendly", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0},
            {"date": "2025-02-01", "competition": "Friendly", "team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 1},
            {"date": "2025-03-01", "competition": "Friendly", "team_a": "C", "team_b": "A", "goals_a": 0, "goals_b": 1},
        ]
    )
    state = add_team_state_features(build_team_match_long(history))
    fixtures = normalize_fixture_frame(pd.DataFrame([{"stage": "group", "group": "A", "team_a": "A", "team_b": "B"}]))
    fixture_input = build_fixture_prediction_input(fixtures, team_state_features=state, as_of_date="2025-04-01")
    model = FeatureAwareBaselineModel().fit(history)

    predictions = model.predict_fixture_rows(fixture_input)

    assert predictions.loc[0, "fixture_id"] == fixture_input.loc[0, "fixture_id"]
    assert {"lambda_a", "lambda_b", "p_team_a_win", "p_draw", "p_team_b_win"}.issubset(predictions.columns)
