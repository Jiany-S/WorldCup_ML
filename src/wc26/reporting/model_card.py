"""Final model-card markdown rendering."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def write_model_card(
    path: str | Path,
    *,
    config: dict[str, Any],
    selected_variant: str,
    metrics: pd.DataFrame,
    calibration_confidence: pd.DataFrame,
    calibration_status: pd.DataFrame,
    champion_rates: pd.DataFrame,
    suspicion_flags: pd.DataFrame,
    notes: list[str],
    training_universe_summary: pd.DataFrame | None = None,
) -> None:
    """Write the final markdown model card from pipeline artifacts."""
    inputs = _section(config, "inputs")
    simulation = _section(config, "simulation")
    score_rate_temperature = float(simulation.get("score_rate_temperature", 1.0))
    model_cfg = _section(_section(config, "models"), "regularized_poisson_strength")
    covariates = list(model_cfg.get("covariate_allowlist", []))
    features_used = [
        "historical goals for/against",
        "neutral/home context",
        "internal ratings/ranks when present",
    ]
    if any(str(name).startswith("rolling_") for name in covariates):
        features_used.append("rolling goal-form covariates when present and leakage-safe")
    if any("xg" in str(name).lower() or "event" in str(name).lower() or "shot" in str(name).lower() for name in covariates):
        features_used.append("optional xG/event covariates when present and leakage-safe")
    if covariates:
        features_used.append(f"configured covariates: {', '.join(map(str, covariates))}")
    not_used = ["bookmaker odds", "betting-market odds", "market-implied probabilities", "odds-derived features"]
    lines = [
        "# Final Model Card",
        "",
        (
            "> Synthetic smoke run. These numbers only verify that the pipeline executes."
            if config.get("smoke_test")
            else "> Research diagnostic. Verify forecast timing, disjoint windows and separate calibration before comparing scores."
        ),
        "",
        f"- data cutoff/config cutoffs: `{', '.join(_cutoff_dates(config))}`",
        f"- selected model variant: `{selected_variant}`",
        f"- match features input: `{inputs.get('match_features')}`",
        f"- fixture input: `{inputs.get('fixture_prediction_input')}`",
        "- final training universe: filtered/weighted FIFA-relevant senior men's matches when `training_universe.enabled` is true.",
        "- mode note: pre-tournament simulations do not update fitted team state unless `dynamic_in_tournament` and `dynamic_match_engine` are explicitly enabled.",
        "",
        "## Training Universe Summary",
        "",
        _markdown_table(training_universe_summary if training_universe_summary is not None else pd.DataFrame()),
        "",
        "## Features Used",
        "",
        *[f"- {item}" for item in features_used],
        "",
        "## Features Explicitly Not Used",
        "",
        *[f"- {item}" for item in not_used],
        "",
        "## Validation Metrics",
        "",
        _markdown_table(metrics.head(10)),
        "",
        "## Calibration Summary",
        "",
        _markdown_table(calibration_status),
        "",
        "When enabled, calibration is fitted and summarized on the same prediction rows. Monte Carlo simulation uses the model's goal rates.",
        "",
        "## Score-Rate Temperature",
        "",
        f"- score-rate temperature: `{score_rate_temperature:g}`",
        f"- applied to champion simulation lambdas: `{score_rate_temperature > 1.0}`",
        "- effect: preserves total expected goals for each matchup while shrinking the score-rate edge between teams.",
        "- validation metrics shown above are from the raw fitted model unless a separate score-rate-tempered validation run is explicitly reported.",
        "- this is separate from 1X2 probability temperature calibration, which only affects calibrated fixture probability reporting columns unless explicitly configured otherwise.",
        "Champion probabilities are generated from score-rate-tempered simulation lambdas." if score_rate_temperature > 1.0 else "Champion probabilities are generated from raw simulation lambdas.",
        "",
        _markdown_table(calibration_confidence),
        "",
        "## Top Champion Rates",
        "",
        _markdown_table(champion_rates.head(15)),
        "",
        "## Suspicion Flags",
        "",
        _markdown_table(suspicion_flags.head(20)),
        "",
        "## Known Limitations",
        "",
        "- Path effects are real in a 48-team tournament and can move title probabilities away from pairwise strength ranking.",
        "- Penalty shootouts are modeled as near-coin-flip events with mild strength adjustment, not full regular-time dominance.",
        "- Dynamic tournament updates are scenario mechanics, not fitted evidence, unless clearly labeled as live/in-tournament mode.",
        "- Advanced xG/event/provider features are optional and coverage-gated.",
        "",
        "## Notes",
        "",
        *[f"- {note}" for note in notes],
    ]
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")


def _section(config: dict[str, Any], name: str) -> dict[str, Any]:
    value = config.get(name, {})
    return value if isinstance(value, dict) else {}


def _cutoff_dates(config: dict[str, Any]) -> list[str]:
    evaluation = _section(config, "evaluation")
    raw = evaluation.get("cutoff_dates", [])
    return [str(item) for item in raw]


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.to_markdown(index=False)
