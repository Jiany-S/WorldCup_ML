"""Build low-impact head-to-head features for World Cup fixtures."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.head_to_head import HeadToHeadConfig, build_head_to_head_features, merge_h2h_features
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def build_report(h2h: pd.DataFrame, *, max_log_adjustment: float) -> str:
    """Build H2H feature diagnostics report."""
    lines = [
        "# Head To Head Features",
        "",
        "Experimental low-impact fixture context only. H2H does not enter core team strength indexes.",
        "",
        f"- fixtures: `{len(h2h)}`",
        f"- active H2H signals: `{int(h2h['h2h_signal_used'].sum()) if not h2h.empty else 0}`",
        f"- max configured log adjustment: `{max_log_adjustment:.3f}`",
        f"- max observed absolute raw adjustment: `{h2h['h2h_log_adjustment_raw'].abs().max():.6f}`" if not h2h.empty else "- max observed absolute raw adjustment: `0.000000`",
        "",
    ]
    if h2h.empty:
        lines.append("No rows.")
        return "\n".join(lines)
    active = h2h[h2h["h2h_signal_used"].astype(bool)].copy()
    lines.extend(["## Active Signals", ""])
    if active.empty:
        lines.extend(["No active H2H signals met the effective-match threshold.", ""])
    else:
        lines.extend([
            _markdown_table(active.sort_values("h2h_log_adjustment_raw", key=lambda s: s.abs(), ascending=False).head(20)[[
                "fixture_id",
                "team_a",
                "team_b",
                "h2h_matches",
                "h2h_effective_matches",
                "h2h_log_adjustment_raw",
                "h2h_mean_age_days_weighted",
            ]]),
            "",
        ])
    lines.extend(["## No Recent Signal", ""])
    no_signal = h2h[~h2h["h2h_signal_used"].astype(bool)].head(20)
    lines.extend([_markdown_table(no_signal[["fixture_id", "team_a", "team_b", "h2h_matches", "h2h_effective_matches"]]), ""])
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
    parser.add_argument("--fixture-input", default=str(data_dir("processed", "fixture_prediction_input_sportmonks_national_enriched.csv")))
    parser.add_argument("--as-of-date", default="2026-06-10")
    parser.add_argument("--half-life-days", type=float, default=730)
    parser.add_argument("--max-age-days", type=float, default=1095)
    parser.add_argument("--min-effective-matches", type=float, default=2)
    parser.add_argument("--max-log-adjustment", type=float, default=0.035)
    parser.add_argument("--output", default=str(data_dir("processed", "head_to_head_features.csv")))
    parser.add_argument("--merged-output", default=str(data_dir("processed", "fixture_prediction_input_sportmonks_national_enriched_h2h.csv")))
    parser.add_argument("--report", default=str(ROOT / "reports" / "tables" / "head_to_head_features.md"))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write H2H features and a merged fixture input."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        cfg = HeadToHeadConfig(
            as_of_date=args.as_of_date,
            half_life_days=args.half_life_days,
            max_age_days=args.max_age_days,
            min_effective_matches=args.min_effective_matches,
            max_log_adjustment=args.max_log_adjustment,
        )
        h2h = build_head_to_head_features(args.team_match_features, args.fixture_input, config=cfg)
        write_csv_artifact(
            h2h,
            args.output,
            artifact_type="head_to_head_features",
            source_paths=[args.team_match_features, args.fixture_input],
            params=cfg.__dict__,
            overwrite=True,
        )
        fixtures = pd.read_csv(args.fixture_input)
        merged = merge_h2h_features(fixtures, h2h)
        write_csv_artifact(
            merged,
            args.merged_output,
            artifact_type="fixture_prediction_input_sportmonks_national_enriched_h2h",
            source_paths=[args.fixture_input, args.output],
            params=cfg.__dict__,
            overwrite=True,
        )
        report = Path(args.report)
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(build_report(h2h, max_log_adjustment=args.max_log_adjustment), encoding="utf-8")
        print(f"wrote H2H features to {Path(args.output).resolve()}")
        print(f"wrote H2H-enriched fixtures to {Path(args.merged_output).resolve()}")
        print(f"active H2H signals: {int(h2h['h2h_signal_used'].sum()) if not h2h.empty else 0}")

    run_script("wc26.build_head_to_head_features", _run)


if __name__ == "__main__":
    main()

