"""Feature validation helpers."""

from __future__ import annotations

import pandas as pd


def validate_no_future_dates(
    df: pd.DataFrame,
    *,
    target_date_col: str = "date",
    feature_date_cols: list[str] | None = None,
) -> None:
    """Raise if any feature date is later than the row target date."""
    if target_date_col not in df.columns:
        raise ValueError(f"Missing target date column: {target_date_col}")

    cols = feature_date_cols or [
        col for col in df.columns if col.endswith("_as_of_date") or col.endswith("_feature_date")
    ]
    target_dates = pd.to_datetime(df[target_date_col])
    for col in cols:
        if col not in df.columns:
            raise ValueError(f"Missing feature date column: {col}")
        feature_dates = pd.to_datetime(df[col])
        if (feature_dates > target_dates).any():
            raise ValueError(f"Feature date column '{col}' contains future-dated values")


def validate_probability_columns(
    df: pd.DataFrame,
    *,
    columns: tuple[str, str, str] = ("p_team_a_win", "p_draw", "p_team_b_win"),
    tolerance: float = 1e-6,
) -> None:
    """Validate 3-way probability columns are bounded and sum to one."""
    missing = set(columns) - set(df.columns)
    if missing:
        raise ValueError(f"Missing probability columns: {sorted(missing)}")
    probs = df[list(columns)].astype(float)
    if ((probs < 0) | (probs > 1)).any().any():
        raise ValueError("Probability columns must be between 0 and 1")
    if (probs.sum(axis=1).sub(1.0).abs() > tolerance).any():
        raise ValueError("Probability columns must sum to 1")
