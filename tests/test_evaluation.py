from __future__ import annotations

import pandas as pd

from wc26.models.baseline import BaselinePoissonModel
from wc26.models.evaluation import evaluate_outcome_probabilities


def test_evaluation_returns_sane_metrics() -> None:
    matches = pd.DataFrame(
        [
            {"team_a": "United States", "team_b": "Mexico", "goals_a": 1, "goals_b": 0, "neutral_site": True},
            {"team_a": "Canada", "team_b": "Costa Rica", "goals_a": 2, "goals_b": 0, "neutral_site": True},
            {"team_a": "Mexico", "team_b": "Canada", "goals_a": 1, "goals_b": 1, "neutral_site": True},
            {"team_a": "Costa Rica", "team_b": "United States", "goals_a": 0, "goals_b": 1, "neutral_site": True},
            {"team_a": "Canada", "team_b": "United States", "goals_a": 0, "goals_b": 2, "neutral_site": True},
            {"team_a": "Mexico", "team_b": "Costa Rica", "goals_a": 3, "goals_b": 1, "neutral_site": True},
        ]
    )

    result = evaluate_outcome_probabilities(matches, holdout_rows=2)

    assert result["train_rows"] == 4
    assert result["holdout_rows"] == 2
    assert result["log_loss"] >= 0
    assert result["brier_score"] >= 0
    assert len(result["predictions"]) == 2


def test_evaluation_parses_string_neutral_site_values() -> None:
    matches = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 3, "goals_b": 0, "neutral_site": "False"},
            {"team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 0, "neutral_site": "False"},
            {"team_a": "A", "team_b": "C", "goals_a": 2, "goals_b": 0, "neutral_site": "False"},
            {"team_a": "C", "team_b": "A", "goals_a": 0, "goals_b": 1, "neutral_site": "False"},
        ]
    )

    result = evaluate_outcome_probabilities(matches, holdout_rows=1)
    train = matches.iloc[:3]
    expected = BaselinePoissonModel().fit(train).predict_match_outcome_probs("C", "A", neutral_site=False)

    prediction = result["predictions"].iloc[0]
    assert prediction["p_team_a_win"] == expected["team_a_win"]
    assert prediction["p_draw"] == expected["draw"]
    assert prediction["p_team_b_win"] == expected["team_b_win"]
