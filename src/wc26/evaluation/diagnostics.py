"""Lightweight diagnostics for final workflow artifacts."""

from __future__ import annotations

from typing import Any

import pandas as pd

from wc26.evaluation.metrics import validate_probability_columns
from wc26.simulation.outputs import validate_champion_rates, validate_stage_rates


def validate_prediction_probability_sums(predictions: pd.DataFrame, tolerance: float = 1e-6) -> dict[str, Any]:
    """Validate prediction probabilities and return a diagnostic record."""
    validate_probability_columns(predictions, tolerance=tolerance)
    return {"prediction_rows": int(len(predictions)), "probability_sums_valid": True}


def stage_rate_monotonicity_summary(stage_rates: pd.DataFrame) -> dict[str, Any]:
    """Validate stage-rate monotonicity and return a diagnostic record."""
    validate_stage_rates(stage_rates)
    return {"stage_rows": int(len(stage_rates)), "monotonic_stage_rates": True}


def champion_rate_sum_summary(champion_rates: pd.DataFrame, *, require_full_tournament: bool = True) -> dict[str, Any]:
    """Validate champion-rate totals and return a diagnostic record."""
    validate_champion_rates(champion_rates, require_full_tournament=require_full_tournament)
    return {"champion_rows": int(len(champion_rates)), "champion_rate_sum": float(champion_rates["champion_rate"].sum())}


def posterior_summary_checks(summary: pd.DataFrame | None) -> dict[str, Any]:
    """Return small posterior-summary diagnostics when ArviZ summary output exists."""
    if summary is None or summary.empty:
        return {"posterior_summary_available": False}
    out: dict[str, Any] = {"posterior_summary_available": True, "posterior_summary_rows": int(len(summary))}
    if "r_hat" in summary.columns:
        r_hat = pd.to_numeric(summary["r_hat"], errors="coerce")
        out["max_r_hat"] = float(r_hat.max()) if not r_hat.dropna().empty else None
    if "ess_bulk" in summary.columns:
        ess = pd.to_numeric(summary["ess_bulk"], errors="coerce")
        out["min_ess_bulk"] = float(ess.min()) if not ess.dropna().empty else None
    return out


def final_pipeline_diagnostic_summary(
    *,
    predictions: pd.DataFrame | None = None,
    stage_rates: pd.DataFrame | None = None,
    champion_rates: pd.DataFrame | None = None,
    full_tournament: bool = True,
    notes: list[str] | None = None,
) -> pd.DataFrame:
    """Build a one-row final diagnostic summary from available outputs."""
    record: dict[str, Any] = {"full_tournament": bool(full_tournament), "notes": "; ".join(notes or [])}
    if predictions is not None and not predictions.empty:
        record.update(validate_prediction_probability_sums(predictions))
    else:
        record.update({"prediction_rows": 0, "probability_sums_valid": None})
    if stage_rates is not None and not stage_rates.empty:
        record.update(stage_rate_monotonicity_summary(stage_rates))
    else:
        record.update({"stage_rows": 0, "monotonic_stage_rates": None})
    if champion_rates is not None and not champion_rates.empty:
        record.update(champion_rate_sum_summary(champion_rates, require_full_tournament=full_tournament))
    else:
        record.update({"champion_rows": 0, "champion_rate_sum": 0.0})
    return pd.DataFrame([record])
