from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import audit_feature_redundancy, backtest_team_strength_model, report_odds_calibration
from wc26.odds.fair_odds import build_fair_odds, decimal_to_american, probability_to_decimal
from wc26.features.team_strength_indexes import build_team_strength_indexes, robust_zscore
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.calibrated_ensemble import CalibratedEnsembleModel
from wc26.models.regularized_team_strength import TeamStrengthModel
from wc26.models.sportmonks_enrichment import SportmonksEnrichedBaselineModel


def _write_team_strength_inputs(tmp_path: Path) -> tuple[Path, Path, Path]:
    team_match = pd.DataFrame(
        [
            {"provider_fixture_id": "1", "date": "2025-01-01", "team_id": "10", "team_name": "A", "home_away": "home", "goals_for": 2, "goals_against": 1},
            {"provider_fixture_id": "1", "date": "2025-01-01", "team_id": "20", "team_name": "B", "home_away": "away", "goals_for": 1, "goals_against": 2},
            {"provider_fixture_id": "2", "date": "2026-07-01", "team_id": "10", "team_name": "A", "home_away": "home", "goals_for": 9, "goals_against": 0},
            {"provider_fixture_id": "2", "date": "2026-07-01", "team_id": "20", "team_name": "B", "home_away": "away", "goals_for": 0, "goals_against": 9},
        ]
    )
    rolling = pd.DataFrame(
        [
            {
                "date": "2025-06-01",
                "team_id": "10",
                "team_name": "A",
                "prior_matches": 4,
                "goals_for_per_match": 2.0,
                "goals_against_per_match": 1.0,
                "xg_for_per_match": 1.5,
                "xg_against_per_match": 0.8,
                "shots_for_per_match": 10.0,
                "shots_against_per_match": 6.0,
                "shots_on_target_for_per_match": 4.0,
                "shots_on_target_against_per_match": 2.0,
                "pressure_for_per_match": 60.0,
                "pressure_against_per_match": 40.0,
                "lineup_coverage_rate": 1.0,
                "xg_coverage_rate": 1.0,
                "pressure_coverage_rate": 1.0,
                "sportmonks_coverage_score": 1.0,
                "leakage_safe": True,
                "source": "sportmonks",
            },
            {
                "date": "2025-06-01",
                "team_id": "20",
                "team_name": "B",
                "prior_matches": 1,
                "goals_for_per_match": 0.7,
                "goals_against_per_match": 1.8,
                "xg_for_per_match": pd.NA,
                "xg_against_per_match": pd.NA,
                "shots_for_per_match": 5.0,
                "shots_against_per_match": 11.0,
                "shots_on_target_for_per_match": 1.0,
                "shots_on_target_against_per_match": 5.0,
                "pressure_for_per_match": 30.0,
                "pressure_against_per_match": 70.0,
                "lineup_coverage_rate": 1.0,
                "xg_coverage_rate": 0.0,
                "pressure_coverage_rate": 1.0,
                "sportmonks_coverage_score": 0.8,
                "leakage_safe": True,
                "source": "sportmonks",
            },
            {
                "date": "2026-07-01",
                "team_id": "30",
                "team_name": "Future",
                "prior_matches": 1,
                "goals_for_per_match": 5.0,
                "goals_against_per_match": 0.1,
                "sportmonks_coverage_score": 1.0,
            },
        ]
    )
    fixture = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "sportmonks_team_a_id": "10", "sportmonks_team_b_id": "20", "team_a_rating": 1700, "team_b_rating": 1500}
        ]
    )
    team_match_path = tmp_path / "team_match.csv"
    rolling_path = tmp_path / "rolling.csv"
    fixture_path = tmp_path / "fixtures.csv"
    team_match.to_csv(team_match_path, index=False)
    rolling.to_csv(rolling_path, index=False)
    fixture.to_csv(fixture_path, index=False)
    return team_match_path, rolling_path, fixture_path


