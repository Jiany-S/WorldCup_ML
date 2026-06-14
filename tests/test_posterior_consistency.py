from __future__ import annotations

import pandas as pd

from wc26.simulation.posterior import build_posterior_knockout_rate_model, posterior_simulation_consistency_note


def test_posterior_knockout_rate_helper_returns_pair_and_team_fallbacks() -> None:
    fixtures = pd.DataFrame([{"fixture_id": "f1", "team_a": "A", "team_b": "B"}])
    draws = pd.DataFrame(
        [
            {"fixture_id": "f1", "draw_id": 0, "lambda_a": 1.0, "lambda_b": 2.0},
            {"fixture_id": "f1", "draw_id": 1, "lambda_a": 1.5, "lambda_b": 2.5},
        ]
    )

    model = build_posterior_knockout_rate_model(fixtures, draws)

    assert model.predict_score_rates("A", "B") == (1.25, 2.25)
    assert model.predict_score_rates("A", "Unknown")[0] == 1.25
    assert "knockout" in posterior_simulation_consistency_note()
