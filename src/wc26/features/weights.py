"""Feature weight helpers."""

from __future__ import annotations

from datetime import date
from typing import Mapping

import numpy as np
import pandas as pd


def add_recency_weights(
    df: pd.DataFrame,
    *,
    as_of_date: str | date | pd.Timestamp | None = None,
    date_col: str = "date",
    half_life_days: float = 365.0,
    output_col: str = "recency_weight",
) -> pd.DataFrame:
    """Add exponential recency weights relative to an as-of date."""
    if date_col not in df.columns:
        raise ValueError(f"Missing date column for recency weights: {date_col}")
    if half_life_days <= 0:
        raise ValueError("half_life_days must be positive")

    out = df.copy()
    dates = pd.to_datetime(out[date_col])
    cutoff = pd.to_datetime(as_of_date) if as_of_date is not None else dates.max()
    age_days = (cutoff - dates).dt.days.clip(lower=0)
    out[output_col] = np.power(0.5, age_days / float(half_life_days))
    return out


def add_match_importance_weights(
    df: pd.DataFrame,
    *,
    competition_weights: Mapping[str, float] | None = None,
    stage_weights: Mapping[str, float] | None = None,
    output_col: str = "match_weight",
) -> pd.DataFrame:
    """Add simple competition/stage match weights with default fallback of 1.0."""
    out = df.copy()
    weights = pd.Series(1.0, index=out.index)

    if competition_weights and "competition" in out.columns:
        comp_map = {str(key).lower(): float(value) for key, value in competition_weights.items()}
        weights *= out["competition"].astype(str).str.lower().map(comp_map).fillna(1.0)

    if stage_weights and "stage" in out.columns:
        stage_map = {str(key).lower(): float(value) for key, value in stage_weights.items()}
        weights *= out["stage"].astype(str).str.lower().map(stage_map).fillna(1.0)

    out[output_col] = weights.astype(float)
    return out
