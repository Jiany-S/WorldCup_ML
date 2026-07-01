"""Validate normalized optional Sportmonks provider outputs."""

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

REQUIRED_COLUMNS = {
    "fixtures": transform.FIXTURE_COLUMNS,
    "fixture_statistics": transform.STATISTICS_COLUMNS,
    "lineups": transform.LINEUP_COLUMNS,
    "xg_team": transform.XG_TEAM_COLUMNS,
    "xg_player": transform.XG_PLAYER_COLUMNS,
    "pressure": transform.PRESSURE_COLUMNS,
}


def _read_optional(path: Path, columns: list[str]) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=columns)
    return pd.read_csv(path)


def _table_paths(input_dir: str | Path, prefix: str) -> dict[str, Path]:
    root = Path(input_dir)
    return {
        "fixtures": root / f"{prefix}_fixtures.csv",
        "fixture_statistics": root / f"{prefix}_fixture_statistics.csv",
        "lineups": root / f"{prefix}_lineups.csv",
        "xg_team": root / f"{prefix}_xg_team.csv",
        "xg_player": root / f"{prefix}_xg_player.csv",
        "pressure": root / f"{prefix}_pressure.csv",
    }


def validate_sportmonks_tables(input_dir: str | Path, *, prefix: str = "sportmonks") -> pd.DataFrame:
    """Validate normalized Sportmonks tables and return provider coverage rows."""
    paths = _table_paths(input_dir, prefix)
    frames = {key: _read_optional(path, REQUIRED_COLUMNS[key]) for key, path in paths.items()}
    notes: list[str] = []
    for key, frame in frames.items():
        missing = set(REQUIRED_COLUMNS[key]) - set(frame.columns)
        if missing:
            raise ValueError(f"Missing Sportmonks {key} columns: {sorted(missing)}")
        forbidden = [col for col in frame.columns if any(marker in col.lower() for marker in transform.FORBIDDEN_FIELD_MARKERS)]
        if forbidden:
            raise ValueError(f"Forbidden odds/betting columns in Sportmonks {key}: {forbidden}")

    fixtures = frames["fixtures"]
    if not fixtures.empty and fixtures.duplicated(["provider_fixture_id"]).any():
        raise ValueError("Duplicate Sportmonks fixture rows")

    stats = frames["fixture_statistics"]
    if not stats.empty and stats.duplicated(["provider_fixture_id", "team_id", "statistic_type_id", "period"]).any():
        raise ValueError("Duplicate Sportmonks fixture/team/statistic/period rows")

    for key in ("xg_team", "xg_player"):
        xg_frame = frames[key]
        if xg_frame.empty:
            continue
        if xg_frame["source"].astype(str).ne("sportmonks").any():
            raise ValueError(f"Sportmonks {key} rows must use source=sportmonks")
        coverage = pd.to_numeric(xg_frame["coverage_score"], errors="coerce")
        if coverage.isna().any() or ~coverage.between(0.0, 1.0).all():
            raise ValueError(f"Sportmonks {key} coverage_score must be numeric between 0 and 1")

    if frames["xg_team"].empty and frames["xg_player"].empty:
        notes.append("xG unavailable or not included; coverage is zero")

    pressure = frames["pressure"]
    if pressure.empty:
        notes.append("pressure unavailable or not included; coverage is zero")
    else:
        minute = pd.to_numeric(pressure["minute"], errors="coerce")
        value = pd.to_numeric(pressure["pressure_value"], errors="coerce")
        if minute.isna().any() or (minute < 0).any():
            raise ValueError("Sportmonks pressure minute must be non-negative numeric")
        if value.isna().any():
            raise ValueError("Sportmonks pressure_value must be numeric")

    coverage = transform.provider_coverage_frame(frames)
    if notes and not coverage.empty:
        coverage.loc[coverage["entity"].isin(["xg_team", "xg_player", "pressure"]), "notes"] = coverage.loc[
            coverage["entity"].isin(["xg_team", "xg_player", "pressure"]), "notes"
        ].astype(str)
    return coverage


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Sportmonks data validation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default=str(data_dir("interim")))
    parser.add_argument("--coverage-output", default=str(data_dir("processed", "sportmonks_provider_coverage.csv")))
    parser.add_argument("--output-prefix", default="sportmonks")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Validate normalized Sportmonks provider tables."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        coverage = validate_sportmonks_tables(args.input_dir, prefix=args.output_prefix)
        write_csv_artifact(
            coverage,
            args.coverage_output,
            artifact_type="sportmonks_provider_coverage",
            source_paths=[args.input_dir],
            params={"output_prefix": args.output_prefix},
            overwrite=True,
        )
        print(f"wrote Sportmonks coverage report to {Path(args.coverage_output).resolve()}")
        print(f"coverage rows: {len(coverage)}")

    run_script("wc26.validate_sportmonks_data", _run)


if __name__ == "__main__":
    main()
