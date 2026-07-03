"""Build local squad-quality feature files for historical replay covariates."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import run_script


SQUAD_COLUMNS = [
    "team",
    "squad_value",
    "average_player_value",
    "top5_league_players",
    "champions_league_players",
    "europa_league_players",
    "domestic_league_players",
    "average_age",
    "u23_players",
    "over30_players",
    "minutes_weighted_club_strength",
]


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--input", default=None)
    parser.add_argument("--output", default=None)
    return parser


def build_squad_quality_features(input_path: str | Path, output_path: str | Path, *, year: int) -> pd.DataFrame:
    """Normalize a local squad-quality CSV without hardcoded team adjustments."""
    frame = pd.read_csv(input_path)
    if "team" not in frame.columns:
        raise ValueError("Squad-quality input must include `team`")
    out = frame.copy()
    for col in SQUAD_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    out = out[SQUAD_COLUMNS].copy()
    out.insert(0, "year", int(year))
    for col in SQUAD_COLUMNS:
        if col == "team":
            continue
        out[col] = pd.to_numeric(out[col], errors="coerce")
    write_csv_artifact(
        out,
        output_path,
        artifact_type="squad_quality_features",
        source_paths=[input_path],
        params={"year": year},
    )
    return out


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)
    input_path = Path(args.input) if args.input else ROOT / "data" / "external" / "squad_quality" / f"{args.year}_squad_quality.csv"
    output_path = Path(args.output) if args.output else ROOT / "data" / "processed" / f"squad_quality_features_{args.year}.csv"

    def _run() -> None:
        out = build_squad_quality_features(input_path, output_path, year=args.year)
        print(f"wrote squad quality features: {output_path}")
        print(f"rows: {len(out)}")

    run_script("wc26.build_squad_quality_features", _run)


if __name__ == "__main__":
    main()