def test_team_strength_indexes_no_future_leakage_and_missing_xg(tmp_path: Path) -> None:
    team_match, rolling, fixture = _write_team_strength_inputs(tmp_path)
    indexes = build_team_strength_indexes(team_match, rolling, fixture_input=fixture, as_of_date="2026-06-10")

    assert "Future" not in set(indexes["team_name"])
    assert len(indexes) == 2
    team_b = indexes[indexes["team_name"].eq("B")].iloc[0]
    assert team_b["xg_coverage_rate"] == 0.0
    assert abs(team_b["attack_finishing_score"]) < abs(indexes["attack_creation_score"]).max()


def test_robust_zscore_winsorizes_extreme_values() -> None:
    z = robust_zscore(pd.Series([1, 1, 1, 2, 1000]))
    assert z.abs().max() <= 4.0


def test_low_match_and_coverage_shrinkage(tmp_path: Path) -> None:
    team_match, rolling, fixture = _write_team_strength_inputs(tmp_path)
    indexes = build_team_strength_indexes(team_match, rolling, fixture_input=fixture, as_of_date="2026-06-10")
    a = indexes[indexes["team_name"].eq("A")].iloc[0]
    b = indexes[indexes["team_name"].eq("B")].iloc[0]
    assert b["score_confidence"] < a["score_confidence"]
    assert abs(b["overall_team_strength_score"]) < 2.0


def test_team_strength_model_fallback_and_positive_lambdas(tmp_path: Path) -> None:
    train = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 1},
            {"team_a": "B", "team_b": "A", "goals_a": 1, "goals_b": 1},
        ]
    )
    fallback = TeamStrengthModel(index_path=tmp_path / "missing.csv").fit(train)
    baseline = FeatureAwareBaselineModel().fit(train)
    assert fallback.predict_score_rates("A", "B") == baseline.predict_score_rates("A", "B")

    team_match, rolling, fixture = _write_team_strength_inputs(tmp_path)
    indexes = build_team_strength_indexes(team_match, rolling, fixture_input=fixture, as_of_date="2026-06-10")
    index_path = tmp_path / "indexes.csv"
    indexes.to_csv(index_path, index=False)
    model = TeamStrengthModel(index_path=index_path).fit(train)
    lambda_a, lambda_b = model.predict_score_rates("A", "B", context=pd.Series({"sportmonks_team_a_id": "10", "sportmonks_team_b_id": "20"}))
    assert lambda_a > 0
    assert lambda_b > 0


def test_feature_redundancy_audit_flags_correlated_features(tmp_path: Path) -> None:
    rolling = pd.DataFrame(
        {
            "goals_for_per_match": [1, 2, 3, 4],
            "xg_for_per_match": [1, 2, 3, 4],
            "shots_for_per_match": [2, 3, 4, 5],
            "sportmonks_coverage_score": [1, 1, 1, 1],
        }
    )
    indexes = pd.DataFrame({"data_coverage_score": [1, 1], "xg_coverage_rate": [1, 0]})
    rolling_path = tmp_path / "rolling.csv"
    index_path = tmp_path / "indexes.csv"
    rolling.to_csv(rolling_path, index=False)
    indexes.to_csv(index_path, index=False)
    _, report = audit_feature_redundancy.build_redundancy_audit(rolling_path, index_path, threshold=0.8)
    assert "goals_for_per_match" in report
    assert "Features That Should Not Be Summed Directly" in report


