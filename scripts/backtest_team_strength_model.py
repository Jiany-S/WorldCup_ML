"""Time-based backtest for experimental team_strength_v1."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.features.team_strength_indexes import build_team_strength_indexes
from wc26.models.baseline import _poisson_pmf
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.regularized_team_strength import TeamStrengthModel
from wc26.models.sportmonks_enrichment import SportmonksEnrichedBaselineModel
from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script


def build_match_rows(team_match_features: str | Path) -> pd.DataFrame:
    """Convert fixture-team rows into one match row per fixture."""
    frame = pd.read_csv(team_match_features)
    if frame.empty:
        return pd.DataFrame()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    rows = []
    for fixture_id, group in frame.dropna(subset=["date"]).groupby("provider_fixture_id"):
        if len(group) < 2:
            continue
        home = group[group["home_away"].astype(str).eq("home")]
        away = group[group["home_away"].astype(str).eq("away")]
        if home.empty or away.empty:
            home = group.head(1)
            away = group.tail(1)
        h = home.iloc[0]
        a = away.iloc[0]
        if pd.isna(h.get("goals_for")) or pd.isna(a.get("goals_for")):
            continue
        rows.append(
            {
                "fixture_id": fixture_id,
                "date": h["date"],
                "team_a": h["team_name"],
                "team_b": a["team_name"],
                "team_a_id": h["team_id"],
                "team_b_id": a["team_id"],
                "goals_a": float(h["goals_for"]),
                "goals_b": float(a["goals_for"]),
                "neutral_site": False,
            }
        )
    return pd.DataFrame(rows)


def run_backtest(
    team_match_features: str | Path,
    rolling_features: str | Path,
    *,
    date_splits: list[str],
) -> pd.DataFrame:
    """Run time-split backtest and return metrics."""
    matches = build_match_rows(team_match_features)
    if matches.empty:
        return pd.DataFrame(columns=["model_variant", "split_date", "n_predictions", "log_loss", "brier_score"])
    metrics = []
    for split in date_splits:
        split_date = pd.to_datetime(split)
        train = matches[matches["date"] < split_date].copy()
        valid = matches[matches["date"] >= split_date].copy()
        if train.empty or valid.empty:
            continue
        train_for_model = train.copy()
        models = {
            "baseline_v2": FeatureAwareBaselineModel().fit(train_for_model),
            "sportmonks_enriched_v1": SportmonksEnrichedBaselineModel().fit(train_for_model),
        }
        with TemporaryDirectory() as tmp:
            index_path = Path(tmp) / "indexes.csv"
            indexes = build_team_strength_indexes(team_match_features, rolling_features, as_of_date=split)
            indexes.to_csv(index_path, index=False)
            models["team_strength_v1"] = TeamStrengthModel(index_path=index_path).fit(train_for_model)
            for variant, model in models.items():
                predictions = []
                for row in valid.itertuples(index=False):
                    context = pd.Series(
                        {
                            "team_a": row.team_a,
                            "team_b": row.team_b,
                            "sportmonks_team_a_id": row.team_a_id,
                            "sportmonks_team_b_id": row.team_b_id,
                            "neutral_site": False,
                        }
                    )
                    lambda_a, lambda_b = model.predict_score_rates(row.team_a, row.team_b, neutral_site=False, context=context)
                    probs = model.predict_match_outcome_probs(row.team_a, row.team_b, neutral_site=False, context=context)
                    predictions.append(
                        {
                            "actual_a": row.goals_a,
                            "actual_b": row.goals_b,
                            "lambda_a": lambda_a,
                            "lambda_b": lambda_b,
                            **probs,
                        }
                    )
                metrics.append(_metrics_frame(pd.DataFrame(predictions), variant, split))
    if not metrics:
        return pd.DataFrame(columns=["model_variant", "split_date", "n_predictions", "log_loss", "brier_score"])
    return pd.concat(metrics, ignore_index=True)


def _metrics_frame(predictions: pd.DataFrame, variant: str, split: str) -> pd.DataFrame:
    outcomes = np.where(
        predictions["actual_a"] > predictions["actual_b"],
        "team_a_win",
        np.where(predictions["actual_a"] == predictions["actual_b"], "draw", "team_b_win"),
    )
    probs = predictions[["team_a_win", "draw", "team_b_win"]].clip(1e-9, 1.0)
    outcome_index = pd.Series(outcomes).map({"team_a_win": 0, "draw": 1, "team_b_win": 2}).to_numpy()
    prob_array = probs.to_numpy()
    log_loss = -np.log(prob_array[np.arange(len(prob_array)), outcome_index]).mean()
    one_hot = np.zeros_like(prob_array)
    one_hot[np.arange(len(prob_array)), outcome_index] = 1.0
    brier = np.mean(np.sum((prob_array - one_hot) ** 2, axis=1))
    mae_goals = (
        (predictions["actual_a"] - predictions["lambda_a"]).abs()
        + (predictions["actual_b"] - predictions["lambda_b"]).abs()
    ).mean() / 2
    exact = (
        predictions["actual_a"].round().eq(predictions["lambda_a"].round())
        & predictions["actual_b"].round().eq(predictions["lambda_b"].round())
    ).mean()
    favorite_prob = probs[["team_a_win", "team_b_win"]].max(axis=1)
    favorite_won = np.where(
        predictions["team_a_win"] >= predictions["team_b_win"],
        outcomes == "team_a_win",
        outcomes == "team_b_win",
    )
    upset = (~favorite_won) & (favorite_prob >= 0.5)
    return pd.DataFrame(
        [
            {
                "model_variant": variant,
                "split_date": split,
                "n_predictions": len(predictions),
                "log_loss": round(float(log_loss), 6),
                "brier_score": round(float(brier), 6),
                "mean_absolute_goal_error": round(float(mae_goals), 6),
                "exact_score_accuracy": round(float(exact), 6),
                "favorite_win_rate": round(float(np.mean(favorite_won)), 6),
                "upset_rate": round(float(np.mean(upset)), 6),
            }
        ]
    )


def markdown_report(metrics: pd.DataFrame) -> str:
    """Build markdown report."""
    lines = ["# Team Strength Backtest", "", "Experimental time-split backtest. No replacement claim is made unless metrics support it.", ""]
    if metrics.empty:
        lines.append("No valid time-split rows were available.")
        return "\n".join(lines)
    summary = metrics.groupby("model_variant", as_index=False).agg(
        n_predictions=("n_predictions", "sum"),
        log_loss=("log_loss", "mean"),
        brier_score=("brier_score", "mean"),
        mean_absolute_goal_error=("mean_absolute_goal_error", "mean"),
    )
    lines.extend(["## Average Metrics", "", _markdown_table(summary), "", "## Split Metrics", "", _markdown_table(metrics), ""])
    best = summary.sort_values("log_loss").iloc[0]
    baseline = summary[summary["model_variant"].eq("baseline_v2")]
    if not baseline.empty:
        beats = float(best["log_loss"]) < float(baseline["log_loss"].iloc[0])
        lines.append(f"Best average log loss: `{best['model_variant']}`. Beats baseline_v2: `{beats}`.")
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
        return f"{value:.6f}"
    return str(value)


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team-match-features", default=str(data_dir("processed", "sportmonks_national_team_match_features.csv")))
    parser.add_argument("--rolling-features", default=str(data_dir("processed", "sportmonks_national_team_rolling_features.csv")))
    parser.add_argument("--date-splits", default="2024-01-01,2025-01-01,2026-01-01")
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "team_strength_backtest.md"))
    parser.add_argument("--metrics-output", default=str(data_dir("processed", "team_strength_backtest_metrics.csv")))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run team-strength backtest."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        splits = [item.strip() for item in args.date_splits.split(",") if item.strip()]
        metrics = run_backtest(args.team_match_features, args.rolling_features, date_splits=splits)
        write_csv_artifact(
            metrics,
            args.metrics_output,
            artifact_type="team_strength_backtest_metrics",
            source_paths=[args.team_match_features, args.rolling_features],
            params={"date_splits": splits},
            overwrite=True,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown_report(metrics), encoding="utf-8")
        print(f"wrote team-strength backtest to {output.resolve()}")
        print(f"metrics rows: {len(metrics)}")

    run_script("wc26.backtest_team_strength_model", _run)


if __name__ == "__main__":
    main()
