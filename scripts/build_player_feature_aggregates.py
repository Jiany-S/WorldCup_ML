"""Build optional team-level player feature aggregates from local CSV files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.player_data import build_player_feature_aggregates, validate_player_frames, validate_player_paths
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for player aggregate construction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--squads", default=str(data_dir("raw", "squads", "worldcup_2026_squads.csv")))
    parser.add_argument("--season-stats", default=str(data_dir("interim", "player_season_stats.csv")))
    parser.add_argument("--international-stats", default=str(data_dir("interim", "player_international_stats.csv")))
    parser.add_argument("--output", default=str(data_dir("processed", "player_feature_aggregates.csv")))
    parser.add_argument("--coverage-output", default=str(data_dir("processed", "data_coverage_report.csv")))
    parser.add_argument("--as-of-date", default=None)
    parser.add_argument("--strict", action="store_true")
    return parser


def _path_exists(path: str) -> bool:
    return Path(path).exists()


def main(argv: list[str] | None = None) -> None:
    """Run player feature aggregate construction."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.build_player_feature_aggregates")
        missing = [path for path in [args.squads, args.season_stats] if not _path_exists(path)]
        if missing:
            report = validate_player_paths(
                squads_path=args.squads,
                season_stats_path=args.season_stats,
                international_stats_path=args.international_stats if _path_exists(args.international_stats) else None,
                strict=args.strict,
            )
            write_csv_artifact(
                report,
                args.coverage_output,
                artifact_type="data_coverage_report",
                source_paths=[args.squads, args.season_stats],
                params={"strict": args.strict, "missing_inputs": missing},
                overwrite=True,
            )
            if args.strict:
                raise FileNotFoundError(f"Missing required player aggregate inputs: {missing}")
            print(f"player aggregate inputs missing; wrote coverage report to {Path(args.coverage_output).resolve()}")
            return

        squads = pd.read_csv(args.squads)
        season_stats = pd.read_csv(args.season_stats)
        international_stats = pd.read_csv(args.international_stats) if _path_exists(args.international_stats) else None
        report = validate_player_frames(
            squads=squads,
            season_stats=season_stats,
            international_stats=international_stats,
            strict=args.strict,
        )
        aggregates = build_player_feature_aggregates(
            squads,
            season_stats,
            international_stats,
            as_of_date=args.as_of_date,
        )
        write_csv_artifact(
            aggregates,
            args.output,
            artifact_type="player_feature_aggregates",
            source_paths=[args.squads, args.season_stats, args.international_stats],
            params={"as_of_date": args.as_of_date, "strict": args.strict},
            overwrite=True,
        )
        write_csv_artifact(
            report,
            args.coverage_output,
            artifact_type="data_coverage_report",
            source_paths=[args.squads, args.season_stats, args.international_stats],
            params={"strict": args.strict},
            overwrite=True,
        )
        print(f"wrote player aggregates to {Path(args.output).resolve()}")
        print(f"wrote coverage report to {Path(args.coverage_output).resolve()}")
        logger.info("Wrote %s player aggregate rows to %s", len(aggregates), Path(args.output).resolve())

    run_script("wc26.build_player_feature_aggregates", _run)


if __name__ == "__main__":
    main()
