from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from pydantic import ValidationError

from wc26.ingestion.harmonize import normalize_team_name
from wc26.ingestion.openfootball import load_openfootball_csv
from wc26.ingestion.statsbomb import load_statsbomb_open_data
from wc26.schemas.match import MatchRecord


def test_openfootball_loader_validates_and_harmonizes_input(tmp_path: Path) -> None:
    source = tmp_path / "matches.csv"
    pd.DataFrame(
        [
            {
                "date": "2025-03-21",
                "competition": "Friendly",
                "home_team": "USA",
                "away_team": "Canada",
                "home_goals": 2,
                "away_goals": 1,
                "venue": "Test Stadium",
                "source_match_id": "m-1",
            }
        ]
    ).to_csv(source, index=False)

    out = load_openfootball_csv(source)

    assert out.loc[0, "team_a"] == "United States"
    assert out.loc[0, "team_b"] == "Canada"
    assert str(out.loc[0, "match_id"]).startswith("match_")
    assert out.loc[0, "venue"] == "Test Stadium"
    assert out.loc[0, "source_match_id"] == "m-1"
    assert bool(out.loc[0, "neutral_site"]) is True


def test_openfootball_loader_rejects_missing_required_columns(tmp_path: Path) -> None:
    source = tmp_path / "matches.csv"
    pd.DataFrame([{"date": "2025-03-21", "home_team": "USA"}]).to_csv(source, index=False)

    with pytest.raises(ValueError, match="Missing required columns"):
        load_openfootball_csv(source)


def test_openfootball_loader_rejects_invalid_dates(tmp_path: Path) -> None:
    source = tmp_path / "matches.csv"
    pd.DataFrame(
        [
            {
                "date": "not-a-date",
                "competition": "Friendly",
                "home_team": "USA",
                "away_team": "Canada",
                "home_goals": 2,
                "away_goals": 1,
            }
        ]
    ).to_csv(source, index=False)

    with pytest.raises(ValueError):
        load_openfootball_csv(source)


def test_match_schema_rejects_same_team_after_validation() -> None:
    with pytest.raises(ValidationError, match="team_a and team_b must differ"):
        MatchRecord(
            date="2025-03-21",
            competition="Friendly",
            team_a="Canada",
            team_b="Canada",
            goals_a=1,
            goals_b=0,
        )


def test_harmonization_covers_common_international_aliases() -> None:
    assert normalize_team_name(" U.S.A. ") == "United States"
    assert normalize_team_name("Korea Republic") == "South Korea"
    assert normalize_team_name("IR Iran") == "Iran"
    assert normalize_team_name("Cote d'Ivoire") == "Ivory Coast"


def test_statsbomb_loader_reads_match_metadata_json(tmp_path: Path) -> None:
    source = tmp_path / "statsbomb_matches.json"
    source.write_text(
        json.dumps(
            [
                {
                    "match_id": 123,
                    "match_date": "2025-06-10",
                    "competition": {"competition_name": "International Friendly"},
                    "competition_stage": {"name": "Group Stage"},
                    "home_team": {"home_team_name": "USA"},
                    "away_team": {"away_team_name": "Mexico"},
                    "home_score": 1,
                    "away_score": 1,
                    "stadium": {"name": "Example Stadium"},
                    "neutral_ground": True,
                }
            ]
        ),
        encoding="utf-8",
    )

    out = load_statsbomb_open_data(source)

    assert len(out) == 1
    assert str(out.loc[0, "match_id"]).startswith("match_")
    assert out.loc[0, "source_match_id"] == "123"
    assert out.loc[0, "team_a"] == "United States"
    assert out.loc[0, "team_b"] == "Mexico"
    assert out.loc[0, "stage"] == "Group Stage"


def test_statsbomb_loader_rejects_malformed_match_metadata(tmp_path: Path) -> None:
    source = tmp_path / "bad_statsbomb_matches.json"
    source.write_text(json.dumps([{"match_date": "2025-06-10"}]), encoding="utf-8")

    with pytest.raises(ValueError, match="Missing StatsBomb match fields"):
        load_statsbomb_open_data(source)
