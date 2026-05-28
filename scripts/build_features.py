"""Build baseline match features from canonical interim data."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.match_features import build_match_features
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.logging import get_logger
from wc26.utils.parsing import parse_bool
from wc26.utils.paths import config_dir, data_dir
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for feature construction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        default=str(config_dir("features.yaml")),
        help="Path to the feature config YAML.",
    )
    parser.add_argument(
        "--input",
        default=str(data_dir("interim", "matches_canonical.csv")),
        help="Input CSV of canonical matches.",
    )
    parser.add_argument(
        "--output",
        default=str(data_dir("processed", "match_features.csv")),
        help="Output CSV for engineered match features.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run feature construction."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        logger = get_logger("wc26.features")
        cfg = load_yaml_config(args.config)
        artifact_cfg = dict(cfg.get("artifacts", {}))
        rolling_window = int(cfg["match_features"]["rolling_window_matches"])

        matches = load_csv_frame(args.input, parse_dates=["date"])
        features = build_match_features(matches, rolling_window=rolling_window)

        out_path = Path(args.output)
        write_csv_artifact(
            features,
            out_path,
            artifact_type="match_features",
            source_paths=[args.input],
            config_path=args.config,
            params={"rolling_window_matches": rolling_window},
            overwrite=parse_bool(artifact_cfg.get("overwrite", True)),
        )
        logger.info("Wrote %s feature rows to %s", len(features), out_path.resolve())

    run_script("wc26.features", _run)


if __name__ == "__main__":
    main()
