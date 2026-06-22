from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from wc26.ingestion.ratings import load_team_ratings_csv


def test_load_team_ratings_csv_normalizes_aliases(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame([{"date": "2025-01-01", "team": "USA", "rating": 1800, "ranking": 12, "source": "elo"}]).to_csv(
        source, index=False
    )

    out = load_team_ratings_csv(source)

    assert out.loc[0, "team"] == "United States"
    assert out.loc[0, "rating"] == 1800
    assert out.loc[0, "rating_rank"] == 12
    assert out.loc[0, "source"] == "elo"


def test_load_team_ratings_csv_requires_contract_columns(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame([{"date": "2025-01-01", "team": "A", "rating": 1000}]).to_csv(source, index=False)

    with pytest.raises(ValueError, match="Missing required rating columns"):
        load_team_ratings_csv(source)


def test_load_team_ratings_csv_accepts_canonical_rating_rank(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame([{"date": "2025-01-01", "team": "A", "rating": 1000, "rating_rank": 3, "source": "fifa"}]).to_csv(source, index=False)

    out = load_team_ratings_csv(source)

    assert out.loc[0, "rating_rank"] == 3
    assert out.loc[0, "rating_type"] == "fifa"


def test_load_team_ratings_csv_rejects_duplicate_team_dates(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame(
        [
            {"date": "2025-01-01", "team": "A", "rating": 1000, "rating_rank": 1, "source": "elo"},
            {"date": "2025-01-01", "team": "A", "rating": 1001, "rating_rank": 2, "source": "elo"},
        ]
    ).to_csv(source, index=False)

    with pytest.raises(ValueError, match="Duplicate rating snapshots"):
        load_team_ratings_csv(source)


def test_load_team_ratings_csv_keeps_latest_as_of_cutoff(tmp_path: Path) -> None:
    source = tmp_path / "ratings.csv"
    pd.DataFrame(
        [
            {"date": "2026-06-01", "team": "USA", "rating": 1800, "rating_rank": 10, "source": "elo"},
            {"date": "2026-06-11", "team": "USA", "rating": 1900, "rating_rank": 5, "source": "elo"},
            {"date": "2026-06-01", "team": "Canada", "rating": 1700, "rating_rank": 20, "source": "manual"},
        ]
    ).to_csv(source, index=False)

    out = load_team_ratings_csv(source, as_of_date="2026-06-10")

    assert len(out) == 2
    assert out.loc[out["team"].eq("United States"), "rating"].iloc[0] == 1800
    assert set(out["source"]) == {"elo", "manual"}


def test_load_team_ratings_csv_rejects_template_and_unknown_source(tmp_path: Path) -> None:
    template = tmp_path / "ratings.csv"
    pd.DataFrame(
        [{"date": "2026-06-01", "team": "Example Team", "rating": 1, "rating_rank": 1, "source": "manual"}]
    ).to_csv(template, index=False)
    with pytest.raises(ValueError, match="template/example"):
        load_team_ratings_csv(template)

    bad_source = tmp_path / "bad_source.csv"
    pd.DataFrame(
        [{"date": "2026-06-01", "team": "A", "rating": 1, "rating_rank": 1, "source": "odds"}]
    ).to_csv(bad_source, index=False)
    with pytest.raises(ValueError, match="Unsupported rating sources"):
        load_team_ratings_csv(bad_source)
