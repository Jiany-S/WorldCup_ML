"""Audit local normalized Sportmonks provider outputs for coverage and readiness."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.providers import sportmonks_transform as transform
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

TABLE_COLUMNS = {
    "fixtures": transform.FIXTURE_COLUMNS,
    "fixture_statistics": transform.STATISTICS_COLUMNS,
    "lineups": transform.LINEUP_COLUMNS,
    "xg_team": transform.XG_TEAM_COLUMNS,
    "xg_player": transform.XG_PLAYER_COLUMNS,
    "pressure": transform.PRESSURE_COLUMNS,
}

FEATURE_FAMILIES = [
    ("fixtures_and_scores", "fixtures"),
    ("team_match_statistics", "fixture_statistics"),
    ("lineups_and_minutes", "lineups"),
    ("team_xg", "xg_team"),
    ("player_xg", "xg_player"),
    ("pressure", "pressure"),
    ("provider_coverage", "provider_coverage"),
]


def _table_paths(input_dir: str | Path, prefix: str) -> dict[str, Path]:
    root = Path(input_dir)
    return {name: root / f"{prefix}_{name}.csv" for name in TABLE_COLUMNS}


def _coverage_path(input_dir: str | Path, prefix: str) -> Path:
    return Path(input_dir).parent / "processed" / f"{prefix}_provider_coverage.csv"


def _read_optional(path: Path, columns: list[str]) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=columns)
    frame = pd.read_csv(path)
    forbidden = [col for col in frame.columns if _is_forbidden_column(col)]
    if forbidden:
        raise ValueError(f"Forbidden odds/betting columns in {path.name}: {forbidden}")
    return frame


def _is_forbidden_column(column: str) -> bool:
    lowered = str(column).lower()
    if lowered.startswith("has_"):
        return False
    return any(marker in lowered for marker in transform.FORBIDDEN_FIELD_MARKERS)


def load_normalized_tables(input_dir: str | Path, prefix: str = "sportmonks") -> dict[str, pd.DataFrame]:
    """Load normalized Sportmonks tables, using empty stable frames when missing."""
    paths = _table_paths(input_dir, prefix)
    frames = {name: _read_optional(path, TABLE_COLUMNS[name]) for name, path in paths.items()}
    coverage = _coverage_path(input_dir, prefix)
    frames["provider_coverage"] = _read_optional(coverage, transform.COVERAGE_COLUMNS) if coverage.exists() else pd.DataFrame(columns=transform.COVERAGE_COLUMNS)
    return frames


def build_inventory(input_dir: str | Path, prefix: str = "sportmonks") -> pd.DataFrame:
    """Summarize local Sportmonks tables and their basic coverage."""
    frames = load_normalized_tables(input_dir, prefix)
    rows: list[dict[str, object]] = []
    for table_name, frame in frames.items():
        fixture_col = "provider_fixture_id" if "provider_fixture_id" in frame.columns else None
        date_col = "date" if "date" in frame.columns else None
        team_cols = [col for col in ("team_id", "home_team_id", "away_team_id") if col in frame.columns]
        team_values = [frame[col].dropna() for col in team_cols if not frame[col].dropna().empty]
        teams = pd.concat(team_values, ignore_index=True) if team_values else pd.Series(dtype=object)
        notes = "available" if len(frame) else "missing or empty"
        rows.append(
            {
                "table_name": table_name,
                "rows": int(len(frame)),
                "unique_fixtures": int(frame[fixture_col].nunique(dropna=True)) if fixture_col else 0,
                "date_min": _date_bound(frame, date_col, "min") if date_col else "",
                "date_max": _date_bound(frame, date_col, "max") if date_col else "",
                "unique_leagues": int(frame["league_id"].nunique(dropna=True)) if "league_id" in frame.columns else 0,
                "unique_seasons": int(frame["season_id"].nunique(dropna=True)) if "season_id" in frame.columns else 0,
                "unique_teams": int(teams.dropna().nunique()) if not teams.empty else 0,
                "has_data": bool(len(frame) > 0),
                "notes": notes,
            }
        )
    return pd.DataFrame(rows, columns=[
        "table_name",
        "rows",
        "unique_fixtures",
        "date_min",
        "date_max",
        "unique_leagues",
        "unique_seasons",
        "unique_teams",
        "has_data",
        "notes",
    ])


def build_feature_readiness(input_dir: str | Path, prefix: str = "sportmonks") -> pd.DataFrame:
    """Build a modeling-readiness summary from local Sportmonks tables."""
    frames = load_normalized_tables(input_dir, prefix)
    fixtures = frames["fixtures"]
    total_fixtures = max(int(fixtures["provider_fixture_id"].nunique(dropna=True)) if "provider_fixture_id" in fixtures else 0, 1)
    fixture_team_pairs = _fixture_team_pairs(fixtures)
    total_team_pairs = max(len(fixture_team_pairs), 1)

    rows: list[dict[str, object]] = []
    for family, source_table in FEATURE_FAMILIES:
        frame = frames.get(source_table, pd.DataFrame())
        fixture_coverage = _fixture_coverage(frame, total_fixtures)
        team_coverage = _team_coverage(frame, fixture_team_pairs, total_team_pairs, source_table)
        usable = _usable_for_modeling(family, frame, fixture_coverage)
        rows.append(
            {
                "feature_family": family,
                "source_table": source_table,
                "rows": int(len(frame)),
                "fixture_coverage_rate": round(float(fixture_coverage), 4),
                "team_coverage_rate": round(float(team_coverage), 4),
                "usable_for_modeling": bool(usable),
                "leakage_safe_if_rolled": bool(family != "provider_coverage"),
                "notes": _readiness_note(family, frame, usable),
            }
        )
    return pd.DataFrame(rows, columns=[
        "feature_family",
        "source_table",
        "rows",
        "fixture_coverage_rate",
        "team_coverage_rate",
        "usable_for_modeling",
        "leakage_safe_if_rolled",
        "notes",
    ])


def _date_bound(frame: pd.DataFrame, column: str | None, bound: str) -> str:
    dates = pd.to_datetime(frame[column], errors="coerce").dropna()
    if dates.empty:
        return ""
    value = dates.min() if bound == "min" else dates.max()
    return value.date().isoformat()


def _fixture_team_pairs(fixtures: pd.DataFrame) -> set[tuple[object, object]]:
    pairs: set[tuple[object, object]] = set()
    for _, row in fixtures.iterrows():
        fixture_id = row.get("provider_fixture_id")
        for col in ("home_team_id", "away_team_id"):
            team_id = row.get(col)
            if pd.notna(fixture_id) and pd.notna(team_id):
                pairs.add((fixture_id, team_id))
    return pairs


def _fixture_coverage(frame: pd.DataFrame, total_fixtures: int) -> float:
    if frame.empty or "provider_fixture_id" not in frame.columns:
        return 0.0
    return frame["provider_fixture_id"].nunique(dropna=True) / total_fixtures


def _team_coverage(frame: pd.DataFrame, fixture_team_pairs: set[tuple[object, object]], total_team_pairs: int, source_table: str) -> float:
    if source_table == "fixtures":
        return 1.0 if fixture_team_pairs else 0.0
    if frame.empty or not {"provider_fixture_id", "team_id"}.issubset(frame.columns):
        return 0.0
    pairs = set(zip(frame["provider_fixture_id"], frame["team_id"]))
    return len(pairs & fixture_team_pairs) / total_team_pairs


def _usable_for_modeling(family: str, frame: pd.DataFrame, fixture_coverage: float) -> bool:
    if family == "provider_coverage":
        return True
    return bool(len(frame) > 0 and fixture_coverage > 0)


def _readiness_note(family: str, frame: pd.DataFrame, usable: bool) -> str:
    if usable:
        return "available; roll by prior matches before modeling"
    if family in {"team_xg", "player_xg", "pressure"}:
        return "missing or unavailable for current account/includes; keep optional"
    return "missing or empty; not usable until coverage exists"


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Sportmonks data audit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default=str(data_dir("interim")))
    parser.add_argument("--output", default=str(data_dir("processed", "sportmonks_data_inventory.csv")))
    parser.add_argument("--coverage-output", default=str(data_dir("processed", "sportmonks_feature_readiness.csv")))
    parser.add_argument("--prefix", default="sportmonks")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write Sportmonks data inventory and feature-readiness reports."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        inventory = build_inventory(args.input_dir, args.prefix)
        readiness = build_feature_readiness(args.input_dir, args.prefix)
        write_csv_artifact(
            inventory,
            args.output,
            artifact_type="sportmonks_data_inventory",
            source_paths=[args.input_dir],
            params={"prefix": args.prefix},
            overwrite=True,
        )
        write_csv_artifact(
            readiness,
            args.coverage_output,
            artifact_type="sportmonks_feature_readiness",
            source_paths=[args.input_dir],
            params={"prefix": args.prefix},
            overwrite=True,
        )
        print(f"wrote Sportmonks data inventory to {Path(args.output).resolve()}")
        print(f"inventory rows: {len(inventory)}")
        print(f"wrote Sportmonks feature readiness to {Path(args.coverage_output).resolve()}")
        print(f"readiness rows: {len(readiness)}")

    run_script("wc26.audit_sportmonks_data", _run)


if __name__ == "__main__":
    main()
