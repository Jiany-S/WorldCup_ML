"""Ingest sample openfootball-style matches into canonical interim format."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.openfootball import load_openfootball_csv
from wc26.utils.io import read_yaml, write_csv
from wc26.utils.logging import get_logger
from wc26.utils.paths import config_dir, project_root


def main() -> None:
    """Run sample ingestion."""
    logger = get_logger("wc26.ingest")
    cfg = read_yaml(config_dir("data_sources.yaml"))
    src_cfg = cfg["openfootball"]

    src_path = project_root() / src_cfg["path"]
    matches = load_openfootball_csv(src_path)

    out_path = project_root() / "data" / "interim" / "matches_canonical.csv"
    write_csv(matches, out_path)
    logger.info("Wrote %s canonical matches to %s", len(matches), out_path)


if __name__ == "__main__":
    main()
