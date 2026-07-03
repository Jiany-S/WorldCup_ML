"""Time-based backtest for experimental team_strength_v1."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.features.team_strength_indexes import build_team_strength_indexes
from scripts.build_sportmonks_rolling_features import build_rolling_features
from wc26.models.baseline import _poisson_pmf
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.calibrated_ensemble import CalibratedEnsembleModel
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
    metrics, _, _, _ = run_backtest_details(team_match_features, rolling_features, date_splits=date_splits)
    return metrics


def run_backtest_details(
    team_match_features: str | Path,
    rolling_features: str | Path,
    *,
    date_splits: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Run time-split backtest and return metrics, diagnostics, coefficients, and prediction rows."""
    matches = build_match_rows(team_match_features)
    raw = pd.read_csv(team_match_features)
    raw["date"] = pd.to_datetime(raw["date"], errors="coerce")
    fixture_count = int(raw["provider_fixture_id"].nunique(dropna=True)) if "provider_fixture_id" in raw else 0
    both_team_count = int(raw.groupby("provider_fixture_id").size().ge(2).sum()) if "provider_fixture_id" in raw else 0
    diagnostics_rows: list[dict[str, object]] = []
    if matches.empty:
        diagnostics = pd.DataFrame(
            [
                {
                    "split_date": "all",
                    "team_match_rows_read": len(raw),
                    "fixtures_read": fixture_count,
                    "fixtures_with_both_teams": both_team_count,
                    "fixtures_with_score_available": 0,
                    "fixtures_dropped_missing_score": fixture_count,
                    "scored_date_min": "",
                    "scored_date_max": "",
                    "train_rows": 0,
                    "validation_rows": 0,
                    "notes": "No scored fixtures available; goals_for/goals_against missing.",
                }
            ]
        )
        return _empty_metrics(), diagnostics, _empty_coefficients(), _empty_predictions()
    metrics = []
    coefficients = []
    prediction_frames = []
    for split in date_splits:
        split_date = pd.to_datetime(split)
        train = matches[matches["date"] < split_date].copy()
        valid = matches[matches["date"] >= split_date].copy()
        diagnostics_rows.append(
            {
                "split_date": split,
                "team_match_rows_read": len(raw),
                "fixtures_read": fixture_count,
                "fixtures_with_both_teams": both_team_count,
                "fixtures_with_score_available": int(matches["fixture_id"].nunique()),
                "fixtures_dropped_missing_score": max(fixture_count - int(matches["fixture_id"].nunique()), 0),
                "scored_date_min": matches["date"].min().date().isoformat(),
                "scored_date_max": matches["date"].max().date().isoformat(),
                "train_rows": len(train),
                "validation_rows": len(valid),
                "notes": "ok" if len(train) and len(valid) else "split skipped because train or validation is empty",
            }
        )
        if train.empty or valid.empty:
            continue
        train_for_model = train.copy()
        models = {
            "baseline_v2": FeatureAwareBaselineModel().fit(train_for_model),
            "sportmonks_enriched_v1": SportmonksEnrichedBaselineModel().fit(train_for_model),
        }
        with TemporaryDirectory() as tmp:
            train_path = Path(tmp) / "train_team_match.csv"
            rolling_path = Path(tmp) / "rolling.csv"
            index_path = Path(tmp) / "indexes.csv"
            _team_match_subset(raw, split_date).to_csv(train_path, index=False)
            build_rolling_features(train_path, window_matches=5, as_of_date=split).to_csv(rolling_path, index=False)
            indexes = build_team_strength_indexes(train_path, rolling_path, as_of_date=split)
            indexes.to_csv(index_path, index=False)
            models["team_strength_v1_fixed"] = TeamStrengthModel(index_path=index_path).fit(train_for_model)
            learned = TeamStrengthModel(index_path=index_path, fit_coefficients=True).fit(train_for_model)
            models["team_strength_v1_learned"] = learned
            models["calibrated_ensemble_v1"] = CalibratedEnsembleModel(
                team_strength_model=TeamStrengthModel(index_path=index_path),
                baseline_weight=0.65,
                team_strength_weight=0.35,
                edge_shrinkage=0.85,
                max_log_edge=0.30,
            ).fit(train_for_model)
            coefficients.append(_coefficients_frame(learned, split))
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
                            "fixture_id": row.fixture_id,
                            "date": row.date,
                            "team_a": row.team_a,
                            "team_b": row.team_b,
                            "team_a_id": row.team_a_id,
                            "team_b_id": row.team_b_id,
                            "actual_a": row.goals_a,
                            "actual_b": row.goals_b,
                            "lambda_a": lambda_a,
                            "lambda_b": lambda_b,
                            **probs,
                        }
                    )
                prediction_frame = _prediction_frame(pd.DataFrame(predictions), variant, split)
                prediction_frames.append(prediction_frame)
                metrics.append(_metrics_frame(prediction_frame, variant, split))
    metrics_frame = pd.concat(metrics, ignore_index=True) if metrics else _empty_metrics()
    diagnostics_frame = pd.DataFrame(diagnostics_rows)
    coefficients_frame = pd.concat(coefficients, ignore_index=True) if coefficients else _empty_coefficients()
    predictions_frame = pd.concat(prediction_frames, ignore_index=True) if prediction_frames else _empty_predictions()
    return metrics_frame, diagnostics_frame, coefficients_frame, predictions_frame


