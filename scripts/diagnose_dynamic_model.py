"""Write diagnostics for the deterministic dynamic_v1 model."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts.run_final_pipeline import _dynamic_strength_params, _model_labels, _section
from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


def _markdown_table(frame: pd.DataFrame, columns: list[str], *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows available._\n"
    subset = frame[[col for col in columns if col in frame.columns]].head(max_rows)
    lines = ["| " + " | ".join(subset.columns) + " |", "| " + " | ".join(["---"] * len(subset.columns)) + " |"]
    for row in subset.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(value) else str(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def _display_path(path: str | Path) -> str:
    raw = Path(path)
    resolved = raw if raw.is_absolute() else ROOT / raw
    try:
        return resolved.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return raw.as_posix()


def _console_safe(text: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    return text.encode(encoding, errors="replace").decode(encoding)


def build_dynamic_model(config: dict[str, Any], matches: pd.DataFrame) -> DynamicStrengthModel:
    """Build and fit the configured dynamic model."""
    cfg = _section(_section(config, "models"), "dynamic_strength")
    model_name, model_variant = _model_labels(cfg, "dynamic_strength_model")
    params = _dynamic_strength_params(cfg)
    params["model_name"] = model_name
    params["model_variant"] = model_variant
    return DynamicStrengthModel(**params).fit(matches)


def feature_contributions(predictions: pd.DataFrame) -> pd.DataFrame:
    """Extract fixture-level dynamic contribution diagnostics."""
    cols = [
        "fixture_id",
        "team_a",
        "team_b",
        "lambda_a",
        "lambda_b",
        "dynamic_log_adjustment_a",
        "dynamic_log_adjustment_b",
        "dynamic_context_source",
        "xg_context_used",
        "real_xg_context_used",
        "pseudo_xg_fallback_used",
        "event_coverage_min",
        "uncertainty_adjustment",
    ]
    return predictions[[col for col in cols if col in predictions.columns]].copy()


def build_report(
    *,
    config_path: str,
    state: pd.DataFrame,
    predictions: pd.DataFrame,
    contributions: pd.DataFrame,
) -> str:
    """Build markdown diagnostics."""
    coverage = {
        "teams": int(state["team"].nunique()),
        "with_ratings": int(state["rating"].notna().sum()) if "rating" in state.columns else 0,
        "with_event_coverage": int(state["event_source_coverage_score"].gt(0).sum()),
        "high_uncertainty": int(state["uncertainty_score"].gt(0.65).sum()),
    }
    balanced = predictions.assign(balance=(predictions["p_team_a_win"] - predictions["p_team_b_win"]).abs()).sort_values("balance")
    favorites = predictions.assign(favorite_prob=predictions[["p_team_a_win", "p_team_b_win"]].max(axis=1)).sort_values(
        "favorite_prob", ascending=False
    )
    lines = [
        "# Dynamic Model Diagnostics",
        "",
        "## Input Coverage",
        f"- config: `{_display_path(config_path)}`",
        f"- teams with state: `{coverage['teams']}`",
        f"- teams with ratings: `{coverage['with_ratings']}`",
        f"- teams with xG/event coverage: `{coverage['with_event_coverage']}`",
        f"- high-uncertainty teams: `{coverage['high_uncertainty']}`",
        "",
        "## Top Team State",
        "### Attack",
        _markdown_table(state.sort_values("attack_score", ascending=False), ["team", "attack_score", "rating_score", "event_source_coverage_score", "uncertainty_score"], max_rows=15),
        "### Defense",
        _markdown_table(state.sort_values("defense_score", ascending=False), ["team", "defense_score", "chance_prevention_score", "rating_score", "uncertainty_score"], max_rows=15),
        "### Overall",
        _markdown_table(state.sort_values("overall_strength_score", ascending=False), ["team", "overall_strength_score", "attack_score", "defense_score", "form_score"], max_rows=15),
        "### Uncertainty",
        _markdown_table(state.sort_values("uncertainty_score", ascending=False), ["team", "uncertainty_score", "matches_available", "event_source_coverage_score"], max_rows=15),
        "## Feature Contribution Sanity",
        _markdown_table(contributions.sort_values("dynamic_log_adjustment_a", ascending=False), ["team_a", "team_b", "dynamic_log_adjustment_a", "event_coverage_min", "uncertainty_adjustment"], max_rows=15),
        "## Prediction Sanity",
        "### Top Expected Goal Fixtures",
        _markdown_table(predictions.assign(total_lambda=predictions["lambda_a"] + predictions["lambda_b"]).sort_values("total_lambda", ascending=False), ["team_a", "team_b", "lambda_a", "lambda_b", "p_team_a_win", "p_draw", "p_team_b_win"], max_rows=15),
        "### Most Balanced Fixtures",
        _markdown_table(balanced, ["team_a", "team_b", "lambda_a", "lambda_b", "p_team_a_win", "p_draw", "p_team_b_win"], max_rows=15),
        "### Largest Favorites",
        _markdown_table(favorites, ["team_a", "team_b", "favorite_prob", "p_team_a_win", "p_team_b_win"], max_rows=15),
        "## Warnings",
        "- `real_xg_context_used` means positive event/xG coverage was present for both teams.",
        "- `pseudo_xg_fallback_used` means chance columns came from results fallback, not real event/xG data.",
        "- xG/event features are optional and currently coverage-dependent.",
        "- High uncertainty shrinks dynamic adjustments.",
        "- Lambda rates are clipped by model config.",
    ]
    return "\n".join(lines).rstrip() + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report_dynamic_fast.yaml"))
    parser.add_argument("--state-output", default=str(ROOT / "data" / "processed" / "dynamic_team_state_snapshot.csv"))
    parser.add_argument("--fixture-output", default=str(ROOT / "data" / "processed" / "dynamic_fixture_predictions.csv"))
    parser.add_argument("--contrib-output", default=str(ROOT / "data" / "processed" / "dynamic_feature_contributions.csv"))
    parser.add_argument("--report-output", default=str(ROOT / "reports" / "tables" / "dynamic_model_diagnostics.md"))
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = load_yaml_config(args.config)
        inputs = _section(config, "inputs")
        matches = load_csv_frame(ROOT / str(inputs.get("match_features", "data/processed/match_features_rated.csv")), parse_dates=["date"])
        fixtures = load_csv_frame(ROOT / str(inputs.get("fixture_prediction_input", "data/processed/fixture_prediction_input_rated.csv")))
        model = build_dynamic_model(config, matches)
        predictions = model.predict_fixture_rows(fixtures)
        contributions = feature_contributions(predictions)
        for path, frame in [
            (args.state_output, model.team_state_),
            (args.fixture_output, predictions),
            (args.contrib_output, contributions),
        ]:
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            frame.to_csv(out, index=False)
        report = build_report(config_path=args.config, state=model.team_state_, predictions=predictions, contributions=contributions)
        report_path = Path(args.report_output)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report, encoding="utf-8")
        print(_console_safe(report))

    run_script("wc26.diagnose_dynamic_model", _run)


if __name__ == "__main__":
    main()
