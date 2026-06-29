from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import evaluate_dynamic_v1


def _write_inputs(tmp_path: Path) -> Path:
    matches = tmp_path / "matches.csv"
    config = tmp_path / "config.yaml"
    pd.DataFrame(
        [
            {"date": "2024-01-01", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0},
            {"date": "2024-02-01", "team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 1},
            {"date": "2025-07-01", "team_a": "A", "team_b": "C", "goals_a": 1, "goals_b": 0},
            {"date": "2025-08-01", "team_a": "B", "team_b": "A", "goals_a": 0, "goals_b": 2},
        ]
    ).to_csv(matches, index=False)
    config.write_text(
        f"""
inputs:
  match_features: {matches.as_posix()}
models:
  baseline_poisson:
    enabled: true
    model_name: baseline_poisson
    model_variant: baseline_v1
  feature_baseline:
    enabled: true
    model_name: feature_aware_baseline_v2
    model_variant: baseline_v2
  dynamic_strength:
    enabled: true
    model_name: dynamic_strength_model
    model_variant: dynamic_v1
evaluation:
  cutoff_dates:
    - '2025-01-01'
""".strip(),
        encoding="utf-8",
    )
    return config


def test_evaluate_dynamic_v1_cli_writes_outputs(tmp_path: Path) -> None:
    config = _write_inputs(tmp_path)
    metrics = tmp_path / "metrics.csv"
    calibration = tmp_path / "calibration.csv"
    report = tmp_path / "report.md"

    evaluate_dynamic_v1.main(
        [
            "--config",
            str(config),
            "--metrics-output",
            str(metrics),
            "--calibration-output",
            str(calibration),
            "--report-output",
            str(report),
        ]
    )

    out = pd.read_csv(metrics)
    assert {"baseline_v1", "baseline_v2", "dynamic_v1"} == set(out["model_variant"])
    assert calibration.exists()
    assert "# Dynamic V1 Evaluation" in report.read_text(encoding="utf-8")
