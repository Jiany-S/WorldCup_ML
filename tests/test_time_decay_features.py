from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import build_sportmonks_rolling_features
from wc26.features.head_to_head import HeadToHeadConfig, build_head_to_head_features
from wc26.features.time_decay import (
    apply_max_age,
    effective_sample_size,
    exponential_decay_weight,
    weighted_mean,
)
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.regularized_team_strength import TeamStrengthModel
from wc26.models.sportmonks_enrichment import SportmonksEnrichedBaselineModel


def test_exponential_decay_half_life_and_max_age() -> None:
    assert exponential_decay_weight(0, 180) == 1.0
    assert exponential_decay_weight(180, 180) == 0.5
    assert exponential_decay_weight(360, 180) == 0.25
    assert apply_max_age(0.25, 731, 730) == 0.0


def test_weighted_mean_and_effective_sample_size() -> None:
    assert weighted_mean([10, 0], [1, 0]) == 10.0
    assert weighted_mean([10, 0], [0.75, 0.25]) == 7.5
    assert effective_sample_size([1, 1, 1]) == 3.0
    assert effective_sample_size([1, 0, 0]) == 1.0


def test_exponential_rolling_uses_prior_matches_and_weights_latest_more(tmp_path: Path) -> None:
    rows = [
        {"provider_fixture_id": "old", "date": "2025-01-01", "team_id": "1", "team_name": "A", "goals_for": 0, "goals_against": 2, "has_lineups": True, "has_xg": False, "has_pressure": False, "sportmonks_coverage_score": 1},
        {"provider_fixture_id": "new", "date": "2025-06-01", "team_id": "1", "team_name": "A", "goals_for": 4, "goals_against": 0, "has_lineups": True, "has_xg": False, "has_pressure": False, "sportmonks_coverage_score": 1},
        {"provider_fixture_id": "future", "date": "2025-07-01", "team_id": "1", "team_name": "A", "goals_for": 9, "goals_against": 9, "has_lineups": True, "has_xg": False, "has_pressure": False, "sportmonks_coverage_score": 1},
    ]
    path = tmp_path / "team_match.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    features = build_sportmonks_rolling_features.build_rolling_features(
        path,
        window_matches=12,
        as_of_date="2025-07-01",
        weighting_mode="exponential",
        form_half_life_days=30,
        form_max_age_days=730,
    )
    target = features[features["date"].eq("2025-07-01")].iloc[0]
    assert target["prior_matches"] == 2
    assert target["goals_for_per_match"] > 2.0
    assert target["goals_for_per_match"] < 4.0
    assert target["form_effective_matches"] < 2.0


def test_three_year_old_h2h_excluded_and_missing_neutral(tmp_path: Path) -> None:
    team_match = pd.DataFrame(
        [
            {"provider_fixture_id": "old", "date": "2022-06-01", "team_id": "1", "team_name": "A", "opponent_team_id": "2", "goals_for": 5, "goals_against": 0},
            {"provider_fixture_id": "old", "date": "2022-06-01", "team_id": "2", "team_name": "B", "opponent_team_id": "1", "goals_for": 0, "goals_against": 5},
        ]
    )
    fixtures = pd.DataFrame([{"fixture_id": "f1", "team_a": "A", "team_b": "B", "sportmonks_team_a_id": "1", "sportmonks_team_b_id": "2"}])
    team_match_path = tmp_path / "team_match.csv"
    fixture_path = tmp_path / "fixtures.csv"
    team_match.to_csv(team_match_path, index=False)
    fixtures.to_csv(fixture_path, index=False)
    h2h = build_head_to_head_features(team_match_path, fixture_path, config=HeadToHeadConfig(as_of_date="2026-06-10", max_age_days=1095))
    assert h2h["h2h_matches"].iloc[0] == 0
    assert bool(h2h["h2h_signal_used"].iloc[0]) is False
    assert h2h["h2h_log_adjustment_raw"].iloc[0] == 0.0


def test_h2h_adjustment_cap_and_model_missing_h2h_valid(tmp_path: Path) -> None:
    train = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 1},
            {"team_a": "B", "team_b": "A", "goals_a": 1, "goals_b": 1},
        ]
    )
    indexes = pd.DataFrame(
        [
            {"team_id": "1", "team_name": "A", "overall_attack_score": 1, "overall_defense_score": 1, "form_score": 0, "pressure_score": 0, "rating_prior_score": 0, "score_confidence": 1, "data_coverage_score": 1},
            {"team_id": "2", "team_name": "B", "overall_attack_score": 0, "overall_defense_score": 0, "form_score": 0, "pressure_score": 0, "rating_prior_score": 0, "score_confidence": 1, "data_coverage_score": 1},
        ]
    )
    index_path = tmp_path / "indexes.csv"
    indexes.to_csv(index_path, index=False)
    model = TeamStrengthModel(index_path=index_path).fit(train)
    no_h2h = model.predict_score_rates("A", "B", context=pd.Series({"sportmonks_team_a_id": "1", "sportmonks_team_b_id": "2"}))
    with_h2h = model.predict_score_rates(
        "A",
        "B",
        context=pd.Series({
            "sportmonks_team_a_id": "1",
            "sportmonks_team_b_id": "2",
            "h2h_signal_used": True,
            "h2h_effective_matches": 3,
            "h2h_recency_confidence": 1,
            "h2h_log_adjustment_raw": 9,
        }),
    )
    assert with_h2h[0] > no_h2h[0]
    assert abs(model.last_explanation_["h2h_adjustment"]) <= 0.035
    assert FeatureAwareBaselineModel().model_name == "feature_aware_baseline_v2"
    assert SportmonksEnrichedBaselineModel().model_name == "sportmonks_enriched_baseline"
