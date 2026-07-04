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


def write_report(metrics: pd.DataFrame, summary: pd.DataFrame, path: Path, stage_dir: Path | None = None) -> None:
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
            lines.append(f"- best average log loss: `{_variant_label(best_log_loss)}`")
        valid_cal = summary.dropna(subset=["average_tournament_calibration"])
        if not valid_cal.empty:
            best_cal = valid_cal.sort_values("average_tournament_calibration", ascending=False).iloc[0]
            lines.append(f"- best tournament-stage calibration: `{_variant_label(best_cal)}`")
        lines.extend(_v2_decision_notes(summary))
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
        lines.extend(_actual_champion_section(complete))
        if stage_dir is not None:
            lines.extend(_watched_team_section(Path(stage_dir)))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def _variant_label(row: pd.Series) -> str:
    source = row.get("rating_prior_source")
    if source is not None and not pd.isna(source):
        return f"{row['model_variant']} ({source})"
    return str(row["model_variant"])


def _v2_decision_notes(summary: pd.DataFrame) -> list[str]:
    if summary.empty or "rating_prior_source" not in summary.columns:
        return []
    internal = summary[summary["rating_prior_source"].astype(str).eq("internal_rating")].copy()
    v2 = _summary_row(internal, "calibrated_ensemble_v2")
    regularized = _summary_row(internal, "regularized_wc_poisson_v1")
    v1 = _summary_row(internal, "calibrated_ensemble_v1")
    if v2 is None:
        return []
    lines = []
    if regularized is not None:
        lines.append(
            "- calibrated_ensemble_v2 beats regularized_wc_poisson_v1 on average log loss: "
            f"`{bool(v2['average_log_loss'] < regularized['average_log_loss'])}`"
        )
        lines.append(
            "- calibrated_ensemble_v2 beats regularized_wc_poisson_v1 on stage score: "
            f"`{bool(v2['average_tournament_calibration'] > regularized['average_tournament_calibration'])}`"
        )
    if v1 is not None:
        lines.append(
            "- calibrated_ensemble_v2 beats calibrated_ensemble_v1 on average log loss: "
            f"`{bool(v2['average_log_loss'] < v1['average_log_loss'])}`"
        )
    if regularized is not None:
        recommend = bool(
            v2["average_log_loss"] < regularized["average_log_loss"]
            and v2["average_tournament_calibration"] >= regularized["average_tournament_calibration"]
        )
        lines.append(f"- recommended as new 2026 main model from this replay alone: `{recommend}`")
    return lines


def _summary_row(summary: pd.DataFrame, model_variant: str) -> pd.Series | None:
    rows = summary[summary["model_variant"].astype(str).eq(model_variant)]
    if rows.empty:
        return None
    return rows.iloc[0]


def _actual_champion_section(complete: pd.DataFrame) -> list[str]:
    cols = [
        "year",
        "model_variant",
        "rating_prior_source",
        "actual_champion_probability",
        "actual_runner_up_reach_final_probability",
        "actual_semi_finalists_reach_semi_probability",
    ]
    frame = complete[[col for col in cols if col in complete.columns]].copy()
    if frame.empty:
        return []
    if "rating_prior_source" in frame.columns:
        frame = frame[frame["rating_prior_source"].astype(str).eq("internal_rating")]
    return ["## Actual Outcome Probabilities", "", frame.to_markdown(index=False), ""]


def _watched_team_section(stage_dir: Path) -> list[str]:
    rows = []
    for year, teams in {2018: ["France", "Belgium"], 2022: ["Argentina", "Belgium", "Morocco"]}.items():
        for model in ["baseline_v2", "calibrated_ensemble_v1", "calibrated_ensemble_v2", "regularized_wc_poisson_v1"]:
            path = stage_dir / f"{year}_{model}_internal_rating_stage_rates.csv"
            if not path.exists():
                continue
            stage = pd.read_csv(path)
            for team in teams:
                row = stage[stage["team"].astype(str).eq(team)]
                if row.empty:
                    continue
                rows.append(
                    {
                        "year": year,
                        "model_variant": model,
                        "team": team,
                        "reach_semi_final_rate": float(row["reach_semi_final_rate"].iloc[0]),
                        "reach_final_rate": float(row["reach_final_rate"].iloc[0]),
                        "champion_rate": float(row["champion_rate"].iloc[0]),
                    }
                )
    if not rows:
        return []
    frame = pd.DataFrame(rows)
    lines = ["## Watched Team Diagnostics", "", frame.to_markdown(index=False), ""]
    v2 = frame[frame["model_variant"].eq("calibrated_ensemble_v2")]
    if not v2.empty:
        belgium = v2[(v2["year"].eq(2022)) & (v2["team"].eq("Belgium"))]
        morocco = v2[(v2["year"].eq(2022)) & (v2["team"].eq("Morocco"))]
        if not belgium.empty:
            lines.append(f"- Belgium 2022 v2 champion rate: `{float(belgium['champion_rate'].iloc[0]):.4f}`; actual result was group exit.")
        if not morocco.empty:
            lines.append(f"- Morocco 2022 v2 semi-final rate: `{float(morocco['reach_semi_final_rate'].iloc[0]):.4f}`; actual result was semi-final.")
        lines.append("")
    return lines


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        metrics_path = Path(args.metrics)
        metrics = pd.read_csv(metrics_path) if metrics_path.exists() else pd.DataFrame()
        summary = compare_models(metrics)
        write_report(metrics, summary, Path(args.output), stage_dir=metrics_path.parent)
        print(f"wrote historical replay model comparison: {Path(args.output)}")

    run_script("wc26.compare_historical_replay_models", _run)


if __name__ == "__main__":
    main()
