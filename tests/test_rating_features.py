from __future__ import annotations

import pandas as pd

from wc26.features.ratings import add_asof_ratings


def test_add_asof_ratings_uses_latest_prior_snapshot() -> None:
    matches = pd.DataFrame(
        [
            {"date": "2025-01-15", "team_a": "A", "team_b": "B"},
        ]
    )
    ratings = pd.DataFrame(
        [
            {"date": "2025-01-01", "team": "A", "rating": 1000},
            {"date": "2025-01-20", "team": "A", "rating": 2000},
            {"date": "2025-01-01", "team": "B", "rating": 900},
        ]
    )

    out = add_asof_ratings(matches, ratings)

    assert out.loc[0, "rating_a"] == 1000
    assert out.loc[0, "rating_b"] == 900
    assert out.loc[0, "rating_diff"] == 100


def test_add_asof_ratings_handles_missing_team_rating() -> None:
    matches = pd.DataFrame([{"date": "2025-01-15", "team_a": "A", "team_b": "B"}])
    ratings = pd.DataFrame([{"date": "2025-01-01", "team": "A", "rating": 1000}])

    out = add_asof_ratings(matches, ratings)

    assert out.loc[0, "rating_a"] == 1000
    assert pd.isna(out.loc[0, "rating_b"])