def _team_match_subset(raw: pd.DataFrame, split_date: pd.Timestamp) -> pd.DataFrame:
    return raw[raw["date"].notna() & (raw["date"] < split_date)].copy()


def _empty_metrics() -> pd.DataFrame:
    return pd.DataFrame(columns=[
        "model_variant",
        "split_date",
        "n_predictions",
        "log_loss",
        "brier_score",
        "mean_absolute_goal_error",
        "exact_score_accuracy",
        "favorite_win_rate",
        "upset_rate",
    ])


def _empty_coefficients() -> pd.DataFrame:
    return pd.DataFrame(columns=["split_date", "attack", "defense", "form", "pressure", "rating_prior", "max_log_adjustment"])


def _empty_predictions() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "model_variant",
            "split_date",
            "fixture_id",
            "date",
            "team_a",
            "team_b",
            "team_a_id",
            "team_b_id",
            "actual_a",
            "actual_b",
            "actual_outcome",
            "lambda_a",
            "lambda_b",
            "p_team_a_win",
            "p_draw",
            "p_team_b_win",
            "p_favorite",
            "favorite_team",
            "favorite_won",
            "draw_actual",
            "p_upset",
            "upset_actual",
        ]
    )


def _coefficients_frame(model: TeamStrengthModel, split: str) -> pd.DataFrame:
    coeff = model.coefficients
    return pd.DataFrame(
        [
            {
                "split_date": split,
                "attack": coeff.attack,
                "defense": coeff.defense,
                "form": coeff.form,
                "pressure": coeff.pressure,
                "rating_prior": coeff.rating_prior,
                "max_log_adjustment": coeff.max_log_adjustment,
            }
        ]
    )


