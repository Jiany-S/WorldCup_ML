from __future__ import annotations

from scripts import ingest_international_results, summarize_match_features as summarize_script
from wc26.features.summary import summarize_match_features

import pandas as pd


def test_summarize_match_features_detects_missing_fixture_teams() -> None:
    matches = pd.DataFrame(
        [
            {
                "date": "2024-06-01",
                "competition": "Friendly",
                "team_a": "United States",
                "team_b": "Canada",
                "goals_a": 2,
                "goals_b": 1,
            }
        ]
    )
    fixtures = pd.DataFrame(
        [
            {
                "stage": "group",
                "team_a": "United States",
                "team_b": "Mexico",
            }
        ]
    )

    summary = summarize_match_features(matches, fixtures)

    assert summary["matches"] == 1
    assert summary["date_min"] == "2024-06-01"
    assert summary["date_max"] == "2024-06-01"
    assert summary["teams"] == 2
    assert summary["competitions"] == ["Friendly"]
    assert summary["missing_required_counts"] == {
        "date": 0,
        "team_a": 0,
        "team_b": 0,
        "goals_a": 0,
        "goals_b": 0,
    }
    assert summary["fixture_teams"] == 2
    assert summary["fixture_teams_missing_from_history"] == ["Mexico"]
    assert summary["fixture_team_coverage_complete"] is False


def test_new_real_data_script_parsers_accept_expected_overrides() -> None:
    ingest_args = ingest_international_results.build_parser().parse_args(
        ["--input", "raw.csv", "--output", "canonical.csv", "--config", "sources.yaml"]
    )
    summary_args = summarize_script.build_parser().parse_args(
        ["--matches", "features.csv", "--fixtures", "fixtures.csv"]
    )

    assert ingest_args.input == "raw.csv"
    assert ingest_args.output == "canonical.csv"
    assert ingest_args.config == "sources.yaml"
    assert summary_args.matches == "features.csv"
    assert summary_args.fixtures == "fixtures.csv"
