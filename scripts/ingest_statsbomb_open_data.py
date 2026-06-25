"""Convert local StatsBomb Open Data event JSON files to canonical events.

This script never downloads data. Provide a local JSON file or directory that
you have already obtained legally from StatsBomb Open Data.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.events import validate_events_frame
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def _json_files(path: Path) -> list[Path]:
    if path.is_dir():
        return sorted(path.glob("*.json"))
    return [path]


def _timestamp_seconds(value: object) -> float:
    if value is None:
        return 0.0
    parts = str(value).split(":")
    if len(parts) != 3:
        return 0.0
    hours, minutes, seconds = parts
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def _team_name(event: dict[str, Any], key: str) -> str | None:
    value = event.get(key)
    if isinstance(value, dict):
        return value.get("name")
    return None


def _canonical_row(event: dict[str, Any], *, match_id: str, match_date: str | None) -> dict[str, object]:
    location = event.get("location") or [0.0, 0.0]
    end_location = event.get("pass", {}).get("end_location") or event.get("carry", {}).get("end_location") or location
    shot = event.get("shot") if isinstance(event.get("shot"), dict) else {}
    event_type = event.get("type", {}).get("name") if isinstance(event.get("type"), dict) else event.get("type")
    team = _team_name(event, "team")
    possession_team = _team_name(event, "possession_team")
    is_shot = str(event_type).lower() == "shot"
    outcome = None
    if shot:
        outcome = (shot.get("outcome") or {}).get("name") if isinstance(shot.get("outcome"), dict) else shot.get("outcome")
    return {
        "match_id": match_id,
        "date": match_date,
        "team": team,
        "opponent": pd.NA if possession_team == team else possession_team,
        "player": (event.get("player") or {}).get("name") if isinstance(event.get("player"), dict) else pd.NA,
        "event_type": event_type,
        "period": event.get("period"),
        "timestamp_seconds": _timestamp_seconds(event.get("timestamp")),
        "x": location[0] if len(location) > 0 else pd.NA,
        "y": location[1] if len(location) > 1 else pd.NA,
        "end_x": end_location[0] if len(end_location) > 0 else location[0],
        "end_y": end_location[1] if len(end_location) > 1 else location[1],
        "outcome": outcome,
        "body_part": (shot.get("body_part") or {}).get("name") if isinstance(shot.get("body_part"), dict) else pd.NA,
        "is_shot": is_shot,
        "is_goal": bool(is_shot and str(outcome).lower() == "goal"),
        "source": "statsbomb_open_data",
        "shot_type": (shot.get("type") or {}).get("name") if isinstance(shot.get("type"), dict) else pd.NA,
        "play_pattern": (event.get("play_pattern") or {}).get("name")
        if isinstance(event.get("play_pattern"), dict)
        else pd.NA,
        "possession_id": event.get("possession"),
        "provider_match_id": match_id,
        "provider_event_id": event.get("id"),
    }


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for local StatsBomb event ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Local StatsBomb event JSON file or directory.")
    parser.add_argument("--output", default=str(data_dir("interim", "events_canonical.csv")))
    parser.add_argument("--match-date", default=None, help="Optional date to attach when JSON does not include it.")
    parser.add_argument("--match-id", default=None, help="Optional match ID for single-file inputs.")
    parser.add_argument("--no-strict", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Convert local StatsBomb event JSON files to canonical CSV."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        input_path = Path(args.input)
        rows: list[dict[str, object]] = []
        source_files = _json_files(input_path)
        for file_path in source_files:
            with file_path.open("r", encoding="utf-8") as f:
                payload = json.load(f)
            events = payload if isinstance(payload, list) else payload.get("events", [])
            match_id = str(args.match_id or file_path.stem)
            for event in events:
                rows.append(_canonical_row(event, match_id=match_id, match_date=args.match_date))
        out = pd.DataFrame(rows)
        validate_events_frame(out, path=args.output, strict=not args.no_strict)
        write_csv_artifact(
            out,
            args.output,
            artifact_type="events_canonical",
            source_paths=source_files,
            params={"match_date": args.match_date, "match_id": args.match_id},
            overwrite=True,
        )
        print(f"wrote canonical events to {Path(args.output).resolve()}")
        print(f"event rows: {len(out)}")

    run_script("wc26.ingest_statsbomb_open_data", _run)


if __name__ == "__main__":
    main()
