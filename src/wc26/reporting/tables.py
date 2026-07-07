"""Report table helpers for final outputs."""

from __future__ import annotations

import pandas as pd


STAGE_COLUMNS = [
    "qualify_rate",
    "reach_round_of_16_rate",
    "reach_quarter_final_rate",
    "reach_semi_final_rate",
    "reach_final_rate",
    "champion_rate",
]


def champion_probability_table(champion_rates: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Return a top-N champion probability table sorted descending."""
    missing = {"team", "champion_rate"} - set(champion_rates.columns)
    if missing:
        raise ValueError(f"Missing champion probability columns: {sorted(missing)}")
    out = champion_rates[["team", "champion_rate"]].copy()
    out["champion_rate"] = pd.to_numeric(out["champion_rate"], errors="raise")
    out["champion_pct"] = out["champion_rate"] * 100.0
    return out.sort_values("champion_rate", ascending=False, ignore_index=True).head(top_n)


def top_stage_probability_table(stage_rates: pd.DataFrame, stage_col: str = "champion_rate", top_n: int = 10) -> pd.DataFrame:
    """Return a top-N stage probability table for any stage-rate column."""
    missing = {"team", stage_col} - set(stage_rates.columns)
    if missing:
        raise ValueError(f"Missing stage probability columns: {sorted(missing)}")
    out = stage_rates[["team", stage_col]].copy()
    out[stage_col] = pd.to_numeric(out[stage_col], errors="raise")
    out[f"{stage_col}_pct"] = out[stage_col] * 100.0
    return out.sort_values(stage_col, ascending=False, ignore_index=True).head(top_n)


def metric_comparison_table(metrics: pd.DataFrame) -> pd.DataFrame:
    """Return report-ready metric comparison rows sorted by model quality."""
    required = {"model_name", "model_variant", "log_loss", "brier_score"}
    missing = required - set(metrics.columns)
    if missing:
        raise ValueError(f"Missing metric comparison columns: {sorted(missing)}")
    columns = [
        col
        for col in ["model_name", "model_variant", "n_splits", "n_predictions", "log_loss", "brier_score", "rps"]
        if col in metrics.columns
    ]
    sort_cols = [col for col in ["log_loss", "brier_score", "rps"] if col in metrics.columns]
    return metrics[columns].copy().sort_values(sort_cols, ascending=True, ignore_index=True)
