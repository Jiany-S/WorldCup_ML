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


def _rated_training_rows() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "team_a": "A",
                "team_b": "B",
                "goals_a": 2,
                "goals_b": 0,
                "team_a_rating": 1800,
                "team_b_rating": 1200,
                "team_a_rating_rank": 2,
                "team_b_rating_rank": 80,
                "rolling_goals_for_a": 2.1,
                "rolling_goals_for_b": 0.8,
                "rolling_goals_against_a": 0.7,
                "rolling_goals_against_b": 1.9,
                "rating_diff": 600,
                "rating_rank_diff": -78,
            },
            {
                "date": "2025-02-01",
                "team_a": "B",
                "team_b": "A",
                "goals_a": 0,
                "goals_b": 1,
                "team_a_rating": 1210,
                "team_b_rating": 1810,
                "team_a_rating_rank": 79,
                "team_b_rating_rank": 1,
                "rolling_goals_for_a": 0.9,
                "rolling_goals_for_b": 2.2,
                "rolling_goals_against_a": 2.0,
                "rolling_goals_against_b": 0.6,
                "rating_diff": -600,
                "rating_rank_diff": 78,
            },
        ]
    )


def test_feature_aware_baseline_outputs_valid_probabilities_without_features() -> None:
    model = FeatureAwareBaselineModel().fit(_training_rows())

    probs = model.predict_match_outcome_probs("A", "B", neutral_site=True)

    assert all(0 <= value <= 1 for value in probs.values())
    assert abs(sum(probs.values()) - 1.0) < 1e-6


def test_feature_aware_baseline_safer_defaults_disable_rank_weight() -> None:
    model = FeatureAwareBaselineModel()

    assert model.form_weight == 0.10
    assert model.defense_weight == 0.06
    assert model.rating_weight == 0.08
    assert model.rank_weight == 0.0
    assert model.max_log_adjustment == 0.35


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


def test_feature_aware_baseline_large_rank_gap_is_not_extreme_by_default() -> None:
    training = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 1},
            {"team_a": "B", "team_b": "A", "goals_a": 1, "goals_b": 1},
        ]
    )
    model = FeatureAwareBaselineModel().fit(training)
    context = {"rating_diff": 0, "rating_rank_diff": -100}

    lambda_a, lambda_b = model.predict_score_rates("A", "B", neutral_site=True, context=context)

    assert max(lambda_a, lambda_b) / min(lambda_a, lambda_b) < 1.1


def test_feature_aware_baseline_fit_builds_latest_team_feature_lookup() -> None:
    model = FeatureAwareBaselineModel().fit(_rated_training_rows())

    assert model.team_feature_lookup_["A"]["rating"] == 1810
    assert model.team_feature_lookup_["A"]["rating_rank"] == 1
    assert model.team_feature_lookup_["A"]["rolling_goals_for"] == 2.2
    assert model.team_feature_lookup_["B"]["rating"] == 1210


def test_feature_aware_baseline_preserves_explicit_fixture_context() -> None:
    model = FeatureAwareBaselineModel().fit(_rated_training_rows())
    explicit_context = {
        "team_a_rating": 1500,
        "team_b_rating": 1490,
        "team_a_rating_rank": 20,
        "team_b_rating_rank": 21,
        "rating_diff": 10,
        "rating_rank_diff": -1,
    }

    hydrated = model.hydrate_context("A", "B", explicit_context)

    assert hydrated["team_a_rating"] == 1500
    assert hydrated["team_b_rating"] == 1490
    assert hydrated["rating_diff"] == 10
    assert hydrated["feature_context_source"] == "explicit+hydrated"


def test_feature_aware_baseline_hydrates_knockout_style_context() -> None:
    model = FeatureAwareBaselineModel().fit(_rated_training_rows())

    hydrated = model.hydrate_context("A", "B", {"stage": "round_of_32", "team_a": "A", "team_b": "B"})

    assert hydrated["team_a_rating"] == 1810
    assert hydrated["team_b_rating"] == 1210
    assert hydrated["rating_diff"] == 600
    assert hydrated["rating_rank_diff"] == -78
    assert hydrated["feature_context_source"] == "hydrated"


def test_feature_aware_baseline_hydrated_prediction_differs_from_plain_baseline() -> None:
    model = FeatureAwareBaselineModel().fit(_rated_training_rows())
    base_lambda_a, base_lambda_b = model.base_model.predict_score_rates("A", "B", neutral_site=True)

    lambda_a, lambda_b = model.predict_score_rates(
        "A",
        "B",
        neutral_site=True,
        context={"stage": "round_of_32"},
    )

    assert lambda_a > base_lambda_a
    assert (lambda_a, lambda_b) != (base_lambda_a, base_lambda_b)
    assert model.last_hydration_source_ == "hydrated"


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
