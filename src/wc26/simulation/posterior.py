"""Posterior draw contracts for future Bayesian-aware simulation."""

from __future__ import annotations

import pandas as pd


POSTERIOR_DRAW_COLUMNS = ["fixture_id", "draw_id", "lambda_a", "lambda_b"]


def validate_posterior_score_rate_draws(draws: pd.DataFrame) -> pd.DataFrame:
    """Validate posterior score-rate draw tables without running Bayesian inference."""
    missing = set(POSTERIOR_DRAW_COLUMNS) - set(draws.columns)
    if missing:
        raise ValueError(f"Missing posterior draw columns: {sorted(missing)}")
    out = draws.copy()
    out["lambda_a"] = pd.to_numeric(out["lambda_a"], errors="raise")
    out["lambda_b"] = pd.to_numeric(out["lambda_b"], errors="raise")
    if ((out["lambda_a"] <= 0) | (out["lambda_b"] <= 0)).any():
        raise ValueError("Posterior score-rate lambdas must be positive")
    return out[POSTERIOR_DRAW_COLUMNS].sort_values(["fixture_id", "draw_id"]).reset_index(drop=True)
