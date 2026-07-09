from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts.run_final_pipeline import _write_training_universe_model_comparison
from wc26.reporting.model_card import write_model_card


def _config() -> dict[str, object]:
    return {
        "inputs": {"match_features": "matches.csv", "fixture_prediction_input": "fixtures.csv"},
        "evaluation": {"cutoff_dates": ["2025-01-01"]},
        "simulation": {"score_rate_temperature": 1.25},
    }


def test_model_card_discloses_score_rate_temperature(tmp_path: Path) -> None:
    path = tmp_path / "model_card.md"
    write_model_card(
        path,
        config=_config(),
        selected_variant="regularized_poisson_v1",
        metrics=pd.DataFrame([{"model_variant": "regularized_poisson_v1", "log_loss": 0.8}]),
        calibration_confidence=pd.DataFrame(),
        calibration_status=pd.DataFrame(),
        champion_rates=pd.DataFrame([{"team": "Spain", "champion_rate": 0.2}]),
        suspicion_flags=pd.DataFrame(),
        notes=[],
        training_universe_summary=pd.DataFrame(),
    )

    text = path.read_text(encoding="utf-8")
    assert "score-rate temperature: `1.25`" in text
    assert "validation metrics shown above are from the raw fitted model" in text
    assert "separate from 1X2 probability temperature calibration" in text


def test_training_universe_comparison_discloses_temperature_and_no_blank_broad_cells(tmp_path: Path) -> None:
    path = tmp_path / "comparison.md"
    _write_training_universe_model_comparison(
        path,
        config=_config(),
        metrics=pd.DataFrame([{"model_variant": "regularized_poisson_v1", "log_loss": 0.8, "brier_score": 0.4, "rps": 0.1}]),
        broad_metrics=pd.DataFrame([{"log_loss": 0.9, "brier_score": 0.5, "rps": 0.2}]),
        champion_by_model=pd.DataFrame(),
        decomposition=pd.DataFrame(),
        suspicion_flags=pd.DataFrame(),
        training_enabled=True,
    )

    text = path.read_text(encoding="utf-8")
    assert "regularized_poisson_v1_broad_opt_in" in text
    metrics_section = text.split("## Metrics", maxsplit=1)[1].split("## Champion", maxsplit=1)[0]
    assert "| broad historical model" in metrics_section
    assert "|        0.9 |     0.5 |   0.2 |" in metrics_section
    assert "Score-rate temperature for champion simulation: `1.25`" in text
