"""Check whether Sportmonks-derived artifacts are ready for prediction experiments."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.io import ensure_parent_dir
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser for Sportmonks feature-readiness checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readiness", default=str(data_dir("processed", "sportmonks_feature_readiness.csv")))
    parser.add_argument("--team-match-coverage", default=str(data_dir("processed", "sportmonks_team_match_feature_coverage.csv")))
    parser.add_argument("--rolling-features", default=str(data_dir("processed", "sportmonks_team_rolling_features.csv")))
    parser.add_argument("--min-fixture-coverage", type=float, default=0.20)
    parser.add_argument("--min-team-coverage", type=float, default=0.20)
    parser.add_argument("--allow-fixtures-only", action="store_true")
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "sportmonks_feature_readiness.md"))
    return parser


def evaluate_readiness(
    readiness_path: str | Path,
    team_match_coverage_path: str | Path,
    rolling_features_path: str | Path,
    *,
    min_fixture_coverage: float = 0.20,
    min_team_coverage: float = 0.20,
    allow_fixtures_only: bool = False,
) -> tuple[dict[str, object], str]:
    """Evaluate Sportmonks feature readiness and return summary plus markdown."""
    readiness = _read_required_csv(readiness_path)
    team_cov = _read_required_csv(team_match_coverage_path)
    rolling = _read_required_csv(rolling_features_path)

    fixture_row = _row(readiness, "feature_family", "fixtures_and_scores")
    fixture_coverage = float(fixture_row.get("fixture_coverage_rate", 0.0)) if fixture_row else 0.0
    predictive_families = readiness[
        readiness["feature_family"].isin(["team_match_statistics", "lineups_and_minutes", "team_xg", "pressure"])
    ].copy()
    usable_predictive = predictive_families[predictive_families.get("usable_for_modeling", False).astype(bool)]
    team_coverage_ok = (
        pd.to_numeric(predictive_families.get("team_coverage_rate", 0.0), errors="coerce").fillna(0.0) >= min_team_coverage
    ).any()
    fixture_coverage_ok = fixture_coverage >= min_fixture_coverage
    rolling_rows = int(len(rolling))
    rolling_with_prior = int((pd.to_numeric(rolling.get("prior_matches", 0), errors="coerce").fillna(0) > 0).sum())
    fixtures_only = bool(fixture_coverage > 0 and usable_predictive.empty)
    pass_gate = bool(fixture_coverage_ok and (team_coverage_ok or (fixtures_only and allow_fixtures_only)))
    status = "pass" if pass_gate else "warn"
    if fixtures_only and allow_fixtures_only:
        status = "pass_low_value"
    if rolling_rows == 0:
        status = "warn"
        pass_gate = False

    summary = {
        "status": status,
        "pass_gate": pass_gate,
        "fixture_coverage": fixture_coverage,
        "rolling_rows": rolling_rows,
        "rolling_rows_with_prior": rolling_with_prior,
        "usable_predictive_families": sorted(usable_predictive["feature_family"].astype(str).tolist()),
        "fixtures_only": fixtures_only,
    }
    return summary, _markdown(summary, readiness, team_cov)


def _read_required_csv(path: str | Path) -> pd.DataFrame:
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing required Sportmonks readiness artifact: {csv_path}")
    return pd.read_csv(csv_path)


def _row(frame: pd.DataFrame, column: str, value: str) -> dict[str, object]:
    if column not in frame.columns:
        return {}
    rows = frame[frame[column].astype(str).eq(value)]
    return rows.iloc[0].to_dict() if not rows.empty else {}


def _markdown(summary: dict[str, object], readiness: pd.DataFrame, team_cov: pd.DataFrame) -> str:
    lines = [
        "# Sportmonks Feature Readiness",
        "",
        f"- status: `{summary['status']}`",
        f"- pass gate: `{summary['pass_gate']}`",
        f"- fixture coverage: `{float(summary['fixture_coverage']):.4f}`",
        f"- rolling rows: `{summary['rolling_rows']}`",
        f"- rolling rows with prior matches: `{summary['rolling_rows_with_prior']}`",
        f"- usable predictive families: `{', '.join(summary['usable_predictive_families']) or 'none'}`",
        "",
        "This gate is diagnostic. Low coverage should not fail the repo, but it means Sportmonks should not materially affect predictions yet.",
        "",
        "## Feature Readiness",
        "",
        _markdown_table(readiness),
        "",
        "## Team-Match Coverage",
        "",
        _markdown_table(team_cov),
        "",
    ]
    if summary["fixtures_only"]:
        lines.append("Warning: only fixture-level Sportmonks coverage is usable; this is low-value for predictions.")
    if not summary["usable_predictive_families"]:
        lines.append("Warning: statistics/xG/lineups/pressure are all missing or not usable enough to affect predictions.")
    return "\n".join(lines)


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    columns = [str(col) for col in frame.columns]
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for _, row in frame.iterrows():
        lines.append("| " + " | ".join(str(row[col]) for col in frame.columns) + " |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    """Write a Sportmonks feature-readiness markdown report."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        summary, markdown = evaluate_readiness(
            args.readiness,
            args.team_match_coverage,
            args.rolling_features,
            min_fixture_coverage=args.min_fixture_coverage,
            min_team_coverage=args.min_team_coverage,
            allow_fixtures_only=args.allow_fixtures_only,
        )
        ensure_parent_dir(args.output)
        Path(args.output).write_text(markdown, encoding="utf-8")
        print(f"wrote Sportmonks feature-readiness report to {Path(args.output).resolve()}")
        print(f"status: {summary['status']}")
        print(f"pass_gate: {summary['pass_gate']}")

    run_script("wc26.check_sportmonks_feature_readiness", _run)


if __name__ == "__main__":
    main()
