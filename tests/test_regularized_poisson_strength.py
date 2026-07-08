from __future__ import annotations

import math

import pandas as pd

from scripts.run_final_pipeline import _regularized_poisson_strength_params
from wc26.models.regularized_poisson import RegularizedPoissonStrengthModel


def _synthetic_matches() -> pd.DataFrame:
    rows = []
    for idx in range(8):
        rows.extend(
            [
                {
                    "date": f"2024-01-{idx + 1:02d}",
                    "team_a": "Attackers",
                    "team_b": "Leaky",
                    "goals_a": 4,
                    "goals_b": 0,
                    "neutral_site": True,
                    "rating_diff": 120,
                    "rating_rank_diff": -20,
                    "bookmaker_odds_diff": -999,
                },
                {
                    "date": f"2024-02-{idx + 1:02d}",
                    "team_a": "Balanced",
                    "team_b": "Leaky",
                    "goals_a": 2,
                    "goals_b": 1,
                    "neutral_site": True,
                    "rating_diff": 40,
                    "rating_rank_diff": -5,
                    "bookmaker_odds_diff": -500,
                },
                {
                    "date": f"2024-03-{idx + 1:02d}",
                    "team_a": "Defenders",
                    "team_b": "Balanced",
                    "goals_a": 1,
                    "goals_b": 0,
                    "neutral_site": True,
                    "rating_diff": 25,
                    "rating_rank_diff": -3,
                    "bookmaker_odds_diff": 500,
                },
                {
                    "date": f"2024-04-{idx + 1:02d}",
                    "team_a": "Attackers",
                    "team_b": "Defenders",
                    "goals_a": 1,
                    "goals_b": 1,
                    "neutral_site": True,
                    "rating_diff": 60,
                    "rating_rank_diff": -8,
                    "bookmaker_odds_diff": -200,
                },
            ]
        )
    return pd.DataFrame(rows)


def test_regularized_poisson_strength_fits_and_probabilities_sum_to_one() -> None:
    model = RegularizedPoissonStrengthModel(max_iter=120).fit(_synthetic_matches())

    lambda_a, lambda_b = model.predict_score_rates("Attackers", "Balanced", neutral_site=True)
    probs = model.predict_match_outcome_probs("Attackers", "Balanced", neutral_site=True)

    assert lambda_a > 0
    assert lambda_b > 0
    assert set(probs) == {"team_a_win", "draw", "team_b_win"}
    assert abs(sum(probs.values()) - 1.0) < 1e-6


def test_stronger_attack_and_weaker_opposing_defense_increase_lambda() -> None:
    model = RegularizedPoissonStrengthModel(max_iter=120).fit(_synthetic_matches())

    vs_leaky, _ = model.predict_score_rates("Attackers", "Leaky", neutral_site=True)
    vs_defenders, _ = model.predict_score_rates("Attackers", "Defenders", neutral_site=True)
    balanced_vs_leaky, _ = model.predict_score_rates("Balanced", "Leaky", neutral_site=True)

    assert vs_leaky > vs_defenders
    assert vs_leaky > balanced_vs_leaky


def test_unseen_teams_shrink_to_sane_global_fallback() -> None:
    model = RegularizedPoissonStrengthModel(max_iter=120).fit(_synthetic_matches())

    lambda_a, lambda_b = model.predict_score_rates("Unseen A", "Unseen B", neutral_site=True)

    assert model.min_rate <= lambda_a <= model.max_rate
    assert model.min_rate <= lambda_b <= model.max_rate
    assert math.isclose(lambda_a, lambda_b, rel_tol=1e-9)


def test_missing_optional_covariates_do_not_crash() -> None:
    matches = _synthetic_matches()[["team_a", "team_b", "goals_a", "goals_b", "neutral_site"]]
    model = RegularizedPoissonStrengthModel(max_iter=80).fit(matches)

    lambda_a, lambda_b = model.predict_score_rates("Attackers", "Leaky", neutral_site=True, context={})

    assert lambda_a > 0
    assert lambda_b > 0


def test_odds_columns_are_not_used_even_if_present() -> None:
    model = RegularizedPoissonStrengthModel(
        max_iter=80,
        covariate_allowlist=["rating_diff", "bookmaker_odds_diff", "market_implied_probability"],
    ).fit(_synthetic_matches())

    assert all("odds" not in name.lower() for name in model.coefficients_)
    assert all("market" not in name.lower() for name in model.coefficients_)
    low_odds_context = {"rating_diff": 10, "bookmaker_odds_diff": -1_000_000, "market_implied_probability": 0.99}
    high_odds_context = {"rating_diff": 10, "bookmaker_odds_diff": 1_000_000, "market_implied_probability": 0.01}

    low = model.predict_score_rates("Attackers", "Balanced", neutral_site=True, context=low_odds_context)
    high = model.predict_score_rates("Attackers", "Balanced", neutral_site=True, context=high_odds_context)

    assert low == high


