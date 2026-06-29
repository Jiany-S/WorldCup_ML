from __future__ import annotations

import pandas as pd

from wc26.features.dynamic_fixture_inputs import build_dynamic_fixture_input, hydrate_dynamic_context


def _state() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "team": "A",
                "attack_score": 0.8,
                "defense_score": 0.7,
                "chance_creation_score": 0.75,
                "chance_prevention_score": 0.65,
                "form_score": 0.7,
                "rating_score": 0.9,
                "overall_strength_score": 0.82,
                "uncertainty_score": 0.1,
                "event_source_coverage_score": 0.9,
            },
            {
                "team": "B",
                "attack_score": 0.4,
                "defense_score": 0.3,
                "chance_creation_score": 0.35,
                "chance_prevention_score": 0.25,
                "form_score": 0.3,
                "rating_score": 0.2,
                "overall_strength_score": 0.25,
                "uncertainty_score": 0.6,
                "event_source_coverage_score": 0.1,
            },
        ]
    )


def test_build_dynamic_fixture_input_edges() -> None:
    fixtures = pd.DataFrame([{"team_a": "A", "team_b": "B", "stage": "group", "group": "A", "neutral_site": True}])
    out = build_dynamic_fixture_input(fixtures, _state())

    assert out.loc[0, "team_a_attack_score"] == 0.8
    assert out.loc[0, "team_b_defense_score"] == 0.3
    assert out.loc[0, "dynamic_attack_edge"] > 0
    assert out.loc[0, "overall_strength_edge"] > 0


def test_hydrate_dynamic_context_for_generated_rows() -> None:
    lookup = _state().set_index("team").to_dict(orient="index")
    out = hydrate_dynamic_context("A", "B", lookup, {"stage": "final"})

    assert out["team_a_attack_score"] == 0.8
    assert out["team_b_attack_score"] == 0.4
    assert out["rating_edge"] > 0
