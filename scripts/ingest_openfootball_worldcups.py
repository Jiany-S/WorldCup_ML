"""Ingest local OpenFootball World Cup snapshots into normalized context rows."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.openfootball_worldcup import DEFAULT_TOURNAMENTS, load_openfootball_worldcup_snapshot
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir, project_root
from wc26.utils.script_runner import load_yaml_config, run_script


def _parse_tournaments(value: str | None) -> list[int]:
    if not value:
        return list(DEFAULT_TOURNAMENTS)
    return [int(part.strip()) for part in value.split(",") if part.strip()]


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for World Cup snapshot ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(config_dir("data_sources.yaml")))
    parser.add_argument(
        "--raw-dir",
        default=str(data_dir("raw", "openfootball_worldcup")),
        help="Directory containing OpenFootball World Cup CSV snapshots.",
    )
    parser.add_argument(
        "--output",
        default=str(data_dir("interim", "world_cup_matches.csv")),
        help="Output CSV for normalized historical World Cup matches.",
    )
    parser.add_argument(
        "--tournaments",
        default=None,
        help="Optional comma-separated tournament years, e.g. 2014,2018,2022.",
    )
    parser.add_argument("--allow-missing", action="store_true", help="Write an empty artifact if snapshots are missing.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run local World Cup snapshot ingestion."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.ingest_openfootball_worldcups")
        cfg = load_yaml_config(args.config)
        source_cfg = dict(cfg.get("openfootball_worldcup", {}))
        artifact_cfg = dict(cfg.get("artifacts", {}))
        source_name = str(source_cfg.get("source_name", "openfootball_worldcup"))
        tournaments = _parse_tournaments(args.tournaments)
        raw_dir = Path(args.raw_dir)
        if not raw_dir.is_absolute():
            raw_dir = project_root() / raw_dir

        matches = load_openfootball_worldcup_snapshot(
            raw_dir,
            tournaments=tournaments,
            allow_missing=args.allow_missing,
            alias_map=dict(cfg.get("team_aliases", {})),
            source=source_name,
        )
        write_csv_artifact(
            matches,
            args.output,
            artifact_type="world_cup_matches",
            source_paths=[raw_dir],
            config_path=args.config,
            params={"source": source_name, "tournaments": tournaments, "allow_missing": args.allow_missing},
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        logger.info("Wrote %s World Cup context rows to %s", len(matches), Path(args.output).resolve())

    run_script("wc26.ingest_openfootball_worldcups", _run)


if __name__ == "__main__":
    main()
