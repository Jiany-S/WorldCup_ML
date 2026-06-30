"""Build shot xG and rolling team event features from canonical events."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.xg import SHOT_OUTPUT_COLUMNS, TEAM_EVENT_FEATURE_COLUMNS
from wc26.ingestion.events import EVENT_REQUIRED_COLUMNS, looks_like_template
from wc26.utils.artifacts import metadata_path_for
from wc26.utils.io import ensure_parent_dir
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

UTC = timezone.utc
PROGRESS_TIME_INTERVAL_SECONDS = 30.0

EVENT_READ_COLUMNS = [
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
    "provider_event_id",
]
TEXT_COLUMNS = [
    "match_id",
    "date",
    "team",
    "opponent",
    "player",
    "event_type",
    "outcome",
    "body_part",
    "source",
    "shot_type",
    "play_pattern",
    "provider_event_id",
]
STATE_COLUMNS = [
    "match_id",
    "date",
    "team",
    "opponent",
    "directness_sum",
    "directness_count",
    "event_count",
    "xg_for",
    "shots_for",
    "goals_for",
    "shot_seconds_sum",
    "shot_seconds_count",
    "goal_seconds_sum",
    "goal_seconds_count",
]


def _progress_path_for(path: str | Path) -> Path:
    output = Path(path)
    return output.with_suffix(f"{output.suffix}.progress.json")


def _state_path_for(path: str | Path) -> Path:
    output = Path(path)
    return output.with_suffix(f"{output.suffix}.match_team_state.csv")


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    ensure_parent_dir(path)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)
        f.write("\n")


def _load_progress(path: str | Path) -> dict[str, Any]:
    progress_path = _progress_path_for(path)
    if not progress_path.exists():
        return {
            "completed_chunks": 0,
            "event_rows_read": 0,
            "event_rows_used": 0,
            "dropped_missing_date_rows": 0,
            "dropped_invalid_coordinate_rows": 0,
            "shot_rows": 0,
        }
    with progress_path.open("r", encoding="utf-8") as f:
        progress = json.load(f)
    return {
        "completed_chunks": int(progress.get("completed_chunks", 0)),
        "event_rows_read": int(progress.get("event_rows_read", 0)),
        "event_rows_used": int(progress.get("event_rows_used", 0)),
        "dropped_missing_date_rows": int(progress.get("dropped_missing_date_rows", 0)),
        "dropped_invalid_coordinate_rows": int(progress.get("dropped_invalid_coordinate_rows", 0)),
        "shot_rows": int(progress.get("shot_rows", 0)),
    }


def _write_progress(path: str | Path, progress: dict[str, Any]) -> None:
    payload = {**progress, "updated_at_utc": datetime.now(UTC).isoformat()}
    _write_json(_progress_path_for(path), payload)


def _write_metadata(
    path: str | Path,
    *,
    artifact_type: str,
    rows: int,
    columns: list[str],
    source_paths: list[str | Path],
    params: dict[str, Any],
) -> None:
    metadata = {
        "artifact_type": artifact_type,
        "path": str(Path(path)),
        "format": "csv",
        "rows": int(rows),
        "columns": columns,
        "created_at_utc": datetime.now(UTC).isoformat(),
        "overwrite": True,
        "source_paths": [str(Path(p)) for p in source_paths],
        "config_path": None,
        "params": params,
    }
    _write_json(metadata_path_for(path), metadata)


def _input_total_rows(events_path: str | Path) -> int | None:
    metadata_path = metadata_path_for(events_path)
    if not metadata_path.exists():
        return None
    try:
        with metadata_path.open("r", encoding="utf-8") as f:
            metadata = json.load(f)
        rows = metadata.get("rows")
        return int(rows) if rows is not None else None
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None


def _validate_event_header(events_path: str | Path) -> list[str]:
    sample = pd.read_csv(events_path, nrows=1000)
    missing = set(EVENT_REQUIRED_COLUMNS) - set(sample.columns)
    if missing:
        raise ValueError(f"Missing event columns for xG build: {sorted(missing)}")
    if looks_like_template(sample, events_path):
        raise ValueError("Event data appears to contain template/example rows")
    return [col for col in EVENT_READ_COLUMNS if col in sample.columns]


def _parse_bool_series(values: pd.Series) -> pd.Series:
    normalized = values.astype("string").str.strip().str.lower()
    return normalized.isin({"1", "true", "t", "yes", "y"})


def _prepare_chunk(chunk: pd.DataFrame, end_date: str | None) -> tuple[pd.DataFrame, dict[str, int]]:
    stats = {
        "dropped_missing_date_rows": 0,
        "dropped_invalid_coordinate_rows": 0,
    }
    working = chunk.copy()
    for col in EVENT_READ_COLUMNS:
        if col not in working.columns:
            working[col] = pd.NA

    working["date"] = pd.to_datetime(working["date"], errors="coerce")
    missing_date = working["date"].isna()
    stats["dropped_missing_date_rows"] = int(missing_date.sum())
    working = working.loc[~missing_date].copy()
    if end_date:
        cutoff = pd.to_datetime(end_date, errors="raise")
        working = working.loc[working["date"] <= cutoff].copy()

    for col in ("x", "y", "end_x", "end_y", "timestamp_seconds"):
        working[col] = pd.to_numeric(working[col], errors="coerce")
    invalid_coord = (
        working["x"].isna()
        | working["y"].isna()
        | working["end_x"].isna()
        | working["end_y"].isna()
        | ~working["x"].between(0.0, 120.0)
        | ~working["end_x"].between(0.0, 120.0)
        | ~working["y"].between(0.0, 80.0)
        | ~working["end_y"].between(0.0, 80.0)
    )
    stats["dropped_invalid_coordinate_rows"] = int(invalid_coord.sum())
    working = working.loc[~invalid_coord].copy()
    working["is_shot"] = _parse_bool_series(working["is_shot"])
    working["is_goal"] = _parse_bool_series(working["is_goal"])
    return working, stats


def _shot_xg_vectorized(shots: pd.DataFrame) -> pd.DataFrame:
    if shots.empty:
        return pd.DataFrame(columns=SHOT_OUTPUT_COLUMNS)
    out = shots.copy()
    x = out["x"].astype(float)
    y = out["y"].astype(float)
    distance = np.hypot(120.0 - x, 40.0 - y)
    dx = np.maximum(120.0 - x, 1e-6)
    angle = np.abs(np.arctan2(44.0 - y, dx) - np.arctan2(36.0 - y, dx))

    text = (
        out["shot_type"].fillna("").astype(str).str.lower()
        + " "
        + out["play_pattern"].fillna("").astype(str).str.lower()
        + " "
        + out["event_type"].fillna("").astype(str).str.lower()
    )
    is_penalty = text.str.contains("penalty", regex=False)
    is_free_kick = text.str.contains("free kick", regex=False) | text.str.contains("free-kick", regex=False)
    is_header = out["body_part"].fillna("").astype(str).str.lower().str.contains("head", regex=False)
    logit = -1.35 - 0.095 * distance + 1.15 * angle - 0.45 * is_header.astype(float) - 0.35 * is_free_kick.astype(float)
    xg = np.clip(1.0 / (1.0 + np.exp(-logit)), 0.001, 0.95)
    out["xg"] = np.where(is_penalty, 0.76, xg)
    out["distance_to_goal"] = distance
    out["shot_angle"] = angle
    out["date"] = out["date"].dt.date
    for col in SHOT_OUTPUT_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    return out[SHOT_OUTPUT_COLUMNS]


def _chunk_match_team_state(events: pd.DataFrame, shots: pd.DataFrame) -> pd.DataFrame:
    if events.empty:
        return pd.DataFrame(columns=STATE_COLUMNS)
    working = events.copy()
    working["directness_component"] = (working["end_x"] - working["x"]).clip(lower=0) / 120.0
    base = (
        working.groupby(["match_id", "date", "team", "opponent"], as_index=False)
        .agg(
            directness_sum=("directness_component", "sum"),
            directness_count=("directness_component", "count"),
            event_count=("event_type", "size"),
        )
        .reset_index(drop=True)
    )
    base["date"] = pd.to_datetime(base["date"], errors="raise").dt.date
    if shots.empty:
        shot_state = pd.DataFrame(
            columns=[
                "match_id",
                "team",
                "xg_for",
                "shots_for",
                "goals_for",
                "shot_seconds_sum",
                "shot_seconds_count",
                "goal_seconds_sum",
                "goal_seconds_count",
            ]
        )
    else:
        shot_working = shots.copy()
        shot_working["goal_seconds"] = np.where(
            shot_working["is_goal"].astype(bool), shot_working["timestamp_seconds"], np.nan
        )
        shot_state = (
            shot_working.groupby(["match_id", "team"], as_index=False)
            .agg(
                xg_for=("xg", "sum"),
                shots_for=("xg", "size"),
                goals_for=("is_goal", "sum"),
                shot_seconds_sum=("timestamp_seconds", "sum"),
                shot_seconds_count=("timestamp_seconds", "count"),
                goal_seconds_sum=("goal_seconds", "sum"),
                goal_seconds_count=("goal_seconds", "count"),
            )
            .reset_index(drop=True)
        )
    state = base.merge(shot_state, on=["match_id", "team"], how="left")
    for col in STATE_COLUMNS:
        if col not in state.columns:
            state[col] = 0.0
    return state[STATE_COLUMNS]


def _merge_state(existing: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    frames = [_normalize_state_frame(frame) for frame in (existing, new) if not frame.empty]
    if not frames:
        return pd.DataFrame(columns=STATE_COLUMNS)
    if len(frames) == 1:
        combined = frames[0].copy()
    else:
        combined = pd.concat(frames, ignore_index=True)
    if combined.empty:
        return pd.DataFrame(columns=STATE_COLUMNS)
    key_cols = ["match_id", "date", "team", "opponent"]
    sum_cols = [col for col in STATE_COLUMNS if col not in key_cols]
    return combined.groupby(key_cols, as_index=False)[sum_cols].sum().reset_index(drop=True)


def _normalize_state_frame(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    key_cols = {"match_id", "date", "team", "opponent"}
    for col in STATE_COLUMNS:
        if col not in out.columns:
            out[col] = "" if col in key_cols else 0.0
    for col in key_cols:
        out[col] = out[col].astype("string")
    for col in [col for col in STATE_COLUMNS if col not in key_cols]:
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0.0)
    return out[STATE_COLUMNS]


def _load_state(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=STATE_COLUMNS)
    state = pd.read_csv(path, dtype={col: str for col in ("match_id", "date", "team", "opponent")})
    for col in STATE_COLUMNS:
        if col not in state.columns:
            state[col] = 0.0
    return state[STATE_COLUMNS]


def _build_team_features_from_state(state: pd.DataFrame, window_matches: int) -> pd.DataFrame:
    if window_matches <= 0:
        raise ValueError("window_matches must be positive")
    if state.empty:
        return pd.DataFrame(columns=TEAM_EVENT_FEATURE_COLUMNS)
    working = state.copy()
    working["date"] = pd.to_datetime(working["date"], errors="raise")
    numeric_cols = [col for col in STATE_COLUMNS if col not in {"match_id", "date", "team", "opponent"}]
    for col in numeric_cols:
        working[col] = pd.to_numeric(working[col], errors="coerce").fillna(0.0)
    working["directness_score"] = np.where(
        working["directness_count"].gt(0), working["directness_sum"] / working["directness_count"], 0.0
    )

    against = working[
        [
            "match_id",
            "opponent",
            "xg_for",
            "shots_for",
            "goals_for",
        ]
    ].rename(
        columns={
            "opponent": "team",
            "xg_for": "xg_against",
            "shots_for": "shots_against",
            "goals_for": "goals_against",
        }
    )
    match_team = working.merge(against, on=["match_id", "team"], how="left")
    for col in ("xg_against", "shots_against", "goals_against"):
        match_team[col] = pd.to_numeric(match_team[col], errors="coerce").fillna(0.0)
    match_team["avg_seconds_to_shot"] = np.where(
        match_team["shot_seconds_count"].gt(0), match_team["shot_seconds_sum"] / match_team["shot_seconds_count"], np.nan
    )
    match_team["avg_seconds_to_goal"] = np.where(
        match_team["goal_seconds_count"].gt(0), match_team["goal_seconds_sum"] / match_team["goal_seconds_count"], np.nan
    )
    match_team = match_team.sort_values(["team", "date", "match_id"]).reset_index(drop=True)

    rows: list[dict[str, object]] = []
    for team, group in match_team.groupby("team", sort=False):
        group = group.sort_values(["date", "match_id"]).reset_index(drop=True)
        for idx, row in group.iterrows():
            prior = group.iloc[max(0, idx - window_matches) : idx]
            event_matches = int(len(prior))
            values = {
                "xg_for": 0.0,
                "xg_against": 0.0,
                "shots_for": 0.0,
                "shots_against": 0.0,
                "goals_for": 0.0,
                "goals_against": 0.0,
                "avg_seconds_to_shot": 0.0,
                "avg_seconds_to_goal": 0.0,
                "directness_score": 0.0,
            }
            if event_matches:
                values.update(
                    {
                        "xg_for": float(prior["xg_for"].sum() / event_matches),
                        "xg_against": float(prior["xg_against"].sum() / event_matches),
                        "shots_for": float(prior["shots_for"].sum() / event_matches),
                        "shots_against": float(prior["shots_against"].sum() / event_matches),
                        "goals_for": float(prior["goals_for"].sum() / event_matches),
                        "goals_against": float(prior["goals_against"].sum() / event_matches),
                        "avg_seconds_to_shot": float(prior["avg_seconds_to_shot"].dropna().mean())
                        if prior["avg_seconds_to_shot"].notna().any()
                        else 0.0,
                        "avg_seconds_to_goal": float(prior["avg_seconds_to_goal"].dropna().mean())
                        if prior["avg_seconds_to_goal"].notna().any()
                        else 0.0,
                        "directness_score": float(prior["directness_score"].dropna().mean())
                        if prior["directness_score"].notna().any()
                        else 0.0,
                    }
                )
            rows.append(
                {
                    "date": row["date"].date(),
                    "team": team,
                    "event_matches": event_matches,
                    "xg_for_per90": values["xg_for"],
                    "xg_against_per90": values["xg_against"],
                    "shots_for_per90": values["shots_for"],
                    "shots_against_per90": values["shots_against"],
                    "goals_for_per90": values["goals_for"],
                    "goals_against_per90": values["goals_against"],
                    "xg_diff_per90": values["xg_for"] - values["xg_against"],
                    "avg_seconds_to_shot": values["avg_seconds_to_shot"],
                    "avg_seconds_to_goal": values["avg_seconds_to_goal"],
                    "directness_score": values["directness_score"],
                    "event_source_coverage_score": min(event_matches / window_matches, 1.0),
                }
            )
    return pd.DataFrame(rows, columns=TEAM_EVENT_FEATURE_COLUMNS).sort_values(["date", "team"]).reset_index(drop=True)


def _print_progress(
    progress: dict[str, Any],
    total_rows: int | None,
    started_at: float,
    *,
    started_rows: int = 0,
) -> None:
    elapsed = max(time.monotonic() - started_at, 0.001)
    rows_this_run = max(int(progress["event_rows_read"]) - int(started_rows), 0)
    rows_per_minute = int(rows_this_run / elapsed * 60)
    if total_rows:
        percent = progress["event_rows_read"] / total_rows * 100
        total_text = f"/{total_rows:,} rows ({percent:.1f}%)"
    else:
        total_text = " rows"
    print(
        f"progress: {progress['event_rows_read']:,}{total_text}, "
        f"{progress['shot_rows']:,} shots, {rows_per_minute:,} rows/min this run",
        flush=True,
    )


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for xG/event features."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", default=str(data_dir("interim", "events_canonical.csv")))
    parser.add_argument("--shots-output", default=str(data_dir("interim", "shots_with_xg.csv")))
    parser.add_argument("--team-output", default=str(data_dir("processed", "team_event_features.csv")))
    parser.add_argument("--window-matches", type=int, default=5)
    parser.add_argument("--end-date", default="2026-06-10")
    parser.add_argument("--chunksize", type=int, default=250_000)
    parser.add_argument("--resume", action="store_true", help="Resume from the xG progress sidecar.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Build optional xG and event-derived team features."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        events_path = Path(args.events)
        shots_path = Path(args.shots_output)
        team_path = Path(args.team_output)
        state_path = _state_path_for(team_path)
        progress_path = _progress_path_for(team_path)
        params = {
            "window_matches": args.window_matches,
            "end_date": args.end_date,
            "chunksize": args.chunksize,
            "dropped_missing_or_invalid_dates": True,
            "dropped_invalid_coordinates": True,
            "resume": args.resume,
        }

        read_columns = _validate_event_header(events_path)
        total_rows = _input_total_rows(events_path)
        ensure_parent_dir(shots_path)
        ensure_parent_dir(team_path)
        ensure_parent_dir(state_path)

        if args.resume:
            progress = _load_progress(team_path)
            state = _load_state(state_path)
            write_shots_header = not shots_path.exists() or shots_path.stat().st_size == 0
            if progress["completed_chunks"] and not state_path.exists():
                raise FileNotFoundError(f"Cannot resume because xG state is missing: {state_path}")
            if progress["completed_chunks"] and not shots_path.exists():
                raise FileNotFoundError(f"Cannot resume because shots output is missing: {shots_path}")
            print(
                f"resuming xG build: {progress['completed_chunks']} chunks complete, "
                f"{progress['event_rows_read']:,} event rows read, {progress['shot_rows']:,} shots written",
                flush=True,
            )
        else:
            for path in (
                shots_path,
                metadata_path_for(shots_path),
                team_path,
                metadata_path_for(team_path),
                state_path,
                progress_path,
            ):
                if path.exists():
                    path.unlink()
            progress = _load_progress(team_path)
            state = pd.DataFrame(columns=STATE_COLUMNS)
            write_shots_header = True
            print(f"starting xG build: chunksize={args.chunksize:,}", flush=True)

        started_at = time.monotonic()
        last_progress_at = started_at
        completed_rows = int(progress["event_rows_read"]) if args.resume else 0
        if total_rows is not None and completed_rows >= total_rows:
            reader = []
        else:
            reader = pd.read_csv(
                events_path,
                usecols=read_columns,
                chunksize=args.chunksize,
                dtype={col: str for col in TEXT_COLUMNS if col in read_columns},
                skiprows=range(1, completed_rows + 1) if completed_rows else None,
            )
        for chunk_idx, chunk in enumerate(reader, start=progress["completed_chunks"]):
            progress["event_rows_read"] += int(len(chunk))
            cleaned, dropped = _prepare_chunk(chunk, args.end_date)
            progress["dropped_missing_date_rows"] += dropped["dropped_missing_date_rows"]
            progress["dropped_invalid_coordinate_rows"] += dropped["dropped_invalid_coordinate_rows"]
            progress["event_rows_used"] += int(len(cleaned))

            shots = _shot_xg_vectorized(cleaned.loc[cleaned["is_shot"]].copy())
            if not shots.empty:
                shots.to_csv(shots_path, mode="a", header=write_shots_header, index=False)
                write_shots_header = False
            elif write_shots_header:
                pd.DataFrame(columns=SHOT_OUTPUT_COLUMNS).to_csv(shots_path, index=False)
                write_shots_header = False
            progress["shot_rows"] += int(len(shots))

            state = _merge_state(state, _chunk_match_team_state(cleaned, shots))
            state.to_csv(state_path, index=False)
            progress["completed_chunks"] = chunk_idx + 1
            _write_progress(team_path, progress)

            now = time.monotonic()
            if now - last_progress_at >= PROGRESS_TIME_INTERVAL_SECONDS:
                _print_progress(progress, total_rows, started_at, started_rows=completed_rows)
                last_progress_at = now

        _print_progress(progress, total_rows, started_at, started_rows=completed_rows)
        team_features = _build_team_features_from_state(state, args.window_matches)
        team_features.to_csv(team_path, index=False)
        _write_metadata(
            shots_path,
            artifact_type="shots_with_xg",
            rows=progress["shot_rows"],
            columns=SHOT_OUTPUT_COLUMNS,
            source_paths=[events_path],
            params=params,
        )
        _write_metadata(
            team_path,
            artifact_type="team_event_features",
            rows=len(team_features),
            columns=TEAM_EVENT_FEATURE_COLUMNS,
            source_paths=[events_path, shots_path],
            params={**params, **progress, "state_path": str(state_path)},
        )
        print(f"wrote shots with xG to {shots_path.resolve()}")
        print(f"wrote team event features to {team_path.resolve()}")
        print(f"shot rows: {progress['shot_rows']}")
        print(f"team feature rows: {len(team_features)}")
        print(f"dropped rows with missing/invalid date: {progress['dropped_missing_date_rows']}")
        print(f"dropped rows with invalid coordinates: {progress['dropped_invalid_coordinate_rows']}")

    run_script("wc26.build_xg_features", _run)


if __name__ == "__main__":
    main()
