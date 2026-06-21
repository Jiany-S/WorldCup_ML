"""Validate optional player/squad/stat CSVs and write a coverage report."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.player_data import validate_player_paths
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for optional player-data validation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--squads", default=None, help="Optional squad CSV.")
    parser.add_argument("--season-stats", default=None, help="Optional player season stats CSV.")
    parser.add_argument("--international-stats", default=None, help="Optional international player stats CSV.")
    parser.add_argument(
        "--fixtures",
        default=str(data_dir("processed", "fixture_prediction_input.csv")),
        help="Fixture CSV for World Cup team coverage checks.",
    )
    parser.add_argument(
        "--coverage-output",
        default=str(data_dir("processed", "data_coverage_report.csv")),
        help="Coverage report output CSV.",
    )
    parser.add_argument("--strict", action="store_true", help="Fail on blocking coverage gaps.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run optional player-data validation."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.validate_player_data")
        report = validate_player_paths(
            squads_path=args.squads,
            season_stats_path=args.season_stats,
            international_stats_path=args.international_stats,
            fixtures_path=args.fixtures,
            strict=args.strict,
        )
        write_csv_artifact(
            report,
            args.coverage_output,
            artifact_type="data_coverage_report",
            source_paths=[path for path in [args.squads, args.season_stats, args.international_stats, args.fixtures] if path],
            params={"strict": args.strict},
            overwrite=True,
        )
        blocking = int(report["blocking_for_report"].astype(bool).sum()) if not report.empty else 0
        print(f"wrote player coverage report to {Path(args.coverage_output).resolve()}")
        print(f"coverage rows: {len(report)}")
        print(f"blocking rows: {blocking}")
        logger.info("Wrote %s player coverage rows to %s", len(report), Path(args.coverage_output).resolve())

    run_script("wc26.validate_player_data", _run)


if __name__ == "__main__":
    main()
