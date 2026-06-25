from __future__ import annotations

import pandas as pd

from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel


def test_dynamic_bayesian_covariates_still_work_when_event_columns_missing() -> None:
    frame = pd.DataFrame([{"rating_diff": 100}])
    model = DynamicBayesianTeamModel()

    covariates = model._raw_covariates(frame)

    assert list(covariates.columns) == ["rating_diff"]


def test_dynamic_bayesian_accepts_optional_event_covariates_when_present() -> None:
    frame = pd.DataFrame(
        [
            {
                "rating_diff": 100,
                "xg_diff_a_minus_b": 0.4,
                "shot_volume_diff_a_minus_b": 2.0,
                "tempo_diff_a_minus_b": 30.0,
                "event_coverage_diff_a_minus_b": 0.2,
            }
        ]
    )
    model = DynamicBayesianTeamModel()

    covariates = model._raw_covariates(frame)

    assert {
        "rating_diff",
        "xg_diff_a_minus_b",
        "shot_volume_diff_a_minus_b",
        "tempo_diff_a_minus_b",
        "event_coverage_diff_a_minus_b",
    }.issubset(covariates.columns)


def test_dynamic_bayesian_event_covariates_can_be_disabled() -> None:
    frame = pd.DataFrame([{"rating_diff": 100, "xg_diff_a_minus_b": 0.4}])
    model = DynamicBayesianTeamModel(event_covariates_enabled=False)

    covariates = model._raw_covariates(frame)

    assert list(covariates.columns) == ["rating_diff"]
