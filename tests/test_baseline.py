from __future__ import annotations

import pandas as pd

from wc26.models.baseline import BaselinePoissonModel


def test_baseline_probabilities_are_valid() -> None:
    matches = pd.DataFrame(
        [
            {"team_a": "United States", "team_b": "Mexico", "goals_a": 1, "goals_b": 1},
            {"team_a": "Canada", "team_b": "United States", "goals_a": 0, "goals_b": 2},
            {"team_a": "Mexico", "team_b": "Canada", "goals_a": 2, "goals_b": 0},
            {"team_a": "United States", "team_b": "Canada", "goals_a": 3, "goals_b": 1},
        ]
    )

    model = BaselinePoissonModel().fit(matches)
    lambda_a, lambda_b = model.predict_score_rates("United States", "Mexico")
    probs = model.predict_match_outcome_probs("United States", "Mexico")

    assert lambda_a > 0
    assert lambda_b > 0
    assert 0 <= probs["team_a_win"] <= 1
    assert 0 <= probs["draw"] <= 1
    assert 0 <= probs["team_b_win"] <= 1
    assert abs(sum(probs.values()) - 1.0) < 1e-6
