"""Calibration helpers for match-outcome predictions."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from wc26.evaluation.metrics import OUTCOMES, PROBABILITY_COLUMNS, log_loss, validate_probability_columns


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


def all_outcome_calibration_bins(
    predictions: pd.DataFrame,
    *,
    n_bins: int = 10,
    actual_col: str = "actual_outcome",
) -> pd.DataFrame:
    """Return calibration bins for each 1X2 outcome."""
    frames = []
    for outcome in OUTCOMES:
        frame = calibration_bins(predictions, outcome=outcome, n_bins=n_bins, actual_col=actual_col)
        frame.insert(0, "outcome", outcome)
        frames.append(frame)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def confidence_calibration_bins(
    predictions: pd.DataFrame,
    *,
    n_bins: int = 10,
    actual_col: str = "actual_outcome",
) -> pd.DataFrame:
    """Bin by maximum predicted probability and compare to accuracy."""
    if n_bins <= 0:
        raise ValueError("n_bins must be positive")
    if actual_col not in predictions.columns:
        raise ValueError(f"Missing actual outcome column: {actual_col}")
    validate_probability_columns(predictions)
    frame = predictions[PROBABILITY_COLUMNS + [actual_col]].copy()
    probs = frame[PROBABILITY_COLUMNS].astype(float)
    frame["confidence"] = probs.max(axis=1)
    frame["predicted_outcome"] = probs.idxmax(axis=1).str.replace(r"^p_", "", regex=True)
    frame["correct"] = frame["predicted_outcome"].eq(frame[actual_col])
    frame["_bin"] = pd.cut(
        frame["confidence"],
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
                "confidence_mean": float(subset["confidence"].mean()) if not subset.empty else 0.0,
                "accuracy": float(subset["correct"].mean()) if not subset.empty else 0.0,
            }
        )
    return pd.DataFrame(rows)


class TemperatureCalibrator:
    """Temperature-scale 1X2 probabilities using validation predictions only."""

    def __init__(self, temperature: float = 1.0) -> None:
        self.temperature = float(temperature)

    def fit(self, predictions: pd.DataFrame, *, actual_col: str = "actual_outcome") -> "TemperatureCalibrator":
        """Choose temperature by validation log loss grid search."""
        validate_probability_columns(predictions)
        if actual_col not in predictions.columns:
            raise ValueError(f"Missing actual outcome column: {actual_col}")
        best_temp = 1.0
        best_loss = math.inf
        for temp in np.concatenate([np.linspace(0.5, 2.5, 41), np.linspace(2.75, 5.0, 10)]):
            calibrated = self.apply(predictions, temperature=float(temp))
            loss = log_loss(calibrated, actual_col=actual_col)
            if loss < best_loss:
                best_loss = loss
                best_temp = float(temp)
        self.temperature = best_temp
        return self

    def transform(self, predictions: pd.DataFrame) -> pd.DataFrame:
        """Apply fitted temperature to prediction probabilities."""
        return self.apply(predictions, temperature=self.temperature)

    @staticmethod
    def apply(predictions: pd.DataFrame, *, temperature: float) -> pd.DataFrame:
        """Return a copy with temperature-scaled probabilities."""
        validate_probability_columns(predictions)
        temp = max(float(temperature), 1e-6)
        out = predictions.copy()
        probs = out[PROBABILITY_COLUMNS].astype(float).clip(1e-12, 1.0).to_numpy()
        logits = np.log(probs) / temp
        logits -= logits.max(axis=1, keepdims=True)
        scaled = np.exp(logits)
        scaled /= scaled.sum(axis=1, keepdims=True)
        out.loc[:, PROBABILITY_COLUMNS] = scaled
        return out
