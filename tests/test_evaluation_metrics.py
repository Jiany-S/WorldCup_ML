from __future__ import annotations

import pandas as pd
import pytest

from wc26.evaluation.calibration import calibration_bins
from wc26.evaluation.metrics import brier_score, log_loss, validate_probability_columns


def test_perfect_prediction_scores_better_than_poor_prediction() -> None:
    perfect = pd.DataFrame(
        [{"actual_outcome": "team_a_win", "p_team_a_win": 0.98, "p_draw": 0.01, "p_team_b_win": 0.01}]
    )
    poor = pd.DataFrame(
        [{"actual_outcome": "team_a_win", "p_team_a_win": 0.01, "p_draw": 0.01, "p_team_b_win": 0.98}]
    )

    assert log_loss(perfect) < log_loss(poor)
    assert brier_score(perfect) < brier_score(poor)


def test_probability_validation_rejects_bad_sums() -> None:
    predictions = pd.DataFrame(
        [{"actual_outcome": "draw", "p_team_a_win": 0.5, "p_draw": 0.5, "p_team_b_win": 0.5}]
    )

    with pytest.raises(ValueError, match="sum to 1"):
        validate_probability_columns(predictions)


def test_calibration_bins_include_empty_bins() -> None:
    predictions = pd.DataFrame(
        [
            {"actual_outcome": "team_a_win", "p_team_a_win": 0.2, "p_draw": 0.3, "p_team_b_win": 0.5},
            {"actual_outcome": "draw", "p_team_a_win": 0.7, "p_draw": 0.2, "p_team_b_win": 0.1},
        ]
    )

    bins = calibration_bins(predictions, outcome="team_a_win", n_bins=5)

    assert len(bins) == 5
    assert set(bins["count"]) >= {0}
