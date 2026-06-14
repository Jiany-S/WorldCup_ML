from __future__ import annotations

import pandas as pd
import pytest

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")

from wc26.reporting.plots import calibration_plot, champion_probability_bar_plot, stage_probability_plot


def test_reporting_plots_write_files(tmp_path) -> None:
    champion = pd.DataFrame([{"team": "A", "champion_rate": 0.6}, {"team": "B", "champion_rate": 0.4}])
    stage = pd.DataFrame([{"team": "A", "reach_final_rate": 0.7}, {"team": "B", "reach_final_rate": 0.3}])
    calibration = pd.DataFrame(
        [
            {"predicted_mean": 0.2, "observed_frequency": 0.1},
            {"predicted_mean": 0.8, "observed_frequency": 0.9},
        ]
    )

    champion_path = champion_probability_bar_plot(champion, tmp_path / "champion.png")
    stage_path = stage_probability_plot(stage, tmp_path / "stage.png")
    calibration_path = calibration_plot(calibration, tmp_path / "calibration.png")

    assert champion_path.exists()
    assert stage_path.exists()
    assert calibration_path.exists()
