from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import diagnose_model_inputs


def test_diagnose_model_inputs_writes_markdown_report(tmp_path: Path) -> None:
    matches = tmp_path / "match_features_rated.csv"
    fixtures = tmp_path / "fixture_prediction_input_rated.csv"
    ratings = tmp_path / "team_ratings_canonical.csv"
    predictions = tmp_path / "final_fixture_predictions.csv"
    champions = tmp_path / "final_champion_rates.csv"
    output = tmp_path / "model_input_diagnostics.md"

    pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "team_a": "A",
                "team_b": "B",
                "goals_a": 1,
                "goals_b": 0,
                "rating_diff": 100,
                "rating_rank_diff": -5,
            }
        ]
    ).to_csv(matches, index=False)
    pd.DataFrame(
        [
            {
                "fixture_id": "f1",
                "team_a": "A",
                "team_b": "B",
                "rating_diff": 100,
                "rating_rank_diff": -5,
                "team_a_rating": 1600,
                "team_b_rating": 1500,
            }
        ]
    ).to_csv(fixtures, index=False)
    pd.DataFrame(
        [
            {"date": "2026-06-01", "team": "A", "rating": 1600, "rating_rank": 1, "source": "elo", "rating_type": "elo_internal"},
            {"date": "2026-06-01", "team": "B", "rating": 1500, "rating_rank": 2, "source": "elo", "rating_type": "elo_internal"},
        ]
    ).to_csv(ratings, index=False)
    pd.DataFrame(
        [
            {
                "fixture_id": "f1",
                "model_variant": "baseline_v2",
                "team_a": "A",
                "team_b": "B",
                "lambda_a": 1.5,
                "lambda_b": 1.0,
                "p_team_a_win": 0.55,
                "p_draw": 0.25,
                "p_team_b_win": 0.20,
            }
        ]
    ).to_csv(predictions, index=False)
    pd.DataFrame([{"team": "A", "champion_rate": 0.6}, {"team": "B", "champion_rate": 0.4}]).to_csv(
        champions, index=False
    )

    diagnose_model_inputs.main(
        [
            "--matches",
            str(matches),
            "--fixtures",
            str(fixtures),
            "--ratings",
            str(ratings),
            "--fixture-predictions",
            str(predictions),
            "--champion-rates",
            str(champions),
            "--as-of-date",
            "2026-06-10",
            "--output",
            str(output),
        ]
    )

    text = output.read_text(encoding="utf-8")
    assert "# Model Input Diagnostics" in text
    assert "Latest Top 30 Elo Teams" in text
    assert "Largest Lambda Gaps" in text
