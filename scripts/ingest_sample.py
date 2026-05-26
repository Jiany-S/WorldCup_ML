"""Ingest sample openfootball-style matches into canonical interim format."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.openfootball import load_openfootball_csv
from wc26.utils.io import write_csv
from wc26.utils.logging import get_logger
from wc26.utils.paths import config_dir, project_root
from wc26.utils.script_runner import load_yaml_config, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for sample ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=str(config_dir("data_sources.yaml")),
        help="Path to the data source config YAML.",
    )
    parser.add_argument(
        "--input",
        default=None,
        help="Optional CSV override for the raw openfootball-style source.",
    )
    parser.add_argument(
        "--output",
        default=str(project_root() / "data" / "interim" / "matches_canonical.csv"),
        help="Output CSV for canonicalized matches.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run sample ingestion."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.ingest")
        cfg = load_yaml_config(args.config)
        src_cfg = cfg["openfootball"]

        src_path = Path(args.input) if args.input else project_root() / str(src_cfg["path"])
        matches = load_openfootball_csv(src_path)

        out_path = Path(args.output)
        write_csv(matches, out_path)
        logger.info("Wrote %s canonical matches to %s", len(matches), out_path.resolve())

    run_script("wc26.ingest", _run)


if __name__ == "__main__":
    main()
