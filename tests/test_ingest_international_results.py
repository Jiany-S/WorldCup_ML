from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from wc26.ingestion.international_results import load_international_results_csv, normalize_international_results


def test_international_results_maps_common_columns_and_aliases(tmp_path: Path) -> None:
    source = tmp_path / "international_results.csv"
    pd.DataFrame(
        [
            {
                "date": "2024-06-01",
                "home_team": "USA",
                "away_team": "Korea Republic",
                "home_score": "2",
                "away_score": "1",
                "tournament": "Friendly",
                "city": "Test City",
                "country": "Test Country",
                "neutral": "TRUE",
                "source_match_id": "row-1",
            },
            {
                "date": "2024-06-02",
                "home_team": "IR Iran",
                "away_team": "Canada",
                "home_score": 0,
                "away_score": 0,
                "tournament": "Friendly",
                "city": "Other City",
                "country": "Other Country",
                "neutral": "false",
            },
            {
                "date": "2024-06-03",
                "home_team": "DR Congo",
                "away_team": "Türkiye",
                "home_score": 3,
                "away_score": 2,
                "tournament": "Friendly",
                "city": "Third City",
                "country": "Third Country",
                "neutral": "false",
            },
        ]
    ).to_csv(source, index=False)

    out = load_international_results_csv(source)

    assert len(out) == 3
    assert out.loc[0, "team_a"] == "United States"
    assert out.loc[0, "team_b"] == "South Korea"
    assert out.loc[0, "goals_a"] == 2
    assert out.loc[0, "goals_b"] == 1
    assert out.loc[0, "competition"] == "Friendly"
    assert out.loc[0, "tournament"] == "Friendly"
    assert out.loc[0, "city"] == "Test City"
    assert out.loc[0, "country"] == "Test Country"
    assert bool(out.loc[0, "neutral_site"]) is True
    assert out.loc[0, "venue"] == "Test City, Test Country"
    assert out.loc[0, "source_match_id"] == "row-1"
    assert out.loc[1, "team_a"] == "Iran"
    assert bool(out.loc[1, "neutral_site"]) is False
    assert out.loc[2, "team_a"] == "Democratic Republic of the Congo"
    assert out.loc[2, "team_b"] == "Turkey"
    assert str(out.loc[2, "source_match_id"]).startswith("international_results_csv_")


def test_international_results_drops_rows_with_missing_scores() -> None:
    raw = pd.DataFrame(
        [
            {
                "date": "2024-06-01",
                "home_team": "USA",
                "away_team": "Canada",
                "home_score": 2,
                "away_score": 1,
            },
            {
                "date": "2024-06-02",
                "home_team": "Mexico",
                "away_team": "Canada",
                "home_score": None,
                "away_score": 0,
            },
        ]
    )

    out = normalize_international_results(raw)

    assert len(out) == 1
    assert out.loc[0, "team_a"] == "United States"
    assert out.loc[0, "team_b"] == "Canada"
    assert out.loc[0, "competition"] == "International"
    assert bool(out.loc[0, "neutral_site"]) is False


def test_international_results_filters_by_start_date_unless_all_history() -> None:
    raw = pd.DataFrame(
        [
            {
                "date": "2015-12-31",
                "home_team": "USA",
                "away_team": "Canada",
                "home_score": 1,
                "away_score": 1,
            },
            {
                "date": "2016-01-01",
                "home_team": "USA",
                "away_team": "Mexico",
                "home_score": 2,
                "away_score": 0,
            },
        ]
    )

    filtered = normalize_international_results(raw, start_date="2016-01-01")
    all_history = normalize_international_results(raw, start_date="2016-01-01", include_all_history=True)

    assert len(filtered) == 1
    assert filtered.loc[0, "team_b"] == "Mexico"
    assert len(all_history) == 2


def test_international_results_rejects_missing_required_columns() -> None:
    raw = pd.DataFrame([{"date": "2024-06-01", "home_team": "USA"}])

    with pytest.raises(ValueError, match="Missing required international results columns"):
        normalize_international_results(raw)
