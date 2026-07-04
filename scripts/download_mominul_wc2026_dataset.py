"""Download allowlisted Mominul World Cup 2026 dataset CSVs."""

from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.utils.script_runner import run_script


BASE_URL = "https://raw.githubusercontent.com/mominullptr/FIFA-World-Cup-2026-Dataset/main"
ALLOWLIST = ("teams.csv", "squads_and_players.csv", "venues.csv")


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(ROOT / "data" / "external" / "mominul_wc2026"))
    parser.add_argument("--base-url", default=BASE_URL)
    parser.add_argument("--overwrite", action="store_true")
    return parser


def download_allowlisted_files(output_dir: str | Path, *, base_url: str = BASE_URL, overwrite: bool = False) -> list[Path]:
    """Download only pre-tournament-safe CSVs."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name in ALLOWLIST:
        path = target / name
        if path.exists() and not overwrite:
            written.append(path)
            continue
        url = f"{base_url.rstrip('/')}/{name}"
        urllib.request.urlretrieve(url, path)
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        written = download_allowlisted_files(args.output_dir, base_url=args.base_url, overwrite=args.overwrite)
        for path in written:
            print(f"available: {path}")

    run_script("wc26.download_mominul_wc2026_dataset", _run)


if __name__ == "__main__":
    main()
