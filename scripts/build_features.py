"""Build baseline match features from canonical interim data."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.match_features import build_match_features
from wc26.utils.io import read_yaml, write_csv
from wc26.utils.logging import get_logger
from wc26.utils.paths import config_dir, data_dir


def main() -> None:
    """Run feature construction."""
    logger = get_logger("wc26.features")
    cfg = read_yaml(config_dir("features.yaml"))
    rolling_window = int(cfg["match_features"]["rolling_window_matches"])

    in_path = data_dir("interim", "matches_canonical.csv")
    matches = pd.read_csv(in_path, parse_dates=["date"])
    features = build_match_features(matches, rolling_window=rolling_window)

    out_path = data_dir("processed", "match_features.csv")
    write_csv(features, out_path)
    logger.info("Wrote %s feature rows to %s", len(features), out_path)


if __name__ == "__main__":
    main()
