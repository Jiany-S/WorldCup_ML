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
        "--input",
        default=str(data_dir("raw", "international_results.csv")),
        help="Raw historical international results CSV.",
    )
    parser.add_argument(
        "--output",
        default=str(data_dir("interim", "matches_canonical.csv")),
        help="Output CSV for canonicalized matches.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run international results ingestion."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.ingest_international_results")
        cfg = load_yaml_config(args.config)
        source_cfg = dict(cfg.get("international_results", {}))
        artifact_cfg = dict(cfg.get("artifacts", {}))
        source_name = str(source_cfg.get("source_name", "international_results_csv"))
        input_path = Path(args.input)
        if not input_path.is_absolute():
            input_path = project_root() / input_path

        matches = load_international_results_csv(
            input_path,
            alias_map=dict(cfg.get("team_aliases", {})),
            source=source_name,
        )

        out_path = Path(args.output)
        write_csv_artifact(
            matches,
            out_path,
            artifact_type="canonical_matches",
            source_paths=[input_path],
            config_path=args.config,
            params={"source": source_name},
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        logger.info("Wrote %s canonical matches to %s", len(matches), out_path.resolve())

    run_script("wc26.ingest_international_results", _run)


if __name__ == "__main__":
    main()
