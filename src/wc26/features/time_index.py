"""Time-period indexing helpers for dynamic team-state models."""

from __future__ import annotations

import pandas as pd


def normalize_time_frequency(freq: str) -> str:
    """Normalize user-facing time frequency aliases to pandas period codes."""
    if freq.lower() in {"monthly", "month", "m"}:
        return "M"
    return freq


def add_time_period_index(matches: pd.DataFrame, date_col: str = "date", freq: str = "M") -> pd.DataFrame:
    """Add deterministic chronological time-period columns to match rows."""
    if date_col not in matches.columns:
        raise ValueError(f"Missing date column for time index: {date_col}")
    out = matches.copy()
    dates = pd.to_datetime(out[date_col], errors="raise")
    period_freq = normalize_time_frequency(freq)
    periods = dates.dt.to_period(period_freq)
    if periods.isna().any():
        raise ValueError(f"Date column contains missing values: {date_col}")
    ordered_periods = sorted(periods.dropna().unique())
    period_to_idx = {period: idx for idx, period in enumerate(ordered_periods)}
    out["time_period"] = periods.astype(str)
    out["time_period_index"] = [period_to_idx[period] for period in periods]
    return out


def latest_period_at_or_before(
    matches: pd.DataFrame,
    as_of_date: str | pd.Timestamp,
    date_col: str = "date",
    freq: str = "M",
) -> tuple[str, int]:
    """Return the latest fitted period at or before an as-of date."""
    indexed = add_time_period_index(matches, date_col=date_col, freq=freq)
    dates = pd.to_datetime(indexed[date_col], errors="raise")
    eligible = indexed[dates <= pd.to_datetime(as_of_date)]
    if eligible.empty:
        raise ValueError("No fitted period exists at or before as_of_date")
    latest = eligible.sort_values([date_col, "time_period_index"]).iloc[-1]
    return str(latest["time_period"]), int(latest["time_period_index"])
