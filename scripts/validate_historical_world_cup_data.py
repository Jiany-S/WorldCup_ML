"""Validate historical World Cup replay input data packs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.schemas.historical_world_cup import validate_historical_world_cup_pack
from wc26.utils.script_runner import run_script


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--historical-root", default=str(ROOT / "data" / "historical" / "world_cups"))
    return parser


def validate_year(year_dir: Path) -> None:
    """Validate one historical World Cup directory."""
    fixtures = pd.read_csv(year_dir / "fixtures.csv")
    teams = pd.read_csv(year_dir / "teams.csv")
    actual = pd.read_csv(year_dir / "actual_results.csv")
    features = pd.read_csv(year_dir / "pre_tournament_features.csv")
    fixtures["date"] = pd.to_datetime(fixtures["date"], errors="coerce")
    start = pd.Timestamp(fixtures["date"].min())
    result = validate_historical_world_cup_pack(
        fixtures,
        teams,
        actual,
        features,
        tournament_start=start,
    )
    if not result.ok:
        raise ValueError("Historical World Cup pack validation failed: " + "; ".join(result.errors))
    print(f"validated historical World Cup pack: {year_dir}")
    print(f"fixtures: {len(fixtures)}")
    print(f"teams: {len(teams)}")
    print(f"actual_results: {len(actual)}")
    print(f"pre_tournament_features: {len(features)}")


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        validate_year(Path(args.historical_root) / str(args.year))

    run_script("wc26.validate_historical_world_cup_data", _run)


if __name__ == "__main__":
    main()
