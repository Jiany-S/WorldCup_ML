from __future__ import annotations

import pandas as pd

from wc26.models.dynamic_strength import DynamicStrengthModel


def _matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "A", "team_b": "B", "goals_a": 3, "goals_b": 0, "rating_a": 2000, "rating_b": 1400, "rating_rank_a": 1, "rating_rank_b": 80},
            {"date": "2025-02-01", "team_a": "A", "team_b": "C", "goals_a": 2, "goals_b": 0, "rating_a": 2000, "rating_b": 1600, "rating_rank_a": 1, "rating_rank_b": 40},
            {"date": "2025-03-01", "team_a": "B", "team_b": "C", "goals_a": 0, "goals_b": 2, "rating_a": 1400, "rating_b": 1600, "rating_rank_a": 80, "rating_rank_b": 40},
        ]
    )


def test_dynamic_strength_interface_and_probability_validity() -> None:
    model = DynamicStrengthModel().fit(_matches())
    lam_a, lam_b = model.predict_score_rates("A", "B", neutral_site=True)
    probs = model.predict_match_outcome_probs("A", "B", neutral_site=True)

    assert lam_a > 0
    assert lam_b > 0
    assert abs(sum(probs.values()) - 1.0) < 1e-9


def test_dynamic_context_changes_rates_and_clips() -> None:
    model = DynamicStrengthModel(max_rate=5.0).fit(_matches())
    weak_context = {
        "team_a_attack_score": 0.2,
        "team_b_attack_score": 0.8,
        "team_a_defense_score": 0.2,
        "team_b_defense_score": 0.8,
        "dynamic_attack_edge": -0.6,
        "dynamic_defense_edge": -0.6,
    }
    strong_context = {
        "team_a_attack_score": 0.9,
        "team_b_attack_score": 0.2,
        "team_a_defense_score": 0.9,
        "team_b_defense_score": 0.2,
        "dynamic_attack_edge": 0.7,
        "dynamic_defense_edge": 0.7,
    }
    weak_a, _ = model.predict_score_rates("A", "B", neutral_site=True, context=weak_context)
    strong_a, _ = model.predict_score_rates("A", "B", neutral_site=True, context=strong_context)

    assert strong_a > weak_a
    assert strong_a <= 5.0


def test_dynamic_strength_fixture_rows_and_knockout_hydration() -> None:
    model = DynamicStrengthModel().fit(_matches())
    fixtures = pd.DataFrame([{"fixture_id": "f1", "team_a": "A", "team_b": "B", "stage": "group", "group": "A", "neutral_site": True}])
    out = model.predict_fixture_rows(fixtures)

    assert {"lambda_a", "lambda_b", "dynamic_log_adjustment_a", "xg_context_used"}.issubset(out.columns)
    model.predict_score_rates("A", "B", neutral_site=True, context={"stage": "round_of_32"})
    assert model.last_prediction_diagnostics_["dynamic_context_source"] == "hydrated"
