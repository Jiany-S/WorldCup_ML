from __future__ import annotations

import pandas as pd

from wc26.models.baseline_v2 import FeatureAwareBaselineModel


def _training_rows() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 1},
            {"team_a": "C", "team_b": "A", "goals_a": 0, "goals_b": 2},
        ]
    )


def test_feature_aware_baseline_outputs_valid_probabilities_without_features() -> None:
    model = FeatureAwareBaselineModel().fit(_training_rows())

    probs = model.predict_match_outcome_probs("A", "B", neutral_site=True)

    assert all(0 <= value <= 1 for value in probs.values())
    assert abs(sum(probs.values()) - 1.0) < 1e-6


def test_feature_aware_baseline_features_change_rate_direction() -> None:
    model = FeatureAwareBaselineModel().fit(_training_rows())
    weak_context = {
        "rolling_goals_for_a": 0.5,
        "rolling_goals_for_b": 2.5,
        "rolling_goals_against_a": 2.0,
        "rolling_goals_against_b": 0.5,
        "rating_diff": -200,
    }
    strong_context = {
        "rolling_goals_for_a": 2.5,
        "rolling_goals_for_b": 0.5,
        "rolling_goals_against_a": 0.5,
        "rolling_goals_against_b": 2.0,
        "rating_diff": 200,
    }

    weak_lambda_a, _ = model.predict_score_rates("A", "B", neutral_site=True, context=weak_context)
    strong_lambda_a, _ = model.predict_score_rates("A", "B", neutral_site=True, context=strong_context)

    assert strong_lambda_a > weak_lambda_a


def test_feature_aware_baseline_predicts_fixture_rows_schema() -> None:
    model = FeatureAwareBaselineModel().fit(_training_rows())
    fixtures = pd.DataFrame(
        [
            {
                "fixture_id": "fixture_1",
                "stage": "group",
                "group": "A",
                "team_a": "A",
                "team_b": "B",
                "neutral_site": True,
                "rolling_goals_for_a": 2.0,
                "rolling_goals_for_b": 1.0,
            }
        ]
    )

    out = model.predict_fixture_rows(fixtures)

    assert out.loc[0, "fixture_id"] == "fixture_1"
    assert out.loc[0, "lambda_a"] > 0
    assert abs(out[["p_team_a_win", "p_draw", "p_team_b_win"]].iloc[0].sum() - 1.0) < 1e-6
