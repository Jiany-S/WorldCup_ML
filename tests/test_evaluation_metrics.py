from __future__ import annotations

import pandas as pd
import pytest

from wc26.evaluation.calibration import (
    TemperatureCalibrator,
    all_outcome_calibration_bins,
    calibration_bins,
    confidence_calibration_bins,
)
from wc26.evaluation.metrics import brier_score, log_loss, ranked_probability_score, validate_probability_columns


def test_perfect_prediction_scores_better_than_poor_prediction() -> None:
    perfect = pd.DataFrame(
        [{"actual_outcome": "team_a_win", "p_team_a_win": 0.98, "p_draw": 0.01, "p_team_b_win": 0.01}]
    )
    poor = pd.DataFrame(
        [{"actual_outcome": "team_a_win", "p_team_a_win": 0.01, "p_draw": 0.01, "p_team_b_win": 0.98}]
    )

    assert log_loss(perfect) < log_loss(poor)
    assert brier_score(perfect) < brier_score(poor)
    assert ranked_probability_score(perfect) < ranked_probability_score(poor)


def test_ranked_probability_score_matches_manual_ordered_score() -> None:
    predictions = pd.DataFrame(
        [{"actual_outcome": "draw", "p_team_a_win": 0.2, "p_draw": 0.5, "p_team_b_win": 0.3}]
    )

    score = ranked_probability_score(predictions)

    assert score == pytest.approx(((0.2 - 0.0) ** 2 + (0.7 - 1.0) ** 2) / 2)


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


def test_all_outcome_and_confidence_calibration_bins() -> None:
    predictions = pd.DataFrame(
        [
            {"actual_outcome": "team_a_win", "p_team_a_win": 0.8, "p_draw": 0.1, "p_team_b_win": 0.1},
            {"actual_outcome": "team_b_win", "p_team_a_win": 0.2, "p_draw": 0.2, "p_team_b_win": 0.6},
        ]
    )

    by_outcome = all_outcome_calibration_bins(predictions, n_bins=4)
    confidence = confidence_calibration_bins(predictions, n_bins=4)

    assert set(by_outcome["outcome"]) == {"team_a_win", "draw", "team_b_win"}
    assert len(confidence) == 4
    assert confidence["count"].sum() == 2


def test_temperature_calibrator_preserves_probability_sums() -> None:
    predictions = pd.DataFrame(
        [
            {"actual_outcome": "team_a_win", "p_team_a_win": 0.5, "p_draw": 0.3, "p_team_b_win": 0.2},
            {"actual_outcome": "draw", "p_team_a_win": 0.4, "p_draw": 0.4, "p_team_b_win": 0.2},
            {"actual_outcome": "team_b_win", "p_team_a_win": 0.2, "p_draw": 0.2, "p_team_b_win": 0.6},
        ]
    )

    calibrated = TemperatureCalibrator().fit(predictions).transform(predictions)

    validate_probability_columns(calibrated)
    assert (calibrated[["p_team_a_win", "p_draw", "p_team_b_win"]].sum(axis=1) - 1.0).abs().max() < 1e-9
