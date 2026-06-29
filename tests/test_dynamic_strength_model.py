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

    assert {
        "lambda_a",
        "lambda_b",
        "dynamic_log_adjustment_a",
        "xg_context_used",
        "real_xg_context_used",
        "pseudo_xg_fallback_used",
    }.issubset(out.columns)
    model.predict_score_rates("A", "B", neutral_site=True, context={"stage": "round_of_32"})
    assert model.last_prediction_diagnostics_["dynamic_context_source"] == "hydrated"


def test_dynamic_strength_xg_diagnostics_distinguish_real_and_fallback() -> None:
    no_event_model = DynamicStrengthModel().fit(_matches())
    no_event_out = no_event_model.predict_fixture_rows(
        pd.DataFrame([{"fixture_id": "f1", "team_a": "A", "team_b": "B", "stage": "group", "group": "A"}])
    )
    assert bool(no_event_out.loc[0, "real_xg_context_used"]) is False
    assert bool(no_event_out.loc[0, "xg_context_used"]) is False
    assert bool(no_event_out.loc[0, "pseudo_xg_fallback_used"]) is True

    zero_coverage = {
        "chance_creation_edge": 0.4,
        "chance_prevention_edge": 0.4,
        "team_a_event_source_coverage_score": 0.0,
        "team_b_event_source_coverage_score": 0.0,
    }
    no_event_model.predict_score_rates("A", "B", neutral_site=True, context=zero_coverage)
    assert no_event_model.last_prediction_diagnostics_["real_xg_context_used"] is False

    event_matches = _matches().assign(
        team_a_xg_for_per90=[2.0, 1.8, 0.7],
        team_b_xg_for_per90=[0.5, 0.8, 1.4],
        team_a_xg_against_per90=[0.5, 0.7, 1.2],
        team_b_xg_against_per90=[2.0, 1.8, 0.8],
        team_a_event_source_coverage_score=1.0,
        team_b_event_source_coverage_score=1.0,
    )
    event_model = DynamicStrengthModel().fit(event_matches)
    event_out = event_model.predict_fixture_rows(
        pd.DataFrame([{"fixture_id": "f1", "team_a": "A", "team_b": "B", "stage": "group", "group": "A"}])
    )
    assert bool(event_out.loc[0, "real_xg_context_used"]) is True
    assert bool(event_out.loc[0, "xg_context_used"]) is True
    assert bool(event_out.loc[0, "pseudo_xg_fallback_used"]) is False
