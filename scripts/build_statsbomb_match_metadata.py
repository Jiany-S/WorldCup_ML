"""Build a compact StatsBomb Open Data match metadata CSV from local files."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.io import ensure_parent_dir
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

OUTPUT_COLUMNS = [
    "match_id",
    "date",
    "home_team",
    "away_team",
    "competition_id",
    "season_id",
    "competition_name",
    "season_name",
    "match_status",
    "match_week",
]


def _json_files(root: Path) -> list[Path]:
    if not root.exists():
        raise FileNotFoundError(f"StatsBomb matches root does not exist: {root}")
    if root.is_file():
        return [root]
    return sorted(root.rglob("*.json"))


def _load_match_payload(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        payload = json.load(f)
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        matches = payload.get("matches")
        if isinstance(matches, list):
            return [item for item in matches if isinstance(item, dict)]
        return [payload]
    return []


def _nested_value(mapping: dict[str, Any], key: str, nested_key: str) -> Any:
    value = mapping.get(key)
    if isinstance(value, dict):
        return value.get(nested_key)
    return None


def _path_ids(path: Path, matches_root: Path) -> tuple[str | None, str | None]:
    try:
        rel = path.relative_to(matches_root)
    except ValueError:
        return None, None
    if len(rel.parts) >= 2:
        return rel.parts[0], Path(rel.parts[1]).stem
    return None, None


def _metadata_row(match: dict[str, Any], path: Path, matches_root: Path) -> dict[str, Any]:
    path_competition_id, path_season_id = _path_ids(path, matches_root)
    return {
        "match_id": match.get("match_id") or match.get("id"),
        "date": match.get("match_date") or match.get("date") or match.get("match_datetime"),
        "home_team": _nested_value(match, "home_team", "home_team_name") or match.get("home_team_name"),
        "away_team": _nested_value(match, "away_team", "away_team_name") or match.get("away_team_name"),
        "competition_id": _nested_value(match, "competition", "competition_id")
        or match.get("competition_id")
        or path_competition_id,
        "season_id": _nested_value(match, "season", "season_id") or match.get("season_id") or path_season_id,
        "competition_name": _nested_value(match, "competition", "competition_name") or match.get("competition_name"),
        "season_name": _nested_value(match, "season", "season_name") or match.get("season_name"),
        "match_status": match.get("match_status"),
        "match_week": match.get("match_week"),
    }


def build_metadata(matches_root: str | Path) -> pd.DataFrame:
    """Read nested StatsBomb match metadata JSON files into a compact table."""
    root = Path(matches_root)
    rows: list[dict[str, Any]] = []
    for path in _json_files(root):
        for match in _load_match_payload(path):
            rows.append(_metadata_row(match, path, root))
    frame = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)
    if frame.empty:
        return frame
    frame = frame.dropna(subset=["match_id"]).copy()
    frame["match_id"] = frame["match_id"].astype(str)
    return frame.drop_duplicates(subset=["match_id"]).sort_values("match_id").reset_index(drop=True)


def missing_event_metadata_ids(events_root: str | Path, metadata: pd.DataFrame) -> list[str]:
    """Return event JSON stems that are absent from the metadata table."""
    root = Path(events_root)
    if not root.exists():
        raise FileNotFoundError(f"StatsBomb events root does not exist: {root}")
    event_ids = {path.stem for path in root.glob("*.json")}
    metadata_ids = set(metadata["match_id"].dropna().astype(str)) if "match_id" in metadata.columns else set()
    return sorted(event_ids - metadata_ids, key=_sort_match_id)


def _sort_match_id(value: str) -> tuple[int, int | str]:
    return (0, int(value)) if value.isdigit() else (1, value)


def _write_missing_ids(path: str | Path, missing_ids: list[str]) -> None:
    output = Path(path)
    ensure_parent_dir(output)
    output.write_text("\n".join(missing_ids) + ("\n" if missing_ids else ""), encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for local StatsBomb match metadata extraction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--matches-root",
        default=r"C:\Users\jijos\Desktop\open-data\data\matches",
        help="Local StatsBomb Open Data matches directory or JSON file.",
    )
    parser.add_argument(
        "--events-root",
        default=None,
        help="Optional local StatsBomb events directory used to report event IDs with missing match metadata.",
    )
    parser.add_argument("--output", default=str(data_dir("interim", "statsbomb_match_metadata.csv")))
    parser.add_argument(
        "--missing-output",
        default=str(data_dir("processed", "statsbomb_missing_match_metadata_ids.txt")),
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Build local StatsBomb match metadata and missing-ID diagnostics."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        metadata = build_metadata(args.matches_root)
        write_csv_artifact(
            metadata,
            args.output,
            artifact_type="statsbomb_match_metadata",
            source_paths=[args.matches_root],
            params={"matches_root": args.matches_root, "events_root": args.events_root},
            overwrite=True,
        )
        missing_ids: list[str] = []
        if args.events_root:
            missing_ids = missing_event_metadata_ids(args.events_root, metadata)
            _write_missing_ids(args.missing_output, missing_ids)
        print(f"wrote StatsBomb match metadata to {Path(args.output).resolve()}")
        print(f"metadata rows: {len(metadata)}")
        if args.events_root:
            print(f"wrote missing metadata IDs to {Path(args.missing_output).resolve()}")
            print(f"missing metadata IDs: {len(missing_ids)}")

    run_script("wc26.build_statsbomb_match_metadata", _run)


if __name__ == "__main__":
    main()