def test_backtest_uses_time_splits(tmp_path: Path) -> None:
    team_match = pd.DataFrame(
        [
            {"provider_fixture_id": "1", "date": "2023-01-01", "team_id": "10", "team_name": "A", "home_away": "home", "goals_for": 2, "goals_against": 1},
            {"provider_fixture_id": "1", "date": "2023-01-01", "team_id": "20", "team_name": "B", "home_away": "away", "goals_for": 1, "goals_against": 2},
            {"provider_fixture_id": "2", "date": "2025-01-01", "team_id": "10", "team_name": "A", "home_away": "home", "goals_for": 1, "goals_against": 0},
            {"provider_fixture_id": "2", "date": "2025-01-01", "team_id": "20", "team_name": "B", "home_away": "away", "goals_for": 0, "goals_against": 1},
        ]
    )
    rolling = pd.DataFrame(
        [
            {"date": "2024-01-01", "team_id": "10", "team_name": "A", "prior_matches": 1, "goals_for_per_match": 2, "goals_against_per_match": 1, "sportmonks_coverage_score": 1.0},
            {"date": "2024-01-01", "team_id": "20", "team_name": "B", "prior_matches": 1, "goals_for_per_match": 1, "goals_against_per_match": 2, "sportmonks_coverage_score": 1.0},
        ]
    )
    team_match_path = tmp_path / "team_match.csv"
    rolling_path = tmp_path / "rolling.csv"
    team_match.to_csv(team_match_path, index=False)
    rolling.to_csv(rolling_path, index=False)
    metrics = backtest_team_strength_model.run_backtest(team_match_path, rolling_path, date_splits=["2024-01-01"])
    assert set(metrics["model_variant"]) == {
        "baseline_v2",
        "sportmonks_enriched_v1",
        "team_strength_v1_fixed",
        "team_strength_v1_learned",
        "calibrated_ensemble_v1",
    }
    assert metrics["n_predictions"].min() == 1


def test_backtest_diagnostics_explain_dropped_rows(tmp_path: Path) -> None:
    team_match = pd.DataFrame(
        [
            {"provider_fixture_id": "1", "date": "2025-01-01", "team_id": "10", "team_name": "A", "home_away": "home", "goals_for": pd.NA, "goals_against": pd.NA},
            {"provider_fixture_id": "1", "date": "2025-01-01", "team_id": "20", "team_name": "B", "home_away": "away", "goals_for": pd.NA, "goals_against": pd.NA},
        ]
    )
    rolling = pd.DataFrame(columns=["date", "team_id", "team_name"])
    team_match_path = tmp_path / "team_match.csv"
    rolling_path = tmp_path / "rolling.csv"
    team_match.to_csv(team_match_path, index=False)
    rolling.to_csv(rolling_path, index=False)
    metrics, diagnostics, coefficients, predictions = backtest_team_strength_model.run_backtest_details(
        team_match_path,
        rolling_path,
        date_splits=["2025-01-01"],
    )
    assert metrics.empty
    assert diagnostics["fixtures_dropped_missing_score"].iloc[0] == 1
    assert coefficients.empty
    assert predictions.empty


def test_team_strength_learned_coefficients_bounded(tmp_path: Path) -> None:
    team_match, rolling, fixture = _write_team_strength_inputs(tmp_path)
    indexes = build_team_strength_indexes(team_match, rolling, fixture_input=fixture, as_of_date="2026-06-10")
    index_path = tmp_path / "indexes.csv"
    indexes.to_csv(index_path, index=False)
    rows = []
    for idx in range(12):
        rows.append({"team_a": "A", "team_b": "B", "team_a_id": "10", "team_b_id": "20", "goals_a": 2 + idx % 2, "goals_b": 1})
    model = TeamStrengthModel(index_path=index_path, fit_coefficients=True).fit(pd.DataFrame(rows))
    coeffs = [
        model.coefficients.attack,
        model.coefficients.defense,
        model.coefficients.form,
        model.coefficients.pressure,
        model.coefficients.rating_prior,
    ]
    assert all(-0.2 <= value <= 0.2 for value in coeffs)


