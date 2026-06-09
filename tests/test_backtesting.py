from __future__ import annotations

import pandas as pd
import pytest

from wc26.evaluation.backtesting import (
    chronological_split,
    leave_one_tournament_out_backtest,
    run_chronological_backtest,
)
from wc26.models.baseline_v2 import FeatureAwareBaselineModel


def _matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"date": "2025-01-01", "competition": "Cup A", "team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"date": "2025-02-01", "competition": "Cup A", "team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 1},
            {"date": "2025-03-01", "competition": "Cup B", "team_a": "C", "team_b": "A", "goals_a": 0, "goals_b": 2},
            {"date": "2025-04-01", "competition": "Cup B", "team_a": "A", "team_b": "C", "goals_a": 2, "goals_b": 1},
        ]
    )


def test_chronological_split_excludes_future_rows_from_training() -> None:
    train, test = chronological_split(_matches(), "2025-03-01")

    assert train["date"].max() < pd.Timestamp("2025-03-01")
    assert test["date"].min() >= pd.Timestamp("2025-03-01")


def test_chronological_backtest_returns_prediction_and_metric_rows() -> None:
    result = run_chronological_backtest(_matches(), FeatureAwareBaselineModel, ["2025-03-01"])

    assert len(result["predictions"]) == 2
    assert result["metrics"].loc[0, "n_predictions"] == 2


def test_leave_one_tournament_out_backtest_does_not_train_on_target() -> None:
    result = leave_one_tournament_out_backtest(_matches(), FeatureAwareBaselineModel, "Cup B")

    assert set(result["predictions"]["competition"]) == {"Cup B"}
    assert result["metrics"].loc[0, "train_rows"] == 2


def test_leave_one_tournament_out_requires_label() -> None:
    with pytest.raises(ValueError, match="no test rows"):
        leave_one_tournament_out_backtest(_matches(), FeatureAwareBaselineModel, "Missing Cup")
