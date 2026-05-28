from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from wc26.ingestion.ratings import load_team_ratings_csv


def test_load_team_ratings_csv_normalizes_aliases(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame([{"date": "2025-01-01", "team": "USA", "rating": 1800, "ranking": 12}]).to_csv(
        source, index=False
    )

    out = load_team_ratings_csv(source)

    assert out.loc[0, "team"] == "United States"
    assert out.loc[0, "rating"] == 1800
    assert out.loc[0, "rating_rank"] == 12


def test_load_team_ratings_csv_requires_rating_or_rank(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame([{"date": "2025-01-01", "team": "A"}]).to_csv(source, index=False)

    with pytest.raises(ValueError, match="at least one"):
        load_team_ratings_csv(source)


def test_load_team_ratings_csv_accepts_canonical_rating_rank(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame([{"date": "2025-01-01", "team": "A", "rating_rank": 3}]).to_csv(source, index=False)

    out = load_team_ratings_csv(source)

    assert out.loc[0, "rating_rank"] == 3


def test_load_team_ratings_csv_rejects_duplicate_team_dates(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame(
        [
            {"date": "2025-01-01", "team": "A", "rating": 1000},
            {"date": "2025-01-01", "team": "A", "rating": 1001},
        ]
    ).to_csv(source, index=False)

    with pytest.raises(ValueError, match="Duplicate rating snapshots"):
        load_team_ratings_csv(source)