def test_fair_odds_decimal_american_and_margin() -> None:
    predictions = pd.DataFrame(
        [{"fixture_id": "f1", "team_a": "A", "team_b": "B", "p_team_a_win": 0.5, "p_draw": 0.25, "p_team_b_win": 0.25, "model_variant": "m"}]
    )
    odds = build_fair_odds(predictions, margin_pct=6)
    assert probability_to_decimal(0.5) == 2.0
    assert decimal_to_american(2.0) == 100
    assert odds["fair_decimal_team_a"].iloc[0] == 2.0
    assert odds["with_margin_decimal_team_a"].iloc[0] < 2.0


def test_odds_calibration_bucket_generation() -> None:
    frame = pd.DataFrame(
        [
            {
                "model_variant": "m",
                "p_favorite": 0.55,
                "favorite_won": True,
                "p_draw": 0.25,
                "draw_actual": False,
                "p_upset": 0.20,
                "upset_actual": False,
            },
            {
                "model_variant": "m",
                "p_favorite": 0.65,
                "favorite_won": False,
                "p_draw": 0.20,
                "draw_actual": False,
                "p_upset": 0.15,
                "upset_actual": True,
            },
        ]
    )
    buckets = report_odds_calibration.calibration_buckets(frame)
    assert set(buckets["target"]) == {"favorite_win", "draw", "upset"}


def test_existing_baselines_still_instantiate() -> None:
    assert FeatureAwareBaselineModel().model_name == "feature_aware_baseline_v2"
    assert SportmonksEnrichedBaselineModel().model_name == "sportmonks_enriched_baseline"


def test_calibrated_ensemble_positive_rates_and_between_components(tmp_path: Path) -> None:
    train = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 3, "goals_b": 0},
            {"team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 1},
            {"team_a": "B", "team_b": "A", "goals_a": 0, "goals_b": 2},
        ]
    )
    indexes = pd.DataFrame(
        [
            {"team_id": "10", "team_name": "A", "overall_attack_score": 2.0, "overall_defense_score": 2.0, "form_score": 1.0, "pressure_score": 0.0, "rating_prior_score": 0.0, "score_confidence": 1.0, "data_coverage_score": 1.0},
            {"team_id": "20", "team_name": "B", "overall_attack_score": -1.0, "overall_defense_score": -1.0, "form_score": -1.0, "pressure_score": 0.0, "rating_prior_score": 0.0, "score_confidence": 1.0, "data_coverage_score": 1.0},
        ]
    )
    index_path = tmp_path / "indexes.csv"
    indexes.to_csv(index_path, index=False)
    baseline = FeatureAwareBaselineModel().fit(train)
    team_strength = TeamStrengthModel(index_path=index_path).fit(train)
    ensemble = CalibratedEnsembleModel(
        team_strength_model=TeamStrengthModel(index_path=index_path),
        baseline_weight=0.5,
        team_strength_weight=0.5,
        edge_shrinkage=1.0,
        max_log_edge=10,
    ).fit(train)
    base_a, _ = baseline.predict_score_rates("A", "B")
    ts_a, _ = team_strength.predict_score_rates("A", "B")
    ens_a, ens_b = ensemble.predict_score_rates("A", "B")
    assert ens_a > 0
    assert ens_b > 0
    assert min(base_a, ts_a) <= ens_a <= max(base_a, ts_a)


def test_calibrated_ensemble_edge_shrinkage_reduces_favorite_probability(tmp_path: Path) -> None:
    train = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 4, "goals_b": 0},
            {"team_a": "A", "team_b": "B", "goals_a": 3, "goals_b": 0},
        ]
    )
    index_path = tmp_path / "missing.csv"
    loose = CalibratedEnsembleModel(team_strength_model=TeamStrengthModel(index_path=index_path), edge_shrinkage=1.0, max_log_edge=10).fit(train)
    shrunk = CalibratedEnsembleModel(team_strength_model=TeamStrengthModel(index_path=index_path), edge_shrinkage=0.5, max_log_edge=10).fit(train)
    assert shrunk.predict_match_outcome_probs("A", "B")["team_a_win"] < loose.predict_match_outcome_probs("A", "B")["team_a_win"]
