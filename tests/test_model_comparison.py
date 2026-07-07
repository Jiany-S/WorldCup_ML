from __future__ import annotations

import pandas as pd
import pytest

from wc26.evaluation.model_comparison import (
    build_model_comparison_table,
    compare_prediction_metric_tables,
    summarize_model_metrics,
)


def test_compare_prediction_metric_tables_adds_model_columns_and_sorts() -> None:
    metrics = {
        "slow": pd.DataFrame([{"n_predictions": 2, "log_loss": 1.2, "brier_score": 0.7}]),
        "fast": pd.DataFrame([{"n_predictions": 2, "log_loss": 0.8, "brier_score": 0.5}]),
    }

    out = compare_prediction_metric_tables(metrics)

    assert list(out["model_name"]) == ["fast", "slow"]
    assert list(out["model_variant"]) == ["fast", "slow"]


def test_summarize_model_metrics_averages_splits() -> None:
    frame = pd.DataFrame(
        [
            {"model_name": "m", "model_variant": "v", "n_predictions": 2, "log_loss": 1.0, "brier_score": 0.5, "rps": 0.2},
            {"model_name": "m", "model_variant": "v", "n_predictions": 3, "log_loss": 0.8, "brier_score": 0.3, "rps": 0.1},
        ]
    )

    out = summarize_model_metrics(frame)

    assert out.loc[0, "n_splits"] == 2
    assert out.loc[0, "n_predictions"] == 5
    assert out.loc[0, "log_loss"] == pytest.approx(0.9)
    assert out.loc[0, "rps"] == pytest.approx(0.15)


def test_summarize_model_metrics_ignores_combined_detail_row() -> None:
    frame = pd.DataFrame(
        [
            {"model_name": "m", "model_variant": "v", "split": "2024", "n_predictions": 2, "log_loss": 1.0, "brier_score": 0.5},
            {"model_name": "m", "model_variant": "v", "split": "combined", "n_predictions": 2, "log_loss": 0.2, "brier_score": 0.1},
        ]
    )

    out = summarize_model_metrics(frame)

    assert out.loc[0, "log_loss"] == pytest.approx(1.0)


def test_build_model_comparison_table_combines_predictions() -> None:
    metrics = {"m": pd.DataFrame([{"log_loss": 0.9, "brier_score": 0.4}])}
    predictions = {"m": pd.DataFrame([{"fixture_id": "f1", "p_team_a_win": 0.4, "p_draw": 0.3, "p_team_b_win": 0.3}])}

    out = build_model_comparison_table(metrics, predictions)

    assert set(out) == {"metrics", "summary", "predictions"}
    assert out["predictions"].loc[0, "model_variant"] == "m"


def test_compare_prediction_metric_tables_rejects_missing_metric_columns() -> None:
    with pytest.raises(ValueError, match="Missing metric columns"):
        compare_prediction_metric_tables({"bad": pd.DataFrame([{"log_loss": 1.0}])})
