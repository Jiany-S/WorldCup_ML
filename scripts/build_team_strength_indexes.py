"""Build experimental team-strength indexes from Sportmonks national-team features."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.team_strength_indexes import build_team_strength_indexes
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def build_report(indexes: pd.DataFrame) -> str:
    """Build a compact markdown report for team-strength indexes."""
    lines = [
        "# Team Strength Indexes",
        "",
        "Experimental only. These indexes do not replace `baseline_v2`.",
        "",
        f"- teams: `{len(indexes)}`",
        f"- median confidence: `{indexes['score_confidence'].median():.3f}`" if not indexes.empty else "- median confidence: `0.000`",
        f"- teams with xG unavailable: `{int(indexes['xg_coverage_rate'].fillna(0).le(0).sum())}`" if not indexes.empty else "- teams with xG unavailable: `0`",
        "",
    ]
    sections = [
        ("Top Attack Teams", "overall_attack_score", False),
        ("Top Defense Teams", "overall_defense_score", False),
        ("Top Pressure Teams", "pressure_score", False),
        ("Top Form Teams", "form_score", False),
        ("Most Balanced Teams", "overall_team_strength_score", False),
        ("Lowest-Confidence Teams", "score_confidence", True),
        ("Lowest Recency Confidence", "recency_confidence_score", True),
        ("Lowest Effective Form Samples", "form_effective_matches", True),
    ]
    for title, column, ascending in sections:
        lines.extend([f"## {title}", ""])
        if indexes.empty or column not in indexes.columns:
            lines.extend(["No rows.", ""])
            continue
        subset = indexes.sort_values(column, ascending=ascending).head(10)
        display_cols = [col for col in list(dict.fromkeys(["team_name", column, "matches_available", "score_confidence", "mean_match_age_days_weighted"])) if col in subset.columns]
        lines.append(_markdown_table(subset[display_cols]))
        lines.append("")
    lines.extend(
        [
            "## Method Notes",
            "",
            "- Robust z-scores use winsorized values to reduce outlier leverage.",
            "- Low-match and low-coverage teams are shrunk toward neutral.",
            "- xG contributes only through covered xG rows; finishing is `goals - xG` and shrunk when xG is missing.",
            "- Pressure is a separate index and is not summed into chance creation.",
            "- Rating/Elo is a prior score, not copied into attack, defense, or form.",
            "- Recency-weighted runs use effective sample size and weighted mean match age in `score_confidence`.",
            "",
        ]
    )
    return "\n".join(lines)


def _markdown_table(frame: pd.DataFrame) -> str:
    headers = list(frame.columns)
    rows = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for _, row in frame.iterrows():
        rows.append("| " + " | ".join(_fmt(row[col]) for col in headers) + " |")
    return "\n".join(rows)


def _fmt(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team-match-features", default=str(data_dir("processed", "sportmonks_national_team_match_features.csv")))
    parser.add_argument("--rolling-features", default=str(data_dir("processed", "sportmonks_national_team_rolling_features.csv")))
    parser.add_argument("--fixture-input", default=str(data_dir("processed", "fixture_prediction_input_sportmonks_national_enriched.csv")))
    parser.add_argument("--as-of-date", default="2026-06-10")
    parser.add_argument("--output", default=str(data_dir("processed", "team_strength_indexes.csv")))
    parser.add_argument("--report", default=str(ROOT / "reports" / "tables" / "team_strength_indexes.md"))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Build and write team-strength indexes."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        indexes = build_team_strength_indexes(
            args.team_match_features,
            args.rolling_features,
            fixture_input=args.fixture_input,
            as_of_date=args.as_of_date,
        )
        write_csv_artifact(
            indexes,
            args.output,
            artifact_type="team_strength_indexes",
            source_paths=[args.team_match_features, args.rolling_features, args.fixture_input],
            params={"as_of_date": args.as_of_date},
            overwrite=True,
        )
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(build_report(indexes), encoding="utf-8")
        # Requested alias with slightly different name.
        alias = ROOT / "reports" / "tables" / "team_strength_index_report.md"
        alias.write_text(build_report(indexes), encoding="utf-8")
        print(f"wrote team strength indexes to {Path(args.output).resolve()}")
        print(f"teams: {len(indexes)}")
        print(f"wrote report to {report_path.resolve()}")

    run_script("wc26.build_team_strength_indexes", _run)


if __name__ == "__main__":
    main()
