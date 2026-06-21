"""Ingest historical international results into canonical interim format."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.international_results import load_international_results_csv
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir, project_root
from wc26.utils.script_runner import load_yaml_config, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for international results ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=str(config_dir("data_sources.yaml")),
        help="Path to the data source config YAML.",
    )
    parser.add_argument(
        "--team-aliases-config",
        default=str(config_dir("data_sources.yaml")),
        help="Config YAML containing the team_aliases mapping.",
    )
    parser.add_argument(
        "--input",
        default=None,
        help="Raw historical results.csv. Defaults to data/raw/international_results/results.csv.",
    )
    parser.add_argument(
        "--output",
        default=str(data_dir("interim", "matches_canonical.csv")),
        help="Output CSV for canonicalized matches.",
    )
    parser.add_argument("--start-date", default="2016-01-01", help="Earliest match date to keep by default.")
    parser.add_argument("--end-date", default=None, help="Optional latest match date to keep.")
    parser.add_argument(
        "--include-all-history",
        action="store_true",
        help="Keep all historical rows instead of applying --start-date.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run international results ingestion."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.ingest_international_results")
        cfg = load_yaml_config(args.config)
        alias_cfg = load_yaml_config(args.team_aliases_config)
        source_cfg = dict(cfg.get("international_results", {}))
        artifact_cfg = dict(cfg.get("artifacts", {}))
        source_name = str(source_cfg.get("source_name", "martj42_international_results"))
        default_input = project_root() / str(source_cfg.get("raw_dir", "data/raw/international_results")) / str(
            source_cfg.get("results_file", "results.csv")
        )
        input_path = Path(args.input) if args.input else default_input
        if not input_path.is_absolute():
            input_path = project_root() / input_path

        matches = load_international_results_csv(
            input_path,
            alias_map=dict(alias_cfg.get("team_aliases", {})),
            source=source_name,
            start_date=args.start_date,
            end_date=args.end_date,
            include_all_history=args.include_all_history,
        )

        out_path = Path(args.output)
        write_csv_artifact(
            matches,
            out_path,
            artifact_type="canonical_matches",
            source_paths=[input_path],
            config_path=args.config,
            params={
                "source": source_name,
                "start_date": args.start_date,
                "end_date": args.end_date,
                "include_all_history": args.include_all_history,
            },
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        logger.info("Wrote %s canonical matches to %s", len(matches), out_path.resolve())

    run_script("wc26.ingest_international_results", _run)


if __name__ == "__main__":
    main()
