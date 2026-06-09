from __future__ import annotations

import pandas as pd
import pytest

pytest.importorskip("pymc")
pytest.importorskip("arviz")

from wc26.models.bayesian_static import BayesianStaticPoissonModel


def test_bayesian_static_smoke_fit_predict_and_draws() -> None:
    matches = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0, "neutral_site": True},
            {"team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 1, "neutral_site": True},
            {"team_a": "C", "team_b": "A", "goals_a": 0, "goals_b": 1, "neutral_site": True},
            {"team_a": "A", "team_b": "C", "goals_a": 3, "goals_b": 1, "neutral_site": True},
        ]
    )
    model = BayesianStaticPoissonModel(draws=5, tune=5, chains=1, random_seed=7).fit(matches)

    lambda_a, lambda_b = model.predict_score_rates("A", "B", neutral_site=True)
    probs = model.predict_match_outcome_probs("A", "B", neutral_site=True)
    draws = model.sample_score_rates(
        pd.DataFrame([{"fixture_id": "fixture_1", "team_a": "A", "team_b": "B", "neutral_site": True}]),
        n_draws=3,
        random_seed=9,
    )

    assert lambda_a > 0
    assert lambda_b > 0
    assert abs(sum(probs.values()) - 1.0) < 1e-6
    assert {"fixture_id", "draw_id", "lambda_a", "lambda_b"}.issubset(draws.columns)
    assert len(draws) == 3
