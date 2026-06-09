from __future__ import annotations

import pandas as pd

from wc26.models import BaselinePoissonModel, MatchPredictionModel


def test_baseline_works_with_model_protocol_context_argument() -> None:
    matches = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"team_a": "B", "team_b": "C", "goals_a": 0, "goals_b": 1},
        ]
    )
    model: MatchPredictionModel = BaselinePoissonModel().fit(matches)

    lambda_a, lambda_b = model.predict_score_rates("A", "C", neutral_site=True, context={"stage": "group"})
    probs = model.predict_match_outcome_probs("A", "C", neutral_site=True, context={"stage": "group"})

    assert lambda_a > 0
    assert lambda_b > 0
    assert abs(sum(probs.values()) - 1.0) < 1e-6
