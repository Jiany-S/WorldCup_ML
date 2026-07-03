"""Report odds-style calibration from model backtest outputs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.paths import data_dir
from wc26.utils.script_runner import run_script

BUCKET_COLUMNS = [
    "model_variant",
    "target",
    "bucket",
    "n",
    "mean_predicted_probability",
    "actual_rate",
    "calibration_error",
]


def calibration_buckets(frame: pd.DataFrame) -> pd.DataFrame:
    """Build 0.10-width calibration buckets for available prediction-level targets."""
    if "model_variant" not in frame.columns or frame.empty:
        return pd.DataFrame(columns=BUCKET_COLUMNS)
    targets = [
        ("favorite_win", "p_favorite", "favorite_won"),
        ("draw", "p_draw", "draw_actual"),
        ("upset", "p_upset", "upset_actual"),
    ]
    bins = [i / 10 for i in range(11)]
    rows = []
    for target, prob_col, actual_col in targets:
        if prob_col not in frame.columns or actual_col not in frame.columns:
            continue
        work = frame[["model_variant", prob_col, actual_col]].copy()
        work[prob_col] = pd.to_numeric(work[prob_col], errors="coerce")
        work[actual_col] = work[actual_col].map(_bool_value)
        work = work.dropna(subset=[prob_col, actual_col])
        if work.empty:
            continue
        work["bucket"] = pd.cut(work[prob_col], bins=bins, include_lowest=True, right=True)
        for (variant, bucket), group in work.groupby(["model_variant", "bucket"], observed=True):
            mean_predicted = float(group[prob_col].mean())
            actual_rate = float(group[actual_col].mean())
            rows.append(
                {
                    "model_variant": variant,
                    "target": target,
                    "bucket": str(bucket),
                    "n": len(group),
                    "mean_predicted_probability": round(mean_predicted, 6),
                    "actual_rate": round(actual_rate, 6),
                    "calibration_error": round(actual_rate - mean_predicted, 6),
                }
            )
    return pd.DataFrame(rows, columns=BUCKET_COLUMNS)


def build_report(backtest: pd.DataFrame, predictions: pd.DataFrame, buckets: pd.DataFrame, fair_odds: pd.DataFrame | None = None) -> str:
    """Build markdown calibration report."""
    lines = [
        "# Team Strength Odds Calibration",
        "",
        "Model-derived fair odds only. These are not bookmaker odds and use no betting-market data.",
        "",
    ]
    if backtest.empty:
        lines.append("No backtest metrics are available.")
    else:
        lines.extend(["## Backtest Metrics", "", _markdown_table(backtest), ""])
    if not predictions.empty:
        lines.extend(["## Prediction Calibration Summary", "", _markdown_table(_prediction_summary(predictions)), ""])
    if buckets.empty:
        lines.extend(
            [
                "## Calibration Buckets",
                "",
                "No prediction-level scored backtest rows were available, so probability buckets, favorite calibration, draw calibration, and upset calibration could not be computed.",
                "",
            ]
        )
    else:
        lines.extend(["## Calibration Buckets", "", _markdown_table(buckets), ""])
    if fair_odds is not None and not fair_odds.empty:
        examples = fair_odds.head(10).copy()
        lines.extend(["## Implied Fair Odds Examples", "", _markdown_table(examples), ""])
    lines.extend(
        [
            "## Caveat",
            "",
            "Bookmaker odds also include margin, market/liability movement, injury and news adjustments, and trader risk. This project estimates calibrated true probabilities and converts them to model-derived fair odds.",
            "",
        ]
    )
    return "\n".join(lines)


def _prediction_summary(predictions: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for variant, group in predictions.groupby("model_variant"):
        p_favorite = pd.to_numeric(group.get("p_favorite"), errors="coerce")
        favorite_won = group.get("favorite_won", pd.Series(dtype=bool)).map(_bool_value)
        p_draw = pd.to_numeric(group.get("p_draw"), errors="coerce")
        draw_actual = group.get("draw_actual", pd.Series(dtype=bool)).map(_bool_value)
        p_upset = pd.to_numeric(group.get("p_upset"), errors="coerce")
        upset_actual = group.get("upset_actual", pd.Series(dtype=bool)).map(_bool_value)
        rows.append(
            {
                "model_variant": variant,
                "n_predictions": len(group),
                "mean_predicted_favorite_probability": round(float(p_favorite.mean()), 6),
                "actual_favorite_win_rate": round(float(favorite_won.mean()), 6),
                "mean_predicted_draw_probability": round(float(p_draw.mean()), 6),
                "actual_draw_rate": round(float(draw_actual.mean()), 6),
                "mean_predicted_upset_probability": round(float(p_upset.mean()), 6),
                "actual_upset_rate": round(float(upset_actual.mean()), 6),
            }
        )
    return pd.DataFrame(rows)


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


def _bool_value(value: object) -> bool | None:
    if pd.isna(value):
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().casefold()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    return None


def _prediction_path(backtest_path: str | Path, explicit_path: str | None) -> Path | None:
    if explicit_path:
        path = Path(explicit_path)
        return path if path.exists() else None
    backtest = Path(backtest_path)
    sibling = backtest.with_name("team_strength_backtest_predictions.csv")
    return sibling if sibling.exists() else None


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backtest", default=str(data_dir("processed", "team_strength_backtest_metrics.csv")))
    parser.add_argument("--predictions", default=None)
    parser.add_argument("--fair-odds", default=None)
    parser.add_argument("--output", default=str(ROOT / "reports" / "tables" / "team_strength_odds_calibration.md"))
    parser.add_argument("--csv-output", default=str(data_dir("processed", "team_strength_odds_calibration.csv")))
    return parser


def main(argv: list[str] | None = None) -> None:
    """Write odds-style calibration report."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        backtest = pd.read_csv(args.backtest) if Path(args.backtest).exists() else pd.DataFrame()
        predictions_path = _prediction_path(args.backtest, args.predictions)
        predictions = pd.read_csv(predictions_path) if predictions_path else pd.DataFrame()
        if predictions.empty and {"p_favorite", "favorite_won"}.issubset(backtest.columns):
            predictions = backtest
        fair_odds = pd.read_csv(args.fair_odds) if args.fair_odds and Path(args.fair_odds).exists() else None
        buckets = calibration_buckets(predictions)
        write_csv_artifact(
            buckets,
            args.csv_output,
            artifact_type="team_strength_odds_calibration",
            source_paths=[path for path in [args.backtest, predictions_path, args.fair_odds] if path],
            params={"note": "model-derived fair odds calibration; no bookmaker odds used"},
            overwrite=True,
        )
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(build_report(backtest, predictions, buckets, fair_odds=fair_odds), encoding="utf-8")
        print(f"wrote odds calibration report to {output.resolve()}")
        print(f"calibration rows: {len(buckets)}")

    run_script("wc26.report_odds_calibration", _run)


if __name__ == "__main__":
    main()
