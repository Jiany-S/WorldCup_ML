from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from scripts import ingest_statsbomb_open_data
from wc26.features.xg import build_shots_with_xg, build_team_event_features


def _shot_event(event_id: str, team: str, *, x: float, y: float, outcome: str = "Saved") -> dict[str, object]:
    return {
        "id": event_id,
        "type": {"name": "Shot"},
        "team": {"name": team},
        "possession_team": {"name": team},
        "player": {"name": f"{team} Player"},
        "period": 1,
        "timestamp": "00:10:00.000",
        "location": [x, y],
        "shot": {
            "outcome": {"name": outcome},
            "body_part": {"name": "Right Foot"},
            "type": {"name": "Open Play"},
        },
    }


def _pass_event(event_id: str, team: str) -> dict[str, object]:
    return {
        "id": event_id,
        "type": {"name": "Pass"},
        "team": {"name": team},
        "possession_team": {"name": team},
        "player": {"name": f"{team} Player"},
        "period": 1,
        "timestamp": "00:05:00.000",
        "location": [40, 40],
        "pass": {"end_location": [60, 42]},
    }


def test_statsbomb_single_file_conversion_uses_home_away_opponents(tmp_path: Path) -> None:
    source = tmp_path / "1001.json"
    output = tmp_path / "events.csv"
    source.write_text(
        json.dumps(
            [
                _shot_event("e1", "Home FC", x=108, y=40, outcome="Goal"),
                _shot_event("e2", "Away FC", x=100, y=35),
            ]
        ),
        encoding="utf-8",
    )

    ingest_statsbomb_open_data.main(
        [
            "--input",
            str(source),
            "--output",
            str(output),
            "--match-id",
            "1001",
            "--match-date",
            "2025-01-01",
            "--home-team",
            "Home FC",
            "--away-team",
            "Away FC",
        ]
    )

    out = pd.read_csv(output)
    assert out.loc[out["team"].eq("Home FC"), "opponent"].iloc[0] == "Away FC"
    assert out.loc[out["team"].eq("Away FC"), "opponent"].iloc[0] == "Home FC"
    assert out["opponent"].notna().all()


def test_statsbomb_directory_conversion_uses_match_metadata(tmp_path: Path) -> None:
    events_dir = tmp_path / "events"
    events_dir.mkdir()
    (events_dir / "1001.json").write_text(
        json.dumps([_shot_event("e1", "Alpha", x=108, y=40), _shot_event("e2", "Beta", x=100, y=35)]),
        encoding="utf-8",
    )
    (events_dir / "1002.json").write_text(
        json.dumps([_shot_event("e3", "Gamma", x=105, y=42), _shot_event("e4", "Delta", x=101, y=30)]),
        encoding="utf-8",
    )
    metadata = tmp_path / "statsbomb_matches.csv"
    pd.DataFrame(
        [
            {"match_id": "1001", "date": "2025-01-01", "home_team": "Alpha", "away_team": "Beta"},
            {"match_id": "1002", "date": "2025-02-01", "home_team": "Gamma", "away_team": "Delta"},
        ]
    ).to_csv(metadata, index=False)
    output = tmp_path / "events.csv"

    ingest_statsbomb_open_data.main(
        ["--input", str(events_dir), "--output", str(output), "--match-metadata", str(metadata)]
    )

    out = pd.read_csv(output)
    assert set(out["match_id"].astype(str)) == {"1001", "1002"}
    assert out.loc[out["team"].eq("Alpha"), "opponent"].iloc[0] == "Beta"
    assert out.loc[out["team"].eq("Delta"), "opponent"].iloc[0] == "Gamma"
    assert set(out["date"]) == {"2025-01-01", "2025-02-01"}


def test_statsbomb_directory_conversion_falls_back_to_event_teams_for_renamed_metadata(tmp_path: Path) -> None:
    events_dir = tmp_path / "events"
    events_dir.mkdir()
    (events_dir / "1001.json").write_text(
        json.dumps(
            [
                _shot_event("e1", "OL Reign", x=108, y=40),
                _shot_event("e2", "Portland Thorns", x=100, y=35),
            ]
        ),
        encoding="utf-8",
    )
    metadata = tmp_path / "statsbomb_matches.csv"
    pd.DataFrame(
        [
            {
                "match_id": "1001",
                "date": "2025-01-01",
                "home_team": "Seattle Reign",
                "away_team": "Portland Thorns",
            },
        ]
    ).to_csv(metadata, index=False)
    output = tmp_path / "events.csv"

    ingest_statsbomb_open_data.main(
        ["--input", str(events_dir), "--output", str(output), "--match-metadata", str(metadata)]
    )

    out = pd.read_csv(output)
    assert out.loc[out["team"].eq("OL Reign"), "opponent"].iloc[0] == "Portland Thorns"
    assert out.loc[out["team"].eq("Portland Thorns"), "opponent"].iloc[0] == "OL Reign"
    assert out["opponent"].notna().all()


