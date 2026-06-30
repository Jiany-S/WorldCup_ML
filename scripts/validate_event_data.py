"""Validate optional canonical event data and write coverage diagnostics."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.ingestion.events import validate_events_frame
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for event validation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", default=str(data_dir("interim", "events_canonical.csv")))
    parser.add_argument("--coverage-output", default=str(data_dir("processed", "event_coverage_report.csv")))
    parser.add_argument("--no-strict", action="store_true", help="Write report instead of failing on blocking rows.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run canonical event validation."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        events = load_csv_frame(
            args.events,
            dtype={
                "match_id": str,
                "date": str,
                "team": str,
                "opponent": str,
            },
        )
        report = validate_events_frame(events, path=args.events, strict=not args.no_strict)
        write_csv_artifact(
            report,
            args.coverage_output,
            artifact_type="event_coverage_report",
            source_paths=[args.events],
            params={"strict": not args.no_strict},
            overwrite=True,
        )
        blocking = int(report["blocking_for_report"].astype(bool).sum()) if not report.empty else 0
        print(f"wrote event coverage report to {Path(args.coverage_output).resolve()}")
        print(f"coverage rows: {len(report)}")
        print(f"blocking rows: {blocking}")

    run_script("wc26.validate_event_data", _run)


if __name__ == "__main__":
    main()
