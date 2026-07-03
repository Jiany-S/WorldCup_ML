from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts.analyze_tournament_path_effects import analyze_path_effects, build_report as path_report
from scripts.audit_model_realism import build_realism_audit, build_report as realism_report


def test_realism_audit_creates_rows_and_report(tmp_path: Path) -> None:
    baseline = tmp_path / "baseline.csv"
    strength = tmp_path / "strength.csv"
    stage = tmp_path / "stage.csv"
    indexes = tmp_path / "indexes.csv"
    fixture = tmp_path / "fixtures.csv"
    pd.DataFrame({"team": ["A", "B"], "champion_rate": [0.2, 0.1]}).to_csv(baseline, index=False)
    pd.DataFrame({"team": ["A", "B"], "champion_rate": [0.3, 0.05]}).to_csv(strength, index=False)
    pd.DataFrame({"team": ["A", "B"], "reach_final_rate": [0.6, 0.2]}).to_csv(stage, index=False)
    pd.DataFrame(
        {
            "team_name": ["A", "B"],
            "overall_team_strength_score": [1.0, 0.2],
            "rating_prior_score": [-0.5, 0.5],
            "overall_defense_score": [-0.2, 0.3],
            "xg_coverage_rate": [0.0, 1.0],
        }
    ).to_csv(indexes, index=False)
    pd.DataFrame({"fixture_id": ["f1"], "team_a": ["A"], "team_b": ["B"]}).to_csv(fixture, index=False)

    audit = build_realism_audit(baseline, strength, stage, indexes, fixture)
    report = realism_report(audit)

    assert len(audit) == 2
    assert "Model Realism Audit" in report
    assert "flag_high_champion_low_xg_coverage" in audit.columns


def test_path_effects_creates_rows_and_report(tmp_path: Path) -> None:
    stage = tmp_path / "stage.csv"
    fixtures = tmp_path / "fixtures.csv"
    preds = tmp_path / "final_fixture_predictions.csv"
    pd.DataFrame(
        {
            "team": ["A", "B", "C", "D"],
            "qualify_rate": [0.9, 0.8, 0.4, 0.3],
            "reach_round_of_16_rate": [0.7, 0.5, 0.2, 0.1],
            "reach_quarter_final_rate": [0.4, 0.3, 0.1, 0.05],
            "reach_final_rate": [0.2, 0.1, 0.02, 0.01],
            "champion_rate": [0.1, 0.04, 0.005, 0.001],
        }
    ).to_csv(stage, index=False)
    pd.DataFrame(
        {
            "fixture_id": ["f1", "f2"],
            "group": ["A", "A"],
            "team_a": ["A", "C"],
            "team_b": ["B", "D"],
        }
    ).to_csv(fixtures, index=False)
    pd.DataFrame(
        {
            "fixture_id": ["f1", "f2"],
            "team_a": ["A", "C"],
            "team_b": ["B", "D"],
            "lambda_a": [2.0, 1.0],
            "lambda_b": [1.0, 1.5],
        }
    ).to_csv(preds, index=False)

    effects = analyze_path_effects(stage, fixtures, preds)
    report = path_report(effects)

    assert len(effects) == 4
    assert "Path Effects Analysis" in report
    assert "path_advantage_score" in effects.columns

