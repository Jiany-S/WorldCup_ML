"""Ingest sample openfootball-style matches into canonical interim format."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.openfootball import load_openfootball_csv
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, project_root
from wc26.utils.script_runner import load_yaml_config, run_script


def _openfootball_column_map(src_cfg: dict[str, Any]) -> dict[str, str]:
    if "column_map" in src_cfg:
        return dict(src_cfg["column_map"])
    return {
        str(src_cfg["date_column"]): "date",
        str(src_cfg["competition_column"]): "competition",
        str(src_cfg["home_team_column"]): "team_a",
        str(src_cfg["away_team_column"]): "team_b",
        str(src_cfg["home_goals_column"]): "goals_a",
        str(src_cfg["away_goals_column"]): "goals_b",
    }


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
        artifact_cfg = dict(cfg.get("artifacts", {}))

        src_path = Path(args.input) if args.input else project_root() / str(src_cfg["path"])
        matches = load_openfootball_csv(
            src_path,
            column_map=_openfootball_column_map(dict(src_cfg)),
            optional_column_map=dict(src_cfg.get("optional_column_map", {})),
            alias_map=dict(cfg.get("team_aliases", {})),
            source=str(src_cfg.get("source_name", "openfootball_csv")),
        )

        out_path = Path(args.output)
        write_csv_artifact(
            matches,
            out_path,
            artifact_type="canonical_matches",
            source_paths=[src_path],
            config_path=args.config,
            params={"source": src_cfg.get("source_name", "openfootball_csv")},
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        logger.info("Wrote %s canonical matches to %s", len(matches), out_path.resolve())

    run_script("wc26.ingest", _run)


if __name__ == "__main__":
    main()
