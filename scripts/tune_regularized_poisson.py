"""Tune RegularizedPoissonStrengthModel by rolling-origin validation."""

from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.evaluation.backtesting import leave_one_tournament_out_backtest, run_rolling_origin_backtest
from wc26.models.regularized_poisson import DEFAULT_COVARIATE_ALLOWLIST, RegularizedPoissonStrengthModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import load_csv_frame, run_script


COVARIATE_SETS: dict[str, list[str]] = {
    "ratings": ["rating_diff", "rating_rank_diff", "elo_rating_diff", "fifa_rank_diff", "fifa_points_diff"],
    "ratings_form": [
        "rating_diff",
        "rating_rank_diff",
        "elo_rating_diff",
        "fifa_rank_diff",
        "fifa_points_diff",
        "rolling_goals_for_diff",
        "rolling_goals_against_diff",
        "rolling_goal_diff",
    ],
    "all_safe": list(DEFAULT_COVARIATE_ALLOWLIST),
}


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", default=str(ROOT / "data" / "processed" / "match_features_rated.csv"))
    parser.add_argument("--cutoffs", default="2023-06-01,2024-06-01,2025-06-01")
    parser.add_argument("--team-regularization", default="4,8,12")
    parser.add_argument("--covariate-regularization", default="6,12,24")
    parser.add_argument("--covariate-sets", default="ratings,ratings_form,all_safe")
    parser.add_argument("--max-iter", type=int, default=200)
    parser.add_argument("--tournament-column", default="competition")
    parser.add_argument("--holdout-tournaments", default="")
    parser.add_argument("--output", default=str(ROOT / "data" / "processed" / "regularized_poisson_tuning_results.csv"))
    parser.add_argument("--report-output", default=str(ROOT / "reports" / "tables" / "regularized_poisson_tuning.md"))
    return parser


def tune(args: argparse.Namespace) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run parameter search and return summary/detail rows."""
    matches = load_csv_frame(args.matches, parse_dates=["date"])
    cutoffs = _split_csv(args.cutoffs)
    team_regs = [float(value) for value in _split_csv(args.team_regularization)]
    cov_regs = [float(value) for value in _split_csv(args.covariate_regularization)]
    cov_sets = _split_csv(args.covariate_sets)
    rows: list[dict[str, Any]] = []
    detail_frames: list[pd.DataFrame] = []
    for team_reg, cov_reg, cov_set_name in itertools.product(team_regs, cov_regs, cov_sets):
        covariates = COVARIATE_SETS[cov_set_name]
        params = {
            "team_regularization": team_reg,
            "covariate_regularization": cov_reg,
            "covariate_allowlist": covariates,
            "max_iter": args.max_iter,
        }
        result = run_rolling_origin_backtest(
            matches,
            lambda params=params: RegularizedPoissonStrengthModel(**params),
            cutoffs,
        )
        metrics = result["metrics"].copy()
        metrics["team_regularization"] = team_reg
        metrics["covariate_regularization"] = cov_reg
        metrics["covariate_set"] = cov_set_name
        detail_frames.append(metrics)
        combined = metrics[metrics["split"].astype(str).eq("combined")]
        score_row = combined.iloc[0] if not combined.empty else metrics.mean(numeric_only=True)
        rows.append(
            {
                "team_regularization": team_reg,
                "covariate_regularization": cov_reg,
                "covariate_set": cov_set_name,
                "n_splits": len(cutoffs),
                "n_predictions": int(score_row["n_predictions"]),
                "log_loss": float(score_row["log_loss"]),
                "brier_score": float(score_row["brier_score"]),
                "rps": float(score_row["rps"]),
            }
        )
    summary = pd.DataFrame(rows).sort_values(["log_loss", "brier_score", "rps"], ignore_index=True)
    details = pd.concat(detail_frames, ignore_index=True) if detail_frames else pd.DataFrame()
    holdouts = _run_holdouts(matches, args, summary.iloc[0].to_dict() if not summary.empty else {})
    if not holdouts.empty:
        details = pd.concat([details, holdouts], ignore_index=True)
    return summary, details


def write_report(summary: pd.DataFrame, details: pd.DataFrame, path: str | Path) -> None:
    """Write markdown tuning report."""
    report = Path(path)
    report.parent.mkdir(parents=True, exist_ok=True)
    best = summary.iloc[0].to_dict() if not summary.empty else {}
    lines = [
        "# Regularized Poisson Tuning",
        "",
        "Rolling-origin validation only. Future fixtures and bookmaker/betting/market/implied-odds fields are not used.",
        "",
        "## Best Parameters",
        "",
        _markdown_table(pd.DataFrame([best]) if best else pd.DataFrame()),
        "",
        "## Search Results",
        "",
        _markdown_table(summary, max_rows=40),
        "",
        "## Per-Split Details",
        "",
        _markdown_table(details, max_rows=80),
        "",
    ]
    report.write_text("\n".join(lines), encoding="utf-8")


def _run_holdouts(matches: pd.DataFrame, args: argparse.Namespace, best: dict[str, Any]) -> pd.DataFrame:
    tournaments = _split_csv(args.holdout_tournaments)
    if not tournaments or args.tournament_column not in matches.columns or not best:
        return pd.DataFrame()
    params = {
        "team_regularization": float(best["team_regularization"]),
        "covariate_regularization": float(best["covariate_regularization"]),
        "covariate_allowlist": COVARIATE_SETS[str(best["covariate_set"])],
        "max_iter": args.max_iter,
    }
    frames: list[pd.DataFrame] = []
    for tournament in tournaments:
        result = leave_one_tournament_out_backtest(
            matches,
            lambda params=params: RegularizedPoissonStrengthModel(**params),
            tournament,
            tournament_col=args.tournament_column,
        )
        frame = result["metrics"].copy()
        frame["validation_type"] = "tournament_holdout"
        frame["team_regularization"] = params["team_regularization"]
        frame["covariate_regularization"] = params["covariate_regularization"]
        frame["covariate_set"] = str(best["covariate_set"])
        frames.append(frame)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def _split_csv(value: str) -> list[str]:
    return [part.strip() for part in str(value).split(",") if part.strip()]


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.head(max_rows).to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        summary, details = tune(args)
        write_csv_artifact(summary, args.output, artifact_type="regularized_poisson_tuning_summary", source_paths=[args.matches])
        detail_output = str(Path(args.output).with_name(Path(args.output).stem + "_details.csv"))
        write_csv_artifact(details, detail_output, artifact_type="regularized_poisson_tuning_details", source_paths=[args.matches])
        write_report(summary, details, args.report_output)
        print(f"wrote tuning summary: {args.output}")
        print(f"wrote tuning details: {detail_output}")
        print(f"wrote tuning report: {args.report_output}")

    run_script("wc26.tune_regularized_poisson", _run)


if __name__ == "__main__":
    main()
