from __future__ import annotations

import pandas as pd

from scripts.merge_team_ratings import merge_team_ratings, rating_coverage_report


def test_merge_team_ratings_static_cutoff_creates_diff_columns() -> None:
    matches = pd.DataFrame(
        [
            {
                "date": "2026-06-10",
                "team_a": "United States",
                "team_b": "Canada",
                "goals_a": 1,
                "goals_b": 0,
            }
        ]
    )
    ratings = pd.DataFrame(
        [
            {"date": "2026-06-01", "team": "United States", "rating": 1800, "rating_rank": 10},
            {"date": "2026-06-11", "team": "United States", "rating": 1900, "rating_rank": 5},
            {"date": "2026-06-01", "team": "Canada", "rating": 1700, "rating_rank": 20},
        ]
    )

    out = merge_team_ratings(matches, ratings, as_of_date="2026-06-10")

    assert out.loc[0, "team_a_rating"] == 1800
    assert out.loc[0, "team_b_rating"] == 1700
    assert out.loc[0, "rating_diff_a_minus_b"] == 100
    assert out.loc[0, "rating_rank_diff_a_minus_b"] == -10
    assert out.loc[0, "rating_a"] == 1800
    assert out.loc[0, "rating_b"] == 1700
    assert out.loc[0, "rating_rank_a"] == 10
    assert out.loc[0, "rating_rank_b"] == 20
    assert out.loc[0, "rating_diff"] == 100
    assert out.loc[0, "rating_rank_diff"] == -10


def test_merge_team_ratings_historical_asof_avoids_future_rating() -> None:
    matches = pd.DataFrame([{"date": "2026-06-10", "team_a": "A", "team_b": "B"}])
    ratings = pd.DataFrame(
        [
            {"date": "2026-06-01", "team": "A", "rating": 1000, "rating_rank": 10},
            {"date": "2026-06-11", "team": "A", "rating": 2000, "rating_rank": 1},
            {"date": "2026-06-01", "team": "B", "rating": 900, "rating_rank": 20},
        ]
    )

    out = merge_team_ratings(matches, ratings)

    assert out.loc[0, "team_a_rating"] == 1000
    assert out.loc[0, "team_b_rating"] == 900
    assert out.loc[0, "rating_diff"] == 100


def test_merge_team_ratings_creates_rated_fixture_columns() -> None:
    fixtures = pd.DataFrame(
        [
            {
                "fixture_id": "m001_group_a",
                "match_no": 1,
                "date": "2026-06-12",
                "stage": "group",
                "group": "A",
                "team_a": "United States",
                "team_b": "Canada",
                "neutral_site": True,
                "venue": "Test Stadium",
            }
        ]
    )
    ratings = pd.DataFrame(
        [
            {"date": "2026-06-01", "team": "United States", "rating": 1800, "rating_rank": 10},
            {"date": "2026-06-01", "team": "Canada", "rating": 1700, "rating_rank": 20},
        ]
    )

    out = merge_team_ratings(fixtures, ratings, as_of_date="2026-06-10")

    expected = {
        "fixture_id",
        "match_no",
        "date",
        "stage",
        "group",
        "team_a",
        "team_b",
        "neutral_site",
        "venue",
        "team_a_rating",
        "team_b_rating",
        "rating_a",
        "rating_b",
        "rating_diff",
        "rating_rank_diff",
        "rating_diff_a_minus_b",
        "rating_rank_diff_a_minus_b",
    }
    assert expected.issubset(out.columns)
    assert out.loc[0, "rating_diff"] == 100


def test_rating_coverage_report_lists_missing_fixture_teams() -> None:
    ratings = pd.DataFrame([{"date": "2026-06-01", "team": "United States", "rating": 1800, "rating_rank": 10}])
    fixtures = pd.DataFrame([{"team_a": "United States", "team_b": "Mexico"}])

    report = rating_coverage_report(ratings=ratings, fixtures=fixtures, as_of_date="2026-06-10")

    assert report.loc[0, "entity_type"] == "fixture_team_rating_coverage"
    assert "Mexico" in report.loc[0, "missing_fields"]
    assert bool(report.loc[0, "blocking_for_report"]) is True
