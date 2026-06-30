"""Convert local StatsBomb Open Data event JSON files to canonical events.

This script never downloads data. Provide a local JSON file or directory that
you have already obtained legally from StatsBomb Open Data.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.events import validate_events_frame
from wc26.utils.artifacts import metadata_path_for
from wc26.utils.io import ensure_parent_dir
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

CANONICAL_EVENT_COLUMNS = [
    "match_id",
    "date",
    "team",
    "opponent",
    "player",
    "event_type",
    "period",
    "timestamp_seconds",
    "x",
    "y",
    "end_x",
    "end_y",
    "outcome",
    "body_part",
    "is_shot",
    "is_goal",
    "source",
    "shot_type",
    "play_pattern",
    "possession_id",
    "provider_match_id",
    "provider_event_id",
]

PROGRESS_FILE_INTERVAL = 25
PROGRESS_TIME_INTERVAL_SECONDS = 30.0


def _json_files(path: Path) -> list[Path]:
    if path.is_dir():
        return sorted(path.glob("*.json"))
    return [path]


def _progress_path_for(path: str | Path) -> Path:
    output = Path(path)
    return output.with_suffix(f"{output.suffix}.progress.json")


def _load_progress(path: str | Path) -> dict[str, Any]:
    progress_path = _progress_path_for(path)
    if not progress_path.exists():
        return {"completed_files": [], "rows": 0}
    with progress_path.open("r", encoding="utf-8") as f:
        progress = json.load(f)
    completed = progress.get("completed_files", [])
    return {"completed_files": list(completed), "rows": int(progress.get("rows", 0))}


def _write_progress(path: str | Path, *, completed_files: set[str], rows: int) -> None:
    progress_path = _progress_path_for(path)
    payload = {
        "completed_files": sorted(completed_files),
        "rows": int(rows),
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    with progress_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)
        f.write("\n")


def _print_progress(
    *,
    completed_files: int,
    total_files: int,
    total_rows: int,
    started_at: float,
) -> None:
    if total_files == 0:
        return
    elapsed = max(time.monotonic() - started_at, 0.001)
    files_per_minute = completed_files / elapsed * 60
    percent = completed_files / total_files * 100
    print(
        f"progress: {completed_files}/{total_files} files ({percent:.1f}%), "
        f"{total_rows:,} rows, {files_per_minute:.1f} files/min",
        flush=True,
    )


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


def _opponents_from_events(events: list[dict[str, Any]]) -> dict[str, str]:
    teams = sorted({team for event in events if (team := _team_name(event, "team"))})
    if len(teams) != 2:
        return {}
    return {teams[0]: teams[1], teams[1]: teams[0]}


def _metadata_map(path: str | None) -> dict[str, dict[str, object]]:
    if path is None:
        return {}
    metadata = pd.read_csv(path)
    required = {"match_id", "date", "home_team", "away_team"}
    missing = required - set(metadata.columns)
    if missing:
        raise ValueError(f"Missing StatsBomb match metadata columns: {sorted(missing)}")
    return {
        str(row.match_id): {
            "date": row.date,
            "home_team": row.home_team,
            "away_team": row.away_team,
        }
        for row in metadata.itertuples(index=False)
    }


def _opponent_for(
    team: str | None,
    home_team: str | None,
    away_team: str | None,
    opponent_by_team: Mapping[str, str] | None = None,
) -> object:
    if team is None:
        return pd.NA
    team_text = str(team)
    if opponent_by_team and team_text in opponent_by_team:
        return opponent_by_team[team_text]
    if home_team is not None and away_team is not None:
        if team_text == str(home_team):
            return str(away_team)
        if team_text == str(away_team):
            return str(home_team)
    return pd.NA


def _canonical_row(
    event: dict[str, Any],
    *,
    match_id: str,
    match_date: str | None,
    home_team: str | None,
    away_team: str | None,
    opponent_by_team: Mapping[str, str] | None = None,
) -> dict[str, object]:
    location = event.get("location") or [0.0, 0.0]
    end_location = event.get("pass", {}).get("end_location") or event.get("carry", {}).get("end_location") or location
    shot = event.get("shot") if isinstance(event.get("shot"), dict) else {}
    event_type = event.get("type", {}).get("name") if isinstance(event.get("type"), dict) else event.get("type")
    team = _team_name(event, "team")
    opponent = _opponent_for(team, home_team, away_team, opponent_by_team)
    is_shot = str(event_type).lower() == "shot"
    outcome = None
    if shot:
        outcome = (shot.get("outcome") or {}).get("name") if isinstance(shot.get("outcome"), dict) else shot.get("outcome")
    return {
        "match_id": match_id,
        "date": match_date,
        "team": team,
        "opponent": opponent,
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


def _write_metadata(
    *,
    output: str | Path,
    rows: int,
    source_files: list[Path],
    params: dict[str, object],
) -> None:
    metadata_path = metadata_path_for(output)
    metadata = {
        "artifact_type": "events_canonical",
        "path": str(Path(output)),
        "format": "csv",
        "rows": int(rows),
        "columns": CANONICAL_EVENT_COLUMNS,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "overwrite": True,
        "source_paths": [str(path) for path in source_files],
        "config_path": None,
        "params": params,
    }
    with metadata_path.open("w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, sort_keys=True)
        f.write("\n")


def _append_rows(
    rows: list[dict[str, object]],
    *,
    output: str | Path,
    write_header: bool,
    strict: bool,
) -> int:
    if not rows:
        return 0
    frame = pd.DataFrame(rows, columns=CANONICAL_EVENT_COLUMNS)
    validate_events_frame(frame, path=output, strict=strict)
    frame.to_csv(output, mode="a", header=write_header, index=False)
    return len(frame)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for local StatsBomb event ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Local StatsBomb event JSON file or directory.")
    parser.add_argument("--output", default=str(data_dir("interim", "events_canonical.csv")))
    parser.add_argument("--match-date", default=None, help="Optional date to attach when JSON does not include it.")
    parser.add_argument("--match-id", default=None, help="Optional match ID for single-file inputs.")
    parser.add_argument("--home-team", default=None, help="Home team name for single-file conversion.")
    parser.add_argument("--away-team", default=None, help="Away team name for single-file conversion.")
    parser.add_argument(
        "--match-metadata",
        default=None,
        help="Optional CSV with match_id,date,home_team,away_team for directory conversion.",
    )
    parser.add_argument("--no-strict", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Resume from the output progress sidecar instead of starting over.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Convert local StatsBomb event JSON files to canonical CSV."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        input_path = Path(args.input)
        source_files = _json_files(input_path)
        metadata = _metadata_map(args.match_metadata)
        output_path = Path(args.output)
        ensure_parent_dir(output_path)
        metadata_path = metadata_path_for(output_path)
        progress_path = _progress_path_for(output_path)
        if args.resume:
            progress = _load_progress(output_path)
            completed_files = set(str(path) for path in progress["completed_files"])
            total_rows = int(progress["rows"])
            write_header = not output_path.exists() or output_path.stat().st_size == 0
            if completed_files and not output_path.exists():
                raise FileNotFoundError(
                    f"Cannot resume because progress exists but output CSV is missing: {output_path}"
                )
        else:
            if output_path.exists():
                output_path.unlink()
            if metadata_path.exists():
                metadata_path.unlink()
            if progress_path.exists():
                progress_path.unlink()
            completed_files = set()
            total_rows = 0
            write_header = True
        total_files = len(source_files)
        started_at = time.monotonic()
        last_progress_at = started_at
        last_progress_count = len(completed_files)
        if args.resume and completed_files:
            print(
                f"resuming StatsBomb event ingest: {len(completed_files)}/{total_files} files already complete, "
                f"{total_rows:,} rows already written",
                flush=True,
            )
        else:
            print(f"starting StatsBomb event ingest: {total_files} files", flush=True)
        for file_path in source_files:
            file_key = str(file_path.resolve())
            if file_key in completed_files:
                continue
            with file_path.open("r", encoding="utf-8") as f:
                payload = json.load(f)
            events = payload if isinstance(payload, list) else payload.get("events", [])
            opponent_by_team = _opponents_from_events(events)
            match_id = str(args.match_id or file_path.stem)
            match_meta = metadata.get(match_id, {})
            match_date = args.match_date or match_meta.get("date")
            home_team = args.home_team or match_meta.get("home_team")
            away_team = args.away_team or match_meta.get("away_team")
            rows: list[dict[str, object]] = []
            for event in events:
                rows.append(
                    _canonical_row(
                        event,
                        match_id=match_id,
                        match_date=match_date,
                        home_team=home_team,
                        away_team=away_team,
                        opponent_by_team=opponent_by_team,
                    )
                )
            total_rows += _append_rows(
                rows,
                output=output_path,
                write_header=write_header,
                strict=not args.no_strict,
            )
            write_header = False
            completed_files.add(file_key)
            _write_progress(output_path, completed_files=completed_files, rows=total_rows)
            completed_count = len(completed_files)
            now = time.monotonic()
            if (
                completed_count == total_files
                or completed_count - last_progress_count >= PROGRESS_FILE_INTERVAL
                or now - last_progress_at >= PROGRESS_TIME_INTERVAL_SECONDS
            ):
                _print_progress(
                    completed_files=completed_count,
                    total_files=total_files,
                    total_rows=total_rows,
                    started_at=started_at,
                )
                last_progress_at = now
                last_progress_count = completed_count
        _write_metadata(
            output=output_path,
            rows=total_rows,
            source_files=[*source_files, *([Path(args.match_metadata)] if args.match_metadata else [])],
            params={
                "match_date": args.match_date,
                "match_id": args.match_id,
                "home_team": args.home_team,
                "away_team": args.away_team,
                "match_metadata": args.match_metadata,
                "chunked_by_file": True,
                "resume": args.resume,
            },
        )
        print(f"wrote canonical events to {Path(args.output).resolve()}")
        print(f"event rows: {total_rows}")

    run_script("wc26.ingest_statsbomb_open_data", _run)


if __name__ == "__main__":
    main()
