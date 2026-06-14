from __future__ import annotations

import pandas as pd
import pytest

from wc26.evaluation.diagnostics import (
    champion_rate_sum_summary,
    final_pipeline_diagnostic_summary,
    posterior_summary_checks,
    stage_rate_monotonicity_summary,
    validate_prediction_probability_sums,
)


def test_validate_prediction_probability_sums_returns_summary() -> None:
    predictions = pd.DataFrame([{"p_team_a_win": 0.4, "p_draw": 0.3, "p_team_b_win": 0.3}])

    out = validate_prediction_probability_sums(predictions)

    assert out["prediction_rows"] == 1
    assert out["probability_sums_valid"] is True


def test_validate_prediction_probability_sums_rejects_bad_rows() -> None:
    predictions = pd.DataFrame([{"p_team_a_win": 0.4, "p_draw": 0.4, "p_team_b_win": 0.4}])

    with pytest.raises(ValueError, match="sum to 1"):
        validate_prediction_probability_sums(predictions)


def test_stage_and_champion_diagnostic_wrappers() -> None:
    stage = pd.DataFrame(
        [
            {
                "team": "A",
                "qualify_rate": 1.0,
                "reach_round_of_16_rate": 1.0,
                "reach_quarter_final_rate": 0.8,
                "reach_semi_final_rate": 0.6,
                "reach_final_rate": 0.4,
                "champion_rate": 0.25,
            },
            {
                "team": "B",
                "qualify_rate": 1.0,
                "reach_round_of_16_rate": 1.0,
                "reach_quarter_final_rate": 0.9,
                "reach_semi_final_rate": 0.8,
                "reach_final_rate": 0.75,
                "champion_rate": 0.75,
            },
        ]
    )
    champion = stage[["team", "champion_rate"]]

    assert stage_rate_monotonicity_summary(stage)["monotonic_stage_rates"] is True
    assert champion_rate_sum_summary(champion)["champion_rate_sum"] == pytest.approx(1.0)


def test_posterior_summary_checks_handles_missing_summary() -> None:
    assert posterior_summary_checks(None)["posterior_summary_available"] is False


def test_final_pipeline_diagnostic_summary_builds_one_row() -> None:
    predictions = pd.DataFrame([{"p_team_a_win": 0.4, "p_draw": 0.3, "p_team_b_win": 0.3}])
    out = final_pipeline_diagnostic_summary(predictions=predictions, notes=["note"])

    assert len(out) == 1
    assert out.loc[0, "prediction_rows"] == 1
    assert out.loc[0, "notes"] == "note"
