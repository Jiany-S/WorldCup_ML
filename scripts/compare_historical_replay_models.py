"""Compare historical World Cup replay models."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.utils.script_runner import run_script


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", default=str(ROOT / "data" / "processed" / "historical_replays" / "replay_metrics.csv"))
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "historical_replays" / "model_comparison.md"))
    return parser


def compare_models(metrics: pd.DataFrame) -> pd.DataFrame:
    """Aggregate replay metrics by model variant."""
    if metrics.empty:
        return pd.DataFrame()
    complete = metrics[metrics.get("status", pd.Series(dtype=str)).astype(str).eq("ok")].copy()
    if complete.empty:
        return pd.DataFrame(
            [
                {
                    "model_variant": model,
                    "replayed_world_cups": 0,
                    "average_log_loss": float("nan"),
                    "average_tournament_calibration": float("nan"),
                    "average_actual_champion_probability": float("nan"),
                    "average_overconfidence_score": float("nan"),
                    "squad_quality_columns_present": False,
                }
                for model in sorted(metrics["model_variant"].dropna().astype(str).unique())
            ]
        )
    metric_columns = [
        "match_log_loss",
        "average_probability_assigned_to_actual_stage",
        "actual_champion_probability",
        "actual_runner_up_reach_final_probability",
        "actual_semi_finalists_reach_semi_probability",
        "actual_quarter_finalists_reach_quarter_probability",
        "overconfidence_score",
    ]
    for column in metric_columns:
        if column not in complete.columns:
            complete[column] = pd.NA
    group_cols = ["model_variant"]
    if "rating_prior_source" in complete.columns:
        group_cols.append("rating_prior_source")
    summary = (
        complete.groupby(group_cols, as_index=False)
        .agg(
            replayed_world_cups=("year", "nunique"),
            average_log_loss=("match_log_loss", "mean"),
            average_tournament_calibration=("average_probability_assigned_to_actual_stage", "mean"),
            average_actual_champion_probability=("actual_champion_probability", "mean"),
            finalist_calibration=("actual_runner_up_reach_final_probability", "mean"),
            semi_finalist_calibration=("actual_semi_finalists_reach_semi_probability", "mean"),
            quarter_finalist_calibration=("actual_quarter_finalists_reach_quarter_probability", "mean"),
            average_overconfidence_score=("overconfidence_score", "mean"),
        )
        .sort_values(["average_log_loss", "average_tournament_calibration"], ascending=[True, False])
        .reset_index(drop=True)
    )
    summary["squad_quality_columns_present"] = complete.get("squad_quality_used", pd.Series([False] * len(complete))).astype(bool).any()
    return summary


def write_report(metrics: pd.DataFrame, summary: pd.DataFrame, path: Path) -> None:
    """Write markdown model comparison report."""
    complete = metrics[metrics.get("status", pd.Series(dtype=str)).astype(str).eq("ok")] if not metrics.empty else pd.DataFrame()
    lines = [
        "# Historical Replay Model Comparison",
        "",
        "Diagnostic only. No country-specific tuning, odds data, or future historical replay data were used.",
        "",
    ]
    if summary.empty:
        lines.extend(["No replay metrics were available.", ""])
    else:
        lines.extend(["## Summary", "", summary.to_markdown(index=False), ""])
        valid = summary.dropna(subset=["average_log_loss"])
        if not valid.empty:
            best_log_loss = valid.sort_values("average_log_loss").iloc[0]
            lines.append(f"- best average log loss: `{best_log_loss['model_variant']}`")
        valid_cal = summary.dropna(subset=["average_tournament_calibration"])
        if not valid_cal.empty:
            best_cal = valid_cal.sort_values("average_tournament_calibration", ascending=False).iloc[0]
            lines.append(f"- best tournament-stage calibration: `{best_cal['model_variant']}`")
        lines.append("")
    if complete.empty:
        skipped = metrics[["year", "model_variant", "status", "skip_reason"]].drop_duplicates() if not metrics.empty else pd.DataFrame()
        lines.extend(["## Skipped Replays", "", skipped.to_markdown(index=False) if not skipped.empty else "_No rows._", ""])
    else:
        cols = [
            "year",
            "model_variant",
            "match_log_loss",
            "actual_champion_probability",
            "actual_runner_up_reach_final_probability",
            "actual_semi_finalists_reach_semi_probability",
            "average_probability_assigned_to_actual_stage",
            "overconfidence_score",
        ]
        lines.extend(["## By World Cup", "", complete[[c for c in cols if c in complete.columns]].to_markdown(index=False), ""])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        metrics_path = Path(args.metrics)
        metrics = pd.read_csv(metrics_path) if metrics_path.exists() else pd.DataFrame()
        summary = compare_models(metrics)
        write_report(metrics, summary, Path(args.output))
        print(f"wrote historical replay model comparison: {Path(args.output)}")

    run_script("wc26.compare_historical_replay_models", _run)


if __name__ == "__main__":
    main()
