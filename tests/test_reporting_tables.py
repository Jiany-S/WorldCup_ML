from __future__ import annotations

import pandas as pd
import pytest

from wc26.reporting.tables import champion_probability_table, metric_comparison_table, top_stage_probability_table


def test_champion_probability_table_sorts_and_adds_percent() -> None:
    frame = pd.DataFrame([{"team": "B", "champion_rate": 0.2}, {"team": "A", "champion_rate": 0.5}])

    out = champion_probability_table(frame, top_n=1)

    assert out.loc[0, "team"] == "A"
    assert out.loc[0, "champion_pct"] == pytest.approx(50.0)


def test_top_stage_probability_table_supports_stage_column() -> None:
    frame = pd.DataFrame([{"team": "B", "reach_final_rate": 0.2}, {"team": "A", "reach_final_rate": 0.5}])

    out = top_stage_probability_table(frame, stage_col="reach_final_rate", top_n=2)

    assert list(out["team"]) == ["A", "B"]
    assert "reach_final_rate_pct" in out.columns


def test_metric_comparison_table_sorts() -> None:
    frame = pd.DataFrame(
        [
            {"model_name": "b", "model_variant": "b", "log_loss": 1.0, "brier_score": 0.5},
            {"model_name": "a", "model_variant": "a", "log_loss": 0.8, "brier_score": 0.4},
        ]
    )

    out = metric_comparison_table(frame)

    assert list(out["model_name"]) == ["a", "b"]