def test_statsbomb_directory_conversion_can_resume_from_progress(tmp_path: Path) -> None:
    events_dir = tmp_path / "events"
    events_dir.mkdir()
    first = events_dir / "1001.json"
    second = events_dir / "1002.json"
    first.write_text(
        json.dumps([_shot_event("e1", "Alpha", x=108, y=40), _shot_event("e2", "Beta", x=100, y=35)]),
        encoding="utf-8",
    )
    second.write_text(
        json.dumps([_shot_event("e3", "Gamma", x=105, y=42), _shot_event("e4", "Delta", x=101, y=30)]),
        encoding="utf-8",
    )
    metadata = tmp_path / "statsbomb_matches.csv"
    pd.DataFrame(
        [
            {"match_id": "1001", "date": "2025-01-01", "home_team": "Alpha", "away_team": "Beta"},
            {"match_id": "1002", "date": "2025-02-01", "home_team": "Gamma", "away_team": "Delta"},
        ]
    ).to_csv(metadata, index=False)
    output = tmp_path / "events.csv"
    pd.DataFrame(
        [
            ingest_statsbomb_open_data._canonical_row(
                _shot_event("e1", "Alpha", x=108, y=40),
                match_id="1001",
                match_date="2025-01-01",
                home_team="Alpha",
                away_team="Beta",
            ),
            ingest_statsbomb_open_data._canonical_row(
                _shot_event("e2", "Beta", x=100, y=35),
                match_id="1001",
                match_date="2025-01-01",
                home_team="Alpha",
                away_team="Beta",
            ),
        ],
        columns=ingest_statsbomb_open_data.CANONICAL_EVENT_COLUMNS,
    ).to_csv(output, index=False)
    ingest_statsbomb_open_data._write_progress(
        output,
        completed_files={str(first.resolve())},
        rows=2,
    )

    ingest_statsbomb_open_data.main(
        ["--input", str(events_dir), "--output", str(output), "--match-metadata", str(metadata), "--resume"]
    )

    out = pd.read_csv(output)
    assert len(out) == 4
    assert set(out["match_id"].astype(str)) == {"1001", "1002"}
    assert out["provider_event_id"].tolist().count("e1") == 1


def test_xg_against_uses_true_opponent_after_statsbomb_conversion(tmp_path: Path) -> None:
    events_dir = tmp_path / "events"
    events_dir.mkdir()
    source = events_dir / "1001.json"
    output = tmp_path / "events.csv"
    source.write_text(
        json.dumps(
            [
                _shot_event("e1", "Home FC", x=108, y=40, outcome="Goal"),
                _shot_event("e2", "Away FC", x=100, y=35),
            ]
        ),
        encoding="utf-8",
    )
    (events_dir / "1002.json").write_text(
        json.dumps([_pass_event("e3", "Home FC"), _pass_event("e4", "Away FC")]),
        encoding="utf-8",
    )
    metadata = tmp_path / "statsbomb_matches.csv"
    pd.DataFrame(
        [
            {"match_id": "1001", "date": "2025-01-01", "home_team": "Home FC", "away_team": "Away FC"},
            {"match_id": "1002", "date": "2025-02-01", "home_team": "Home FC", "away_team": "Away FC"},
        ]
    ).to_csv(metadata, index=False)
    ingest_statsbomb_open_data.main(
        ["--input", str(events_dir), "--output", str(output), "--match-metadata", str(metadata)]
    )

    events = pd.read_csv(output)
    shots = build_shots_with_xg(events)
    match_features = build_team_event_features(events, shots, window_matches=1)
    second_match = match_features[match_features["date"].astype(str).eq("2025-02-01")]

    assert set(events["opponent"]) == {"Home FC", "Away FC"}
    home_xg = shots.loc[shots["team"].eq("Home FC"), "xg"].sum()
    away_xg = shots.loc[shots["team"].eq("Away FC"), "xg"].sum()
    home_prior = second_match.loc[second_match["team"].eq("Home FC")].iloc[0]
    away_prior = second_match.loc[second_match["team"].eq("Away FC")].iloc[0]
    assert home_prior["xg_against_per90"] == away_xg
    assert away_prior["xg_against_per90"] == home_xg
