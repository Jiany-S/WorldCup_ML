from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import analyze_current_results


def test_conditional_stage_rates_compute_final_conditionals() -> None:
    stage_rates = pd.DataFrame(
        [
            {
                "team": "A",
                "qualify_rate": 0.8,
                "reach_round_of_16_rate": 0.7,
                "reach_quarter_final_rate": 0.5,
                "reach_semi_final_rate": 0.3,
                "reach_final_rate": 0.2,
                "champion_rate": 0.1,
            }
        ]
    )
    ratings = pd.DataFrame([{"date": "2026-06-01", "team": "A", "rating": 1800, "rating_rank": 2}])

    out = analyze_current_results.conditional_stage_rates(stage_rates, ratings, "2026-06-10")

    assert out.loc[0, "champion_given_final"] == 0.5
    assert out.loc[0, "final_given_qf"] == 0.4
    assert out.loc[0, "champion_rank_minus_elo_rank"] == -1


def test_analyze_current_results_writes_report_without_controls(tmp_path: Path) -> None:
    config = tmp_path / "config.yaml"
    matches = tmp_path / "match_features_rated.csv"
    fixtures = tmp_path / "fixture_prediction_input_rated.csv"
    predictions = tmp_path / "final_fixture_predictions.csv"
    stage_rates = tmp_path / "final_stage_rates.csv"
    champions = tmp_path / "final_champion_rates.csv"
    stage_by_model = tmp_path / "final_stage_rates_by_model.csv"
    champions_by_model = tmp_path / "final_champion_rates_by_model.csv"
    ratings = tmp_path / "team_ratings_canonical.csv"
    output = tmp_path / "current_results_forensic_analysis.md"
    tables_output = tmp_path / "current_results_forensic_tables.csv"

    config.write_text(
        """
models:
  baseline_poisson:
    enabled: true
  feature_baseline:
    enabled: true
    form_weight: 0.10
    defense_weight: 0.06
    rating_weight: 0.08
    rank_weight: 0.0
    max_log_adjustment: 0.35
simulation:
  n_sims: 5
  random_seed: 42
  model_variant: baseline_v2
""".strip(),
        encoding="utf-8",
    )
    pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "team_a": "A",
                "team_b": "B",
                "goals_a": 1,
                "goals_b": 0,
                "team_a_rating": 1800,
                "team_b_rating": 1700,
            }
        ]
    ).to_csv(matches, index=False)
    pd.DataFrame(
        [
            {
                "fixture_id": "f1",
                "group": "A",
                "team_a": "A",
                "team_b": "B",
                "team_a_rating": 1800,
                "team_b_rating": 1700,
                "rating_diff": 100,
            }
        ]
    ).to_csv(fixtures, index=False)
    pd.DataFrame(
        [
            {
                "fixture_id": "f1",
                "model_variant": "baseline_v1",
                "team_a": "A",
                "team_b": "B",
                "lambda_a": 1.2,
                "lambda_b": 1.0,
            },
            {
                "fixture_id": "f1",
                "model_variant": "baseline_v2",
                "team_a": "A",
                "team_b": "B",
                "lambda_a": 1.3,
                "lambda_b": 0.9,
            },
        ]
    ).to_csv(predictions, index=False)
    pd.DataFrame(
        [
            {
                "team": "A",
                "qualify_rate": 0.8,
                "reach_round_of_16_rate": 0.6,
                "reach_quarter_final_rate": 0.4,
                "reach_semi_final_rate": 0.3,
                "reach_final_rate": 0.2,
                "champion_rate": 0.1,
            },
            {
                "team": "B",
                "qualify_rate": 0.7,
                "reach_round_of_16_rate": 0.5,
                "reach_quarter_final_rate": 0.3,
                "reach_semi_final_rate": 0.2,
                "reach_final_rate": 0.1,
                "champion_rate": 0.05,
            },
        ]
    ).to_csv(stage_rates, index=False)
    pd.DataFrame([{"team": "A", "champion_rate": 0.1}, {"team": "B", "champion_rate": 0.05}]).to_csv(
        champions, index=False
    )
    pd.DataFrame(
        [
            {"model_name": "baseline_poisson", "model_variant": "baseline_v1", "team": "A", "champion_rate": 0.08},
            {"model_name": "baseline_poisson", "model_variant": "baseline_v1", "team": "B", "champion_rate": 0.04},
            {
                "model_name": "feature_aware_baseline_v2",
                "model_variant": "baseline_v2",
                "team": "A",
                "champion_rate": 0.1,
            },
            {
                "model_name": "feature_aware_baseline_v2",
                "model_variant": "baseline_v2",
                "team": "B",
                "champion_rate": 0.05,
            },
        ]
    ).to_csv(champions_by_model, index=False)
    pd.DataFrame(
        [
            {
                "model_name": "feature_aware_baseline_v2",
                "model_variant": "baseline_v2",
                "team": "A",
                "qualify_rate": 0.8,
                "champion_rate": 0.1,
            }
        ]
    ).to_csv(stage_by_model, index=False)
    pd.DataFrame(
        [
            {"date": "2026-06-01", "team": "A", "rating": 1800, "rating_rank": 1},
            {"date": "2026-06-01", "team": "B", "rating": 1700, "rating_rank": 2},
        ]
    ).to_csv(ratings, index=False)

    analyze_current_results.main(
        [
            "--config",
            str(config),
            "--matches",
            str(matches),
            "--fixtures",
            str(fixtures),
            "--fixture-predictions",
            str(predictions),
            "--stage-rates",
            str(stage_rates),
            "--champion-rates",
            str(champions),
            "--stage-rates-by-model",
            str(stage_by_model),
            "--champion-rates-by-model",
            str(champions_by_model),
            "--ratings",
            str(ratings),
            "--output",
            str(output),
            "--tables-output",
            str(tables_output),
        ]
    )

    text = output.read_text(encoding="utf-8")
    assert "# Current Results Forensic Analysis" in text
    assert "Model Routing" in text
    assert "baseline_v2" in text
    assert "Per-Model Champion Top 10" in text
    assert "Proposed Next Fixes" in text
    tables = pd.read_csv(tables_output)
    assert "stage_conditionals" in set(tables["table"])
