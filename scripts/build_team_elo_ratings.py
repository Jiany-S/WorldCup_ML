"""Build internal Elo-style team ratings from local international results."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.elo import build_elo_snapshots
from wc26.ingestion.international_results import load_international_results_csv
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir, project_root
from wc26.utils.script_runner import load_yaml_config, run_script


def _resolve_path(path: str | Path) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else project_root() / candidate


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for internal Elo rating generation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(config_dir("data_sources.yaml")))
    parser.add_argument("--matches", default=str(data_dir("raw", "international_results", "results.csv")))
    parser.add_argument("--output", default=str(data_dir("raw", "team_ratings.csv")))
    parser.add_argument("--start-date", default=None, help="Optional earliest match date used for Elo calculation.")
    parser.add_argument("--end-date", default=None, help="Optional latest match date used for Elo calculation.")
    parser.add_argument(
        "--output-start-date",
        default=None,
        help="Optional earliest snapshot date to write after warming ratings on earlier matches.",
    )
    parser.add_argument("--initial-rating", type=float, default=1500.0)
    parser.add_argument("--home-advantage", type=float, default=100.0)
    parser.add_argument("--snapshot-frequency", choices=("changes", "yearly"), default="changes")
    parser.add_argument(
        "--snapshot-dates",
        default=None,
        help="Optional CSV with snapshot_date and optional label columns. Overrides --snapshot-frequency output cadence.",
    )
    parser.add_argument("--source", default="elo", choices=("elo", "fifa", "manual"))
    parser.add_argument("--rating-type", default="elo_internal")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run internal Elo rating generation."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.build_team_elo_ratings")
        cfg = load_yaml_config(args.config)
        artifact_cfg = dict(cfg.get("artifacts", {}))
        source_cfg = dict(cfg.get("international_results", {}))
        matches_path = _resolve_path(args.matches)
        snapshot_path = _resolve_path(args.snapshot_dates) if args.snapshot_dates else None

        matches = load_international_results_csv(
            matches_path,
            alias_map=dict(cfg.get("team_aliases", {})),
            source=str(source_cfg.get("source_name", "martj42_international_results")),
            start_date=None,
            end_date=args.end_date,
            include_all_history=True,
        )
        if args.start_date:
            start = pd.to_datetime(args.start_date, errors="raise").date()
            matches = matches[pd.to_datetime(matches["date"], errors="coerce").dt.date >= start].copy()

        snapshot_dates = pd.read_csv(snapshot_path) if snapshot_path else None
        ratings = build_elo_snapshots(
            matches,
            initial_rating=args.initial_rating,
            home_advantage=args.home_advantage,
            output_start_date=args.output_start_date,
            snapshot_frequency=args.snapshot_frequency,
            snapshot_dates=snapshot_dates,
            source=args.source,
            rating_type=args.rating_type,
        )

        source_paths: list[Path] = [matches_path]
        if snapshot_path is not None:
            source_paths.append(snapshot_path)
        write_csv_artifact(
            ratings,
            args.output,
            artifact_type="team_ratings",
            source_paths=source_paths,
            config_path=args.config,
            params={
                "start_date": args.start_date,
                "end_date": args.end_date,
                "output_start_date": args.output_start_date,
                "initial_rating": args.initial_rating,
                "home_advantage": args.home_advantage,
                "snapshot_frequency": args.snapshot_frequency,
                "snapshot_dates": str(snapshot_path) if snapshot_path else None,
                "source": args.source,
                "rating_type": args.rating_type,
            },
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        teams = ratings["team"].nunique() if "team" in ratings.columns else 0
        date_min = ratings["date"].min() if "date" in ratings.columns and not ratings.empty else None
        date_max = ratings["date"].max() if "date" in ratings.columns and not ratings.empty else None
        logger.info(
            "Wrote %s internal Elo rating rows for %s teams to %s (%s to %s)",
            len(ratings),
            teams,
            Path(args.output).resolve(),
            date_min,
            date_max,
        )

    run_script("wc26.build_team_elo_ratings", _run)


if __name__ == "__main__":
    main()
