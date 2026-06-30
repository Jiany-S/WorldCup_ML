from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from scripts import build_statsbomb_match_metadata


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_build_statsbomb_match_metadata_reads_nested_files_and_writes_expected_columns(tmp_path: Path) -> None:
    matches_root = tmp_path / "matches"
    events_root = tmp_path / "events"
    output = tmp_path / "statsbomb_match_metadata.csv"
    missing_output = tmp_path / "missing_ids.txt"
    _write_json(
        matches_root / "11" / "90.json",
        [
            {
                "match_id": 1001,
                "match_date": "2025-01-01",
                "home_team": {"home_team_name": "Home FC"},
                "away_team": {"away_team_name": "Away FC"},
                "competition": {"competition_id": 11, "competition_name": "Test Cup"},
                "season": {"season_id": 90, "season_name": "2025"},
                "match_status": "available",
                "match_week": 1,
            }
        ],
    )
    _write_json(events_root / "1001.json", [])

    build_statsbomb_match_metadata.main(
        [
            "--matches-root",
            str(matches_root),
            "--events-root",
            str(events_root),
            "--output",
            str(output),
            "--missing-output",
            str(missing_output),
        ]
    )

    metadata = pd.read_csv(output, dtype={"match_id": str})

    assert list(metadata.columns) == build_statsbomb_match_metadata.OUTPUT_COLUMNS
    assert metadata.loc[0, "match_id"] == "1001"
    assert metadata.loc[0, "date"] == "2025-01-01"
    assert metadata.loc[0, "home_team"] == "Home FC"
    assert metadata.loc[0, "away_team"] == "Away FC"
    assert metadata.loc[0, "competition_id"] == 11
    assert metadata.loc[0, "season_id"] == 90
    assert missing_output.read_text(encoding="utf-8") == ""


def test_build_statsbomb_match_metadata_detects_missing_event_ids_without_faking_rows(tmp_path: Path) -> None:
    matches_root = tmp_path / "matches"
    events_root = tmp_path / "events"
    output = tmp_path / "metadata.csv"
    missing_output = tmp_path / "missing_ids.txt"
    _write_json(
        matches_root / "11" / "90.json",
        [
            {
                "match_id": 1001,
                "match_date": "2025-01-01",
                "home_team": {"home_team_name": "Home FC"},
                "away_team": {"away_team_name": "Away FC"},
            }
        ],
    )
    _write_json(events_root / "1001.json", [])
    _write_json(events_root / "9999.json", [])

    build_statsbomb_match_metadata.main(
        [
            "--matches-root",
            str(matches_root),
            "--events-root",
            str(events_root),
            "--output",
            str(output),
            "--missing-output",
            str(missing_output),
        ]
    )

    metadata = pd.read_csv(output, dtype={"match_id": str})

    assert set(metadata["match_id"]) == {"1001"}
    assert missing_output.read_text(encoding="utf-8").splitlines() == ["9999"]


def test_build_statsbomb_match_metadata_handles_missing_optional_fields(tmp_path: Path) -> None:
    matches_root = tmp_path / "matches"
    _write_json(
        matches_root / "7" / "44.json",
        [
            {
                "match_id": "abc",
                "date": "2025-02-01",
                "home_team_name": "Alpha",
                "away_team_name": "Beta",
            }
        ],
    )

    metadata = build_statsbomb_match_metadata.build_metadata(matches_root)

    assert list(metadata.columns) == build_statsbomb_match_metadata.OUTPUT_COLUMNS
    assert metadata.loc[0, "match_id"] == "abc"
    assert metadata.loc[0, "competition_id"] == "7"
    assert metadata.loc[0, "season_id"] == "44"
    assert pd.isna(metadata.loc[0, "competition_name"])
    assert pd.isna(metadata.loc[0, "match_status"])
