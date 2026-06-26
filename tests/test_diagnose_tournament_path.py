from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import diagnose_tournament_path


def test_diagnose_tournament_path_writes_hydration_report(tmp_path: Path) -> None:
    matches = tmp_path / "match_features_rated.csv"
    fixtures = tmp_path / "fixture_prediction_input_rated.csv"
    predictions = tmp_path / "final_fixture_predictions.csv"
    stage_rates = tmp_path / "final_stage_rates.csv"
    champions = tmp_path / "final_champion_rates.csv"
    champions_by_model = tmp_path / "final_champion_rates_by_model.csv"
    config = tmp_path / "config.yaml"
    ratings = tmp_path / "team_ratings_canonical.csv"
    output = tmp_path / "tournament_path_diagnostics.md"

    pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "team_a": "A",
                "team_b": "B",
                "goals_a": 2,
                "goals_b": 0,
                "team_a_rating": 1800,
                "team_b_rating": 1200,
                "team_a_rating_rank": 1,
                "team_b_rating_rank": 30,
                "rolling_goals_for_a": 2.0,
                "rolling_goals_for_b": 0.7,
                "rolling_goals_against_a": 0.5,
                "rolling_goals_against_b": 2.0,
            },
            {
                "date": "2025-02-01",
                "team_a": "B",
                "team_b": "A",
                "goals_a": 0,
                "goals_b": 1,
                "team_a_rating": 1200,
                "team_b_rating": 1800,
                "team_a_rating_rank": 30,
                "team_b_rating_rank": 1,
                "rolling_goals_for_a": 0.7,
                "rolling_goals_for_b": 2.0,
                "rolling_goals_against_a": 2.0,
                "rolling_goals_against_b": 0.5,
            },
        ]
    ).to_csv(matches, index=False)
    pd.DataFrame(
        [
            {
                "fixture_id": "f1",
                "team_a": "A",
                "team_b": "B",
                "rating_diff": 600,
                "team_a_rating": 1800,
                "team_b_rating": 1200,
            }
        ]
    ).to_csv(fixtures, index=False)
    pd.DataFrame(
        [
            {
                "fixture_id": "f1",
                "model_variant": "baseline_v2",
                "team_a": "A",
                "team_b": "B",
                "lambda_a": 1.6,
                "lambda_b": 0.9,
            }
        ]
    ).to_csv(predictions, index=False)
    pd.DataFrame(
        [
            {"team": "A", "qualify_rate": 1.0, "reach_round_of_16_rate": 0.8, "champion_rate": 0.6},
            {"team": "B", "qualify_rate": 0.7, "reach_round_of_16_rate": 0.2, "champion_rate": 0.4},
        ]
    ).to_csv(stage_rates, index=False)
    pd.DataFrame([{"team": "A", "champion_rate": 0.6}, {"team": "B", "champion_rate": 0.4}]).to_csv(
        champions, index=False
    )
    pd.DataFrame(
        [
            {"model_name": "baseline_poisson", "model_variant": "baseline_v1", "team": "A", "champion_rate": 0.5},
            {"model_name": "baseline_poisson", "model_variant": "baseline_v1", "team": "B", "champion_rate": 0.5},
            {
                "model_name": "feature_aware_baseline_v2",
                "model_variant": "baseline_v2",
                "team": "A",
                "champion_rate": 0.6,
            },
            {
                "model_name": "feature_aware_baseline_v2",
                "model_variant": "baseline_v2",
                "team": "B",
                "champion_rate": 0.4,
            },
        ]
    ).to_csv(champions_by_model, index=False)
    config.write_text("simulation:\n  model_variant: baseline_v2\n", encoding="utf-8")
    pd.DataFrame(
        [
            {"date": "2026-06-01", "team": "A", "rating": 1800, "rating_rank": 1, "source": "elo"},
            {"date": "2026-06-01", "team": "B", "rating": 1200, "rating_rank": 30, "source": "elo"},
        ]
    ).to_csv(ratings, index=False)

    diagnose_tournament_path.main(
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
            "--champion-rates-by-model",
            str(champions_by_model),
            "--ratings",
            str(ratings),
            "--output",
            str(output),
        ]
    )

    text = output.read_text(encoding="utf-8")
    assert "# Tournament Path Diagnostics" in text
    assert "selected legacy final simulation model_variant: `baseline_v2`" in text
    assert "Per-Model Champion Comparison" in text
    assert "Knockout Context Warning" in text
    assert "Sample Hydrated Knockout Contexts" in text
    assert "rating_diff" in text
