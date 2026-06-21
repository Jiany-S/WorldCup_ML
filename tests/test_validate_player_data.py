from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from wc26.features.player_data import validate_player_frames, validate_player_paths


def _squads() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "as_of_date": "2026-06-01",
                "team": "United States",
                "player_name": "Real Player A",
                "position": "Forward",
                "club": "Club A",
                "league": "Premier League",
                "source": "test",
            },
            {
                "as_of_date": "2026-06-01",
                "team": "Canada",
                "player_name": "Real Player B",
                "position": "Midfielder",
                "club": "Club B",
                "league": "MLS",
                "source": "test",
            },
        ]
    )


def test_player_validator_rejects_template_rows() -> None:
    squads = _squads()
    squads.loc[0, "player_name"] = "Example Player"

    with pytest.raises(ValueError, match="template/example"):
        validate_player_frames(squads=squads)


def test_player_validator_reports_missing_files_without_strict_crash(tmp_path: Path) -> None:
    report = validate_player_paths(
        squads_path=tmp_path / "missing_squads.csv",
        season_stats_path=tmp_path / "missing_stats.csv",
        strict=False,
    )

    assert not report.empty
    assert report["blocking_for_report"].astype(bool).any()
    assert "squad file missing" in " ".join(report["notes"].astype(str))


def test_player_validator_detects_fixture_team_and_stat_coverage() -> None:
    squads = _squads()
    season_stats = pd.DataFrame(
        [
            {
                "player_name": "Real Player A",
                "season": 2025,
                "club": "Club A",
                "league": "Premier League",
                "competition": "League",
                "minutes": 1000,
                "goals": 5,
                "assists": 2,
                "source": "test",
                "xg": 4.5,
                "xa": 1.5,
            }
        ]
    )
    fixtures = pd.DataFrame([{"team_a": "United States", "team_b": "Mexico"}])

    report = validate_player_frames(squads=squads, season_stats=season_stats, fixtures=fixtures)

    fixture_row = report[report["entity_type"] == "fixture_team_player_coverage"].iloc[0]
    stat_rows = report[report["entity_type"] == "team_player_stat_coverage"]
    assert "Mexico" in fixture_row["missing_fields"]
    assert "Real Player B" in "|".join(stat_rows["missing_fields"].astype(str))
