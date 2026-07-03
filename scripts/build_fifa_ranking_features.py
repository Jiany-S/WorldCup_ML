"""Build historical FIFA ranking feature files from manually supplied local CSVs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.schemas.team import canonical_team_id
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import run_script


REQUIRED_COLUMNS = ["team", "fifa_rank", "fifa_points", "ranking_date", "source", "notes"]
OUTPUT_COLUMNS = [
    "team",
    "fifa_rank",
    "fifa_points",
    "fifa_rank_z",
    "fifa_points_z",
    "fifa_rank_score",
    "fifa_points_score",
    "fifa_ranking_coverage_score",
    "ranking_date",
    "ranking_source",
]


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--rankings", default=None)
    parser.add_argument("--features", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--report", default=None)
    return parser


def build_fifa_ranking_features(
    rankings_path: str | Path,
    features_path: str | Path,
    output_path: str | Path,
    report_path: str | Path,
    *,
    year: int,
) -> pd.DataFrame:
    """Merge local FIFA ranking data onto historical pre-tournament teams."""
    features = pd.read_csv(features_path)
    if "team" not in features.columns:
        raise ValueError("pre_tournament_features must include `team`")
    rankings_file = Path(rankings_path)
    if not rankings_file.exists():
        out = _empty_output(features)
        _write_report(out, pd.DataFrame(), report_path, year=year, missing_file=True)
        write_csv_artifact(out, output_path, artifact_type="fifa_ranking_features", source_paths=[features_path], params={"year": year, "missing_rankings": True})
        return out

    rankings = pd.read_csv(rankings_file)
    missing = [col for col in REQUIRED_COLUMNS if col not in rankings.columns]
    if missing:
        raise ValueError(f"FIFA ranking file missing required columns: {missing}")
    rankings = rankings.copy()
    rankings["_team_key"] = rankings["team"].map(canonical_team_id)
    features_work = features[["team"]].copy()
    features_work["_team_key"] = features_work["team"].map(canonical_team_id)
    duplicates = rankings[rankings["_team_key"].duplicated(keep=False)].copy()
    if not duplicates.empty:
        raise ValueError(f"FIFA ranking file has duplicate normalized teams: {sorted(duplicates['team'].astype(str).tolist())}")
    merged = features_work.merge(rankings, on="_team_key", how="left", suffixes=("", "_ranking"))
    out = pd.DataFrame(
        {
            "team": merged["team"],
            "fifa_rank": pd.to_numeric(merged.get("fifa_rank"), errors="coerce"),
            "fifa_points": pd.to_numeric(merged.get("fifa_points"), errors="coerce"),
            "ranking_date": merged.get("ranking_date"),
            "ranking_source": merged.get("source"),
        }
    )
    if out["fifa_rank"].notna().any() and (out["fifa_rank"].dropna() <= 0).any():
        raise ValueError("fifa_rank must be positive")
    out["fifa_rank_z"] = _z(out["fifa_rank"])
    out["fifa_points_z"] = _z(out["fifa_points"])
    out["fifa_rank_score"] = -out["fifa_rank_z"]
    out["fifa_points_score"] = out["fifa_points_z"]
    out["fifa_ranking_coverage_score"] = out[["fifa_rank", "fifa_points"]].notna().mean(axis=1)
    out = out[OUTPUT_COLUMNS]
    _write_report(out, rankings, report_path, year=year, missing_file=False)
    write_csv_artifact(
        out,
        output_path,
        artifact_type="fifa_ranking_features",
        source_paths=[rankings_path, features_path],
        params={"year": year},
    )
    return out


def _empty_output(features: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame({"team": features["team"]})
    for col in OUTPUT_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    out["fifa_ranking_coverage_score"] = 0.0
    return out[OUTPUT_COLUMNS]


def _z(values: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce")
    std = numeric.std(skipna=True)
    if pd.isna(std) or std == 0:
        return pd.Series([0.0 if pd.notna(value) else pd.NA for value in numeric], index=numeric.index, dtype="Float64")
    return ((numeric - numeric.mean(skipna=True)) / std).astype("Float64")


def _write_report(out: pd.DataFrame, rankings: pd.DataFrame, path: str | Path, *, year: int, missing_file: bool) -> None:
    report = Path(path)
    report.parent.mkdir(parents=True, exist_ok=True)
    missing_rank = out[out["fifa_rank"].isna()][["team"]]
    missing_points = out[out["fifa_points"].isna()][["team"]]
    top = out.dropna(subset=["fifa_rank"]).sort_values("fifa_rank").head(10)[["team", "fifa_rank", "fifa_points"]]
    bottom = out.dropna(subset=["fifa_rank"]).sort_values("fifa_rank", ascending=False).head(10)[["team", "fifa_rank", "fifa_points"]]
    lines = [
        f"# FIFA Ranking Coverage {year}",
        "",
        "Manual local FIFA ranking source only. No scraping was performed.",
        "",
        f"- rankings file missing: `{missing_file}`",
        f"- teams: `{len(out)}`",
        f"- rank coverage: `{out['fifa_rank'].notna().mean() if len(out) else 0:.3f}`",
        f"- points coverage: `{out['fifa_points'].notna().mean() if len(out) else 0:.3f}`",
        f"- duplicate source teams: `{int(rankings['team'].duplicated().sum()) if not rankings.empty and 'team' in rankings.columns else 0}`",
        "",
        "## Teams Missing FIFA Rank",
        "",
        _markdown_table(missing_rank, max_rows=80),
        "",
        "## Teams Missing FIFA Points",
        "",
        _markdown_table(missing_points, max_rows=80),
        "",
        "## Top 10 By FIFA Rank",
        "",
        _markdown_table(top),
        "",
        "## Bottom 10 By FIFA Rank",
        "",
        _markdown_table(bottom),
        "",
    ]
    report.write_text("\n".join(lines), encoding="utf-8")


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.head(max_rows).to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)
    rankings = Path(args.rankings) if args.rankings else ROOT / "data" / "external" / "fifa_rankings" / f"fifa_rankings_{args.year}_pre_wc.csv"
    features = Path(args.features) if args.features else ROOT / "data" / "historical" / "world_cups" / str(args.year) / "pre_tournament_features.csv"
    output = Path(args.output) if args.output else ROOT / "data" / "processed" / "historical_replays" / f"fifa_ranking_features_{args.year}.csv"
    report = Path(args.report) if args.report else ROOT / "reports" / "tables" / "historical_replays" / f"fifa_ranking_coverage_{args.year}.md"

    def _run() -> None:
        out = build_fifa_ranking_features(rankings, features, output, report, year=args.year)
        print(f"wrote FIFA ranking features: {output}")
        print(f"rows: {len(out)}")

    run_script("wc26.build_fifa_ranking_features", _run)


if __name__ == "__main__":
    main()