def test_sample_weights_change_regularized_poisson_fit() -> None:
    matches = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 5, "goals_b": 0, "neutral_site": True, "sample_weight": 0.05},
            {"team_a": "A", "team_b": "B", "goals_a": 0, "goals_b": 2, "neutral_site": True, "sample_weight": 2.0},
            {"team_a": "B", "team_b": "A", "goals_a": 2, "goals_b": 0, "neutral_site": True, "sample_weight": 2.0},
            {"team_a": "B", "team_b": "A", "goals_a": 0, "goals_b": 5, "neutral_site": True, "sample_weight": 0.05},
        ]
    )

    weighted = RegularizedPoissonStrengthModel(max_iter=120).fit(matches)
    unweighted = RegularizedPoissonStrengthModel(max_iter=120).fit(matches.drop(columns=["sample_weight"]))

    weighted_a, weighted_b = weighted.predict_score_rates("A", "B", neutral_site=True)
    unweighted_a, unweighted_b = unweighted.predict_score_rates("A", "B", neutral_site=True)

    assert weighted_b > weighted_a
    assert abs(weighted_a - unweighted_a) + abs(weighted_b - unweighted_b) > 0.05


def test_covariate_direction_normalizes_rank_and_defensive_diffs() -> None:
    model = RegularizedPoissonStrengthModel(max_iter=20)
    values = {
        "rating_diff": 100,
        "rating_rank_diff": -10,
        "fifa_rank_diff": -15,
        "rolling_goals_for_diff": 0.8,
        "rolling_goals_against_diff": -0.6,
        "xg_diff_a_minus_b": 0.4,
        "xg_against_diff": -0.5,
    }

    assert model._covariate_value(values, "rating_diff", side=1) > 0
    assert model._covariate_value(values, "rating_rank_diff", side=1) > 0
    assert model._covariate_value(values, "fifa_rank_diff", side=1) > 0
    assert model._covariate_value(values, "rolling_goals_for_diff", side=1) > 0
    assert model._covariate_value(values, "rolling_goals_against_diff", side=1) > 0
    assert model._covariate_value(values, "xg_diff_a_minus_b", side=1) > 0
    assert model._covariate_value(values, "xg_against_diff", side=1) > 0
    assert model._covariate_value(values, "rating_diff", side=-1) < 0


def test_coefficient_diagnostics_reports_expected_signs() -> None:
    model = RegularizedPoissonStrengthModel(max_iter=80).fit(_synthetic_matches())

    diagnostics = model.coefficient_diagnostics()

    assert {"feature", "coefficient", "expected_sign", "sign_warning", "interpretation"} == set(diagnostics.columns)
    assert "rating_diff" in set(diagnostics["feature"])


def test_fixture_rows_match_pipeline_contract() -> None:
    model = RegularizedPoissonStrengthModel(max_iter=80).fit(_synthetic_matches())
    fixtures = pd.DataFrame(
        [
            {
                "fixture_id": "f1",
                "date": "2026-06-11",
                "stage": "group",
                "group": "A",
                "team_a": "Attackers",
                "team_b": "Leaky",
                "neutral_site": True,
                "rating_diff": 100,
            }
        ]
    )

    out = model.predict_fixture_rows(fixtures)

    assert list(out.columns) == [
        "fixture_id",
        "date",
        "stage",
        "group",
        "team_a",
        "team_b",
        "neutral_site",
        "lambda_a",
        "lambda_b",
        "p_team_a_win",
        "p_draw",
        "p_team_b_win",
        "model_name",
        "model_variant",
    ]
    assert out.loc[0, "model_name"] == "regularized_poisson_strength"
    assert out.loc[0, "model_variant"] == "regularized_poisson_v1"


def test_team_snapshots_hydrate_dynamic_knockout_contexts() -> None:
    model = RegularizedPoissonStrengthModel(max_iter=80, covariate_allowlist=["rating_diff"]).fit(_synthetic_matches())
    snapshots = pd.DataFrame(
        [
            {"date": "2026-06-01", "team_a": "Attackers", "team_b": "Balanced", "team_a_rating": 2000, "team_b_rating": 1500},
        ]
    )
    model.set_team_feature_snapshots(snapshots)

    hydrated = model.predict_score_rates("Attackers", "Balanced", neutral_site=True, context={"stage": "round_of_32"})
    explicit = model.predict_score_rates(
        "Attackers",
        "Balanced",
        neutral_site=True,
        context={"team_a_rating": 2000, "team_b_rating": 1500, "rating_diff": 500},
    )

    assert hydrated == explicit


def test_final_pipeline_config_params_accept_allowlist_and_exclude_odds() -> None:
    params = _regularized_poisson_strength_params(
        {
            "model_name": "regularized_poisson_strength",
            "model_variant": "regularized_poisson_v1",
            "team_regularization": 7,
            "covariate_regularization": 9,
            "max_iter": 44,
            "covariate_allowlist": ["rating_diff", "odds_edge"],
        }
    )

    model = RegularizedPoissonStrengthModel(**params).fit(_synthetic_matches())

    assert params["team_regularization"] == 7.0
    assert params["max_iter"] == 44
    assert "odds_edge" not in model.coefficients_
