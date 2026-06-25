"""Build shot xG and rolling team event features from canonical events."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.xg import build_shots_with_xg, build_team_event_features
from wc26.ingestion.events import validate_events_frame
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import load_csv_frame, run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for xG/event features."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", default=str(data_dir("interim", "events_canonical.csv")))
    parser.add_argument("--shots-output", default=str(data_dir("interim", "shots_with_xg.csv")))
    parser.add_argument("--team-output", default=str(data_dir("processed", "team_event_features.csv")))
    parser.add_argument("--window-matches", type=int, default=5)
    parser.add_argument("--end-date", default="2026-06-10")
    return parser


def main(argv: list[str] | None = None) -> None:
    """Build optional xG and event-derived team features."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        events = load_csv_frame(args.events)
        validate_events_frame(events, path=args.events, strict=True)
        shots = build_shots_with_xg(events)
        team_features = build_team_event_features(
            events,
            shots,
            window_matches=args.window_matches,
            end_date=args.end_date,
        )
        params = {"window_matches": args.window_matches, "end_date": args.end_date}
        write_csv_artifact(
            shots,
            args.shots_output,
            artifact_type="shots_with_xg",
            source_paths=[args.events],
            params=params,
            overwrite=True,
        )
        write_csv_artifact(
            team_features,
            args.team_output,
            artifact_type="team_event_features",
            source_paths=[args.events, args.shots_output],
            params=params,
            overwrite=True,
        )
        print(f"wrote shots with xG to {Path(args.shots_output).resolve()}")
        print(f"wrote team event features to {Path(args.team_output).resolve()}")
        print(f"shot rows: {len(shots)}")
        print(f"team feature rows: {len(team_features)}")

    run_script("wc26.build_xg_features", _run)


if __name__ == "__main__":
    main()
