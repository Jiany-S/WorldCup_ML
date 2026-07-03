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
    "data_source",
    "as_of_date",
]

NUMERIC_COLUMNS = [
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

QUALITY_COLUMNS = [
    "squad_value",
    "average_player_value",
    "top5_league_players",
    "champions_league_players",
    "europa_league_players",
    "domestic_league_players",
    "minutes_weighted_club_strength",
]


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--input", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--report-output", default=str(ROOT / "reports" / "tables" / "historical_replays" / "squad_quality_coverage.md"))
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
    for col in NUMERIC_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce")
        out[f"{col}_z"] = _standardize(out[col])
    out["has_squad_value"] = out["squad_value"].notna()
    out["has_top5_league_players"] = out["top5_league_players"].notna()
    out["has_cl_players"] = out["champions_league_players"].notna()
    out["has_age_profile"] = out["average_age"].notna() | out["u23_players"].notna() | out["over30_players"].notna()
    coverage_cols = ["has_squad_value", "has_top5_league_players", "has_cl_players", "has_age_profile"]
    out["squad_quality_coverage_score"] = out[coverage_cols].mean(axis=1)
    z_cols = [f"{col}_z" for col in QUALITY_COLUMNS if f"{col}_z" in out.columns]
    out["squad_quality_score"] = out[z_cols].mean(axis=1, skipna=True) if z_cols else pd.NA
    write_csv_artifact(
        out,
        output_path,
        artifact_type="squad_quality_features",
        source_paths=[input_path],
        params={"year": year, "missing_columns": [col for col in SQUAD_COLUMNS if col not in frame.columns]},
    )
    return out


def write_squad_quality_coverage_report(frames: list[pd.DataFrame], path: str | Path) -> None:
    """Write coverage diagnostics for built squad-quality features."""
    report_path = Path(path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    if not frames:
        report_path.write_text("# Squad Quality Coverage\n\nNo squad-quality files were built.\n", encoding="utf-8")
        return
    data = pd.concat(frames, ignore_index=True)
    coverage = (
        data.groupby("year", as_index=False)
        .agg(
            teams=("team", "count"),
            has_squad_value_rate=("has_squad_value", "mean"),
            has_top5_league_players_rate=("has_top5_league_players", "mean"),
            has_cl_players_rate=("has_cl_players", "mean"),
            has_age_profile_rate=("has_age_profile", "mean"),
            avg_coverage_score=("squad_quality_coverage_score", "mean"),
        )
    )
    missing = data[data["squad_quality_coverage_score"].fillna(0.0) < 1.0][
        ["year", "team", "squad_quality_coverage_score"]
    ].sort_values(["year", "team"])
    biggest = data.dropna(subset=["squad_quality_score"]).sort_values("squad_quality_score", ascending=False)[
        ["year", "team", "squad_quality_score", "squad_quality_coverage_score"]
    ].head(20)
    lowest = data.dropna(subset=["squad_quality_score"]).sort_values("squad_quality_score")[
        ["year", "team", "squad_quality_score", "squad_quality_coverage_score"]
    ].head(20)
    lines = [
        "# Squad Quality Coverage",
        "",
        "Diagnostic only. These features come from manually supplied local CSVs and use no country-name hardcoding.",
        "",
        "## Coverage By Year",
        "",
        _markdown_table(coverage),
        "",
        "## Teams With Missing Squad-Quality Data",
        "",
        _markdown_table(missing, max_rows=80),
        "",
        "## Biggest Squad-Quality Scores",
        "",
        _markdown_table(biggest),
        "",
        "## Lowest Squad-Quality Scores",
        "",
        _markdown_table(lowest),
        "",
        "Warning: replay models lack squad-quality signal when these inputs are missing or not merged into `pre_tournament_features.csv`.",
        "",
    ]
    report_path.write_text("\n".join(lines), encoding="utf-8")


def _standardize(values: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce")
    std = numeric.std(skipna=True)
    if pd.isna(std) or std == 0:
        return pd.Series([0.0 if pd.notna(value) else pd.NA for value in numeric], index=numeric.index, dtype="Float64")
    return ((numeric - numeric.mean(skipna=True)) / std).astype("Float64")


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.head(max_rows).to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)
    input_path = Path(args.input) if args.input else ROOT / "data" / "external" / "squad_quality" / f"{args.year}_squad_quality.csv"
    output_path = Path(args.output) if args.output else ROOT / "data" / "processed" / f"squad_quality_features_{args.year}.csv"

    def _run() -> None:
        out = build_squad_quality_features(input_path, output_path, year=args.year)
        write_squad_quality_coverage_report([out], args.report_output)
        print(f"wrote squad quality features: {output_path}")
        print(f"wrote squad quality coverage report: {args.report_output}")
        print(f"rows: {len(out)}")

    run_script("wc26.build_squad_quality_features", _run)


if __name__ == "__main__":
    main()
