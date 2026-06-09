"""Calibration helpers for match-outcome predictions."""

from __future__ import annotations

import pandas as pd

from wc26.evaluation.metrics import OUTCOMES, validate_probability_columns


def calibration_bins(
    predictions: pd.DataFrame,
    *,
    outcome: str = "team_a_win",
    n_bins: int = 10,
    actual_col: str = "actual_outcome",
) -> pd.DataFrame:
    """Bin predicted probabilities and compare with observed frequencies."""
    if outcome not in OUTCOMES:
        raise ValueError(f"Unknown outcome for calibration: {outcome}")
    if n_bins <= 0:
        raise ValueError("n_bins must be positive")
    if actual_col not in predictions.columns:
        raise ValueError(f"Missing actual outcome column: {actual_col}")

    validate_probability_columns(predictions)
    prob_col = f"p_{outcome}"
    frame = predictions[[prob_col, actual_col]].copy()
    frame["_bin"] = pd.cut(
        frame[prob_col].astype(float),
        bins=[i / n_bins for i in range(n_bins + 1)],
        include_lowest=True,
        labels=False,
    )

    rows: list[dict[str, float | int]] = []
    for bin_id in range(n_bins):
        subset = frame[frame["_bin"] == bin_id]
        rows.append(
            {
                "bin": bin_id,
                "bin_lower": bin_id / n_bins,
                "bin_upper": (bin_id + 1) / n_bins,
                "count": int(len(subset)),
                "predicted_mean": float(subset[prob_col].mean()) if not subset.empty else 0.0,
                "observed_frequency": float((subset[actual_col] == outcome).mean()) if not subset.empty else 0.0,
            }
        )
    return pd.DataFrame(rows)
