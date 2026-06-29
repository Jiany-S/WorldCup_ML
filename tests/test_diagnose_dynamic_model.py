from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import diagnose_dynamic_model


def _write_inputs(tmp_path: Path) -> Path:
    matches = tmp_path / "matches.csv"
    fixtures = tmp_path / "fixtures.csv"
    config = tmp_path / "config.yaml"
    pd.DataFrame(
        [
            {"date": "2025-01-01", "team_a": "A", "team_b": "B", "goals_a": 2, "goals_b": 0},
            {"date": "2025-02-01", "team_a": "B", "team_b": "A", "goals_a": 1, "goals_b": 1},
        ]
    ).to_csv(matches, index=False)
    pd.DataFrame([{"fixture_id": "f1", "team_a": "A", "team_b": "B", "stage": "group", "group": "A", "neutral_site": True}]).to_csv(
        fixtures, index=False
    )
    config.write_text(
        f"""
inputs:
  match_features: {matches.as_posix()}
  fixture_prediction_input: {fixtures.as_posix()}
models:
  dynamic_strength:
    enabled: true
    model_name: dynamic_strength_model
    model_variant: dynamic_v1
""".strip(),
        encoding="utf-8",
    )
    return config


def test_diagnose_dynamic_model_cli_writes_outputs(tmp_path: Path) -> None:
    config = _write_inputs(tmp_path)
    state = tmp_path / "state.csv"
    fixtures = tmp_path / "pred.csv"
    contrib = tmp_path / "contrib.csv"
    report = tmp_path / "report.md"

    diagnose_dynamic_model.main(
        [
            "--config",
            str(config),
            "--state-output",
            str(state),
            "--fixture-output",
            str(fixtures),
            "--contrib-output",
            str(contrib),
            "--report-output",
            str(report),
        ]
    )

    assert state.exists()
    assert fixtures.exists()
    assert contrib.exists()
    assert "# Dynamic Model Diagnostics" in report.read_text(encoding="utf-8")
