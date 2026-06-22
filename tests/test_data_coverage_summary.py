from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import summarize_data_coverage


def test_data_coverage_summary_detects_missing_fixture_teams(tmp_path: Path) -> None:
    matches = tmp_path / "match_features.csv"
    fixtures = tmp_path / "fixtures.csv"
    output = tmp_path / "coverage.csv"
    pd.DataFrame(
        [
            {
                "date": "2025-01-01",
                "competition": "Friendly",
                "team_a": "United States",
                "team_b": "Canada",
                "goals_a": 2,
                "goals_b": 1,
            }
        ]
    ).to_csv(matches, index=False)
    pd.DataFrame(
        [
            {
                "stage": "group",
                "team_a": "United States",
                "team_b": "Mexico",
            }
        ]
    ).to_csv(fixtures, index=False)

    summarize_data_coverage.main(
        [
            "--matches",
            str(matches),
            "--fixtures",
            str(fixtures),
            "--player-coverage",
            str(tmp_path / "missing_player_coverage.csv"),
            "--output",
            str(output),
        ]
    )

    report = pd.read_csv(output)
    row = report[report["entity_type"] == "fixture_team_match_history"].iloc[0]
    player_row = report[report["entity_type"] == "fixture_team_player_aggregates"].iloc[0]
    assert "Mexico" in row["missing_fields"]
    assert bool(row["blocking_for_report"]) is True
    assert "player aggregate file missing" in player_row["notes"]


def test_data_coverage_summary_flags_cutoff_leakage_and_rating_gaps(tmp_path: Path) -> None:
    matches = tmp_path / "match_features.csv"
    fixtures = tmp_path / "fixtures.csv"
    ratings = tmp_path / "ratings.csv"
    output = tmp_path / "coverage.csv"
    pd.DataFrame(
        [
            {
                "date": "2026-06-11",
                "competition": "World Cup",
                "team_a": "United States",
                "team_b": "Canada",
                "goals_a": 2,
                "goals_b": 1,
            }
        ]
    ).to_csv(matches, index=False)
    pd.DataFrame(
        [
            {
                "date": "2026-06-11",
                "stage": "group",
                "team_a": "United States",
                "team_b": "Mexico",
            }
        ]
    ).to_csv(fixtures, index=False)
    pd.DataFrame(
        [
            {
                "date": "2026-06-01",
                "team": "United States",
                "rating": 1800,
                "rating_rank": 10,
                "source": "elo",
            }
        ]
    ).to_csv(ratings, index=False)

    summarize_data_coverage.main(
        [
            "--matches",
            str(matches),
            "--fixtures",
            str(fixtures),
            "--ratings",
            str(ratings),
            "--player-coverage",
            str(tmp_path / "missing_player_coverage.csv"),
            "--output",
            str(output),
            "--pre-tournament-cutoff",
            "2026-06-10",
        ]
    )

    report = pd.read_csv(output)
    leakage = report[report["entity_type"] == "pre_tournament_cutoff_safety"].iloc[0]
    rating = report[report["entity_type"] == "fixture_team_rating_coverage"].iloc[0]
    assert "latest_match_date_after_cutoff" in leakage["missing_fields"]
    assert bool(leakage["blocking_for_report"]) is True
    assert "Mexico" in rating["missing_fields"]
