"""Evaluate dynamic_v1 against baseline variants on held-out matches."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts.run_final_pipeline import _dynamic_strength_params, _feature_baseline_params, _model_labels, _section
from wc26.evaluation.calibration import calibration_bins
from wc26.evaluation.metrics import brier_score, log_loss, validate_probability_columns
from wc26.models.baseline import BaselinePoissonModel
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _actual(row: pd.Series) -> str:
    if float(row["goals_a"]) > float(row["goals_b"]):
        return "team_a_win"
    if float(row["goals_b"]) > float(row["goals_a"]):
        return "team_b_win"
    return "draw"


def _console_safe(text: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    return text.encode(encoding, errors="replace").decode(encoding)


def _prediction_rows(model: Any, matches: pd.DataFrame, model_name: str, model_variant: str) -> pd.DataFrame:
    rows = []
    for row in matches.itertuples(index=False):
        context = pd.Series(row._asdict())
        probs = model.predict_match_outcome_probs(str(context["team_a"]), str(context["team_b"]), neutral_site=True, context=context)
        lam_a, lam_b = model.predict_score_rates(str(context["team_a"]), str(context["team_b"]), neutral_site=True, context=context)
        rows.append(
            {
                "date": context["date"],
                "team_a": context["team_a"],
                "team_b": context["team_b"],
                "actual_outcome": _actual(context),
                "lambda_a": lam_a,
                "lambda_b": lam_b,
                "p_team_a_win": probs["team_a_win"],
                "p_draw": probs["draw"],
                "p_team_b_win": probs["team_b_win"],
                "model_name": model_name,
                "model_variant": model_variant,
                "xg_coverage_available": any(col in context.index and not pd.isna(context[col]) for col in ["team_a_xg_for_per90", "team_b_xg_for_per90"]),
            }
        )
    return pd.DataFrame(rows)


def evaluate_models(config: dict[str, Any], matches: pd.DataFrame, cutoff: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate enabled deterministic models on a held-out split."""
    clean = matches.dropna(subset=["goals_a", "goals_b"]).copy()
    clean["date"] = pd.to_datetime(clean["date"])
    cutoff_ts = pd.to_datetime(cutoff)
    train = clean[clean["date"].lt(cutoff_ts)].copy()
    test = clean[clean["date"].ge(cutoff_ts)].copy()
    if train.empty or test.empty:
        raise ValueError("Evaluation split must have non-empty train and test rows")
    models_cfg = _section(config, "models")
    model_specs: list[tuple[str, str, Any]] = []
    if _section(models_cfg, "baseline_poisson").get("enabled", True):
        cfg = _section(models_cfg, "baseline_poisson")
        name, variant = _model_labels(cfg, "baseline_poisson")
        model_specs.append((name, variant, BaselinePoissonModel().fit(train)))
    if _section(models_cfg, "feature_baseline").get("enabled", True):
        cfg = _section(models_cfg, "feature_baseline")
        name, variant = _model_labels(cfg, "feature_aware_baseline_v2")
        model_specs.append((name, variant, FeatureAwareBaselineModel(**_feature_baseline_params(cfg)).fit(train)))
    cfg = _section(models_cfg, "dynamic_strength")
    if cfg.get("enabled", True):
        name, variant = _model_labels(cfg, "dynamic_strength_model")
        params = _dynamic_strength_params(cfg)
        params["model_name"] = name
        params["model_variant"] = variant
        model_specs.append((name, variant, DynamicStrengthModel(**params).fit(train)))
    prediction_frames = [_prediction_rows(model, test, name, variant) for name, variant, model in model_specs]
    predictions = pd.concat(prediction_frames, ignore_index=True)
    rows = []
    for (name, variant), frame in predictions.groupby(["model_name", "model_variant"]):
        validate_probability_columns(frame)
        rows.append(
            {
                "model_name": name,
                "model_variant": variant,
                "n_predictions": int(len(frame)),
                "log_loss": log_loss(frame),
                "brier_score": brier_score(frame),
                "probability_sums_valid": True,
                "xg_coverage_predictions": int(frame["xg_coverage_available"].sum()),
            }
        )
    return pd.DataFrame(rows), predictions


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows available._\n"
    lines = ["| " + " | ".join(frame.columns) + " |", "| " + " | ".join(["---"] * len(frame.columns)) + " |"]
    for row in frame.itertuples(index=False):
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def build_report(metrics: pd.DataFrame, calibration: pd.DataFrame, *, cutoff: str) -> str:
    return "\n".join(
        [
            "# Dynamic V1 Evaluation",
            "",
            f"- cutoff: `{cutoff}`",
            "- Evaluation uses only matches before the cutoff for fitting and held-out matches at or after the cutoff for scoring.",
            "",
            "## Metrics",
            _markdown_table(metrics),
            "## Calibration",
            _markdown_table(calibration.head(30)),
        ]
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report_dynamic_fast.yaml"))
    parser.add_argument("--cutoff", default=None)
    parser.add_argument("--metrics-output", default=str(ROOT / "data" / "processed" / "dynamic_v1_evaluation_metrics.csv"))
    parser.add_argument("--calibration-output", default=str(ROOT / "data" / "processed" / "dynamic_v1_calibration_table.csv"))
    parser.add_argument("--report-output", default=str(ROOT / "reports" / "tables" / "dynamic_v1_evaluation.md"))
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = load_yaml_config(args.config)
        inputs = _section(config, "inputs")
        matches = load_csv_frame(ROOT / str(inputs.get("match_features", "data/processed/match_features_rated.csv")), parse_dates=["date"])
        cutoff = args.cutoff or str(_section(config, "evaluation").get("cutoff_dates", ["2025-06-01"])[0])
        metrics, predictions = evaluate_models(config, matches, cutoff)
        calibration = pd.concat(
            [
                calibration_bins(frame, outcome="team_a_win", n_bins=5).assign(model_name=name, model_variant=variant)
                for (name, variant), frame in predictions.groupby(["model_name", "model_variant"])
            ],
            ignore_index=True,
        )
        for path, frame in [(args.metrics_output, metrics), (args.calibration_output, calibration)]:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            frame.to_csv(out, index=False)
        report = build_report(metrics, calibration, cutoff=cutoff)
        report_path = Path(args.report_output)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report, encoding="utf-8")
        print(_console_safe(report))

    run_script("wc26.evaluate_dynamic_v1", _run)


if __name__ == "__main__":
    main()