def _prediction_frame(predictions: pd.DataFrame, variant: str, split: str) -> pd.DataFrame:
    """Normalize per-match prediction rows for metrics and odds calibration."""
    if predictions.empty:
        return _empty_predictions()
    frame = predictions.rename(
        columns={
            "team_a_win": "p_team_a_win",
            "draw": "p_draw",
            "team_b_win": "p_team_b_win",
        }
    ).copy()
    frame["model_variant"] = variant
    frame["split_date"] = split
    frame["actual_outcome"] = np.where(
        frame["actual_a"] > frame["actual_b"],
        "team_a_win",
        np.where(frame["actual_a"] == frame["actual_b"], "draw", "team_b_win"),
    )
    team_a_is_favorite = frame["p_team_a_win"] >= frame["p_team_b_win"]
    frame["p_favorite"] = np.where(team_a_is_favorite, frame["p_team_a_win"], frame["p_team_b_win"])
    frame["favorite_team"] = np.where(team_a_is_favorite, frame["team_a"], frame["team_b"])
    frame["favorite_won"] = np.where(
        team_a_is_favorite,
        frame["actual_outcome"].eq("team_a_win"),
        frame["actual_outcome"].eq("team_b_win"),
    )
    frame["draw_actual"] = frame["actual_outcome"].eq("draw")
    frame["p_upset"] = np.where(team_a_is_favorite, frame["p_team_b_win"], frame["p_team_a_win"])
    frame["upset_actual"] = np.where(
        team_a_is_favorite,
        frame["actual_outcome"].eq("team_b_win"),
        frame["actual_outcome"].eq("team_a_win"),
    )
    return frame.reindex(columns=_empty_predictions().columns)


def _metrics_frame(predictions: pd.DataFrame, variant: str, split: str) -> pd.DataFrame:
    outcomes = predictions["actual_outcome"].to_numpy()
    probs = predictions[["p_team_a_win", "p_draw", "p_team_b_win"]].clip(1e-9, 1.0)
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
    upset = predictions["upset_actual"].astype(bool)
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
                "favorite_win_rate": round(float(predictions["favorite_won"].mean()), 6),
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


def diagnostics_markdown(diagnostics: pd.DataFrame) -> str:
    lines = ["# Team Strength Backtest Diagnostics", ""]
    if diagnostics.empty:
        lines.append("No diagnostics available.")
        return "\n".join(lines)
    lines.append(_markdown_table(diagnostics))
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
    parser.add_argument("--diagnostics-output", default=str(ROOT / "reports" / "tables" / "team_strength_backtest_diagnostics.md"))
    parser.add_argument("--diagnostics-csv-output", default=str(data_dir("processed", "team_strength_backtest_diagnostics.csv")))
    parser.add_argument("--coefficients-output", default=str(data_dir("processed", "team_strength_coefficients_by_split.csv")))
    parser.add_argument("--predictions-output", default=str(data_dir("processed", "team_strength_backtest_predictions.csv")))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run team-strength backtest."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        splits = [item.strip() for item in args.date_splits.split(",") if item.strip()]
        metrics, diagnostics, coefficients, predictions = run_backtest_details(args.team_match_features, args.rolling_features, date_splits=splits)
        write_csv_artifact(
            metrics,
            args.metrics_output,
            artifact_type="team_strength_backtest_metrics",
            source_paths=[args.team_match_features, args.rolling_features],
            params={"date_splits": splits},
            overwrite=True,
        )
        write_csv_artifact(
            diagnostics,
            args.diagnostics_csv_output,
            artifact_type="team_strength_backtest_diagnostics",
            source_paths=[args.team_match_features],
            params={"date_splits": splits},
            overwrite=True,
        )
        write_csv_artifact(
            coefficients,
            args.coefficients_output,
            artifact_type="team_strength_coefficients_by_split",
            source_paths=[args.team_match_features, args.rolling_features],
            params={"date_splits": splits},
            overwrite=True,
        )
        write_csv_artifact(
            predictions,
            args.predictions_output,
            artifact_type="team_strength_backtest_predictions",
            source_paths=[args.team_match_features, args.rolling_features],
            params={"date_splits": splits},
            overwrite=True,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown_report(metrics), encoding="utf-8")
        diagnostics_output = Path(args.diagnostics_output)
        diagnostics_output.parent.mkdir(parents=True, exist_ok=True)
        diagnostics_output.write_text(diagnostics_markdown(diagnostics), encoding="utf-8")
        print(f"wrote team-strength backtest to {output.resolve()}")
        print(f"metrics rows: {len(metrics)}")

    run_script("wc26.backtest_team_strength_model", _run)


if __name__ == "__main__":
    main()
