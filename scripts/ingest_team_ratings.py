"""Ingest local team ratings/rankings into canonical interim format."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.ratings import load_team_ratings_csv
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir, project_root
from wc26.utils.script_runner import load_yaml_config, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for team ratings ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(config_dir("data_sources.yaml")))
    parser.add_argument("--input", default=str(data_dir("raw", "team_ratings.csv")))
    parser.add_argument("--output", default=str(data_dir("interim", "team_ratings_canonical.csv")))
    parser.add_argument("--as-of-date", default=None, help="Optional cutoff date; keeps latest row per team at/before it.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run team ratings ingestion."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.ingest_team_ratings")
        cfg = load_yaml_config(args.config)
        ratings_cfg = dict(cfg.get("ratings", {}))
        artifact_cfg = dict(cfg.get("artifacts", {}))
        column_map = dict(ratings_cfg.get("column_map", {}))
        input_path = Path(args.input)
        if not input_path.is_absolute():
            input_path = project_root() / input_path

        ratings = load_team_ratings_csv(
            input_path,
            column_map=column_map,
            alias_map=dict(cfg.get("team_aliases", {})),
            as_of_date=args.as_of_date,
        )
        write_csv_artifact(
            ratings,
            args.output,
            artifact_type="team_ratings_canonical",
            source_paths=[input_path],
            config_path=args.config,
            params={"as_of_date": args.as_of_date},
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        logger.info("Wrote %s canonical team rating rows to %s", len(ratings), Path(args.output).resolve())

    run_script("wc26.ingest_team_ratings", _run)


if __name__ == "__main__":
    main()
