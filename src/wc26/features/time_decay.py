"""Time-decay helpers for leakage-safe feature aggregation."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd


def age_days(match_date: object, as_of_date: object) -> float:
    """Return non-negative age in days from match date to as-of date."""
    match = pd.to_datetime(match_date, errors="coerce")
    as_of = pd.to_datetime(as_of_date, errors="coerce")
    if pd.isna(match) or pd.isna(as_of):
        return float("nan")
    days = (as_of - match).days
    if days < 0:
        raise ValueError(f"Future match date {match.date()} is after as-of date {as_of.date()}")
    return float(days)


def exponential_decay_weight(age_days: float, half_life_days: float) -> float:
    """Return exponential decay weight for an age and half-life."""
    if half_life_days is None or float(half_life_days) <= 0:
        raise ValueError("half_life_days must be positive")
    if pd.isna(age_days):
        return 0.0
    age = max(float(age_days), 0.0)
    return float(0.5 ** (age / float(half_life_days)))


def apply_max_age(weight: float, age_days: float, max_age_days: float | None) -> float:
    """Zero a weight when age is older than the allowed maximum."""
    if max_age_days is not None and not pd.isna(max_age_days) and float(age_days) > float(max_age_days):
        return 0.0
    return float(weight)


def normalize_weights(weights: Iterable[float]) -> np.ndarray:
    """Return weights normalized to sum to one, or zeros when total is zero."""
    arr = np.asarray(list(weights), dtype=float)
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    arr = np.clip(arr, 0.0, None)
    total = arr.sum()
    if total <= 0:
        return np.zeros_like(arr)
    return arr / total


def effective_sample_size(weights: Iterable[float]) -> float:
    """Return Kish effective sample size for non-negative weights."""
    arr = np.asarray(list(weights), dtype=float)
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    arr = np.clip(arr, 0.0, None)
    denom = float(np.square(arr).sum())
    if denom <= 0:
        return 0.0
    return float(arr.sum() ** 2 / denom)


def weighted_mean(values: Iterable[object], weights: Iterable[float]) -> float:
    """Return weighted mean, or NaN when no valid positive-weight values exist."""
    value_arr = pd.to_numeric(pd.Series(list(values)), errors="coerce").to_numpy(dtype=float)
    weight_arr = np.asarray(list(weights), dtype=float)
    mask = np.isfinite(value_arr) & np.isfinite(weight_arr) & (weight_arr > 0)
    if not mask.any():
        return float("nan")
    return float(np.average(value_arr[mask], weights=weight_arr[mask]))


def weighted_sum(values: Iterable[object], weights: Iterable[float]) -> float:
    """Return weighted sum, or NaN when no valid positive-weight values exist."""
    value_arr = pd.to_numeric(pd.Series(list(values)), errors="coerce").to_numpy(dtype=float)
    weight_arr = np.asarray(list(weights), dtype=float)
    mask = np.isfinite(value_arr) & np.isfinite(weight_arr) & (weight_arr > 0)
    if not mask.any():
        return float("nan")
    return float(np.sum(value_arr[mask] * weight_arr[mask]))


def weighted_rate(values: Iterable[object], weights: Iterable[float]) -> float:
    """Alias for weighted mean for rate-like features."""
    return weighted_mean(values, weights)


def recency_weighted_std(values: Iterable[object], weights: Iterable[float]) -> float:
    """Return weighted standard deviation, or NaN when unavailable."""
    value_arr = pd.to_numeric(pd.Series(list(values)), errors="coerce").to_numpy(dtype=float)
    weight_arr = np.asarray(list(weights), dtype=float)
    mask = np.isfinite(value_arr) & np.isfinite(weight_arr) & (weight_arr > 0)
    if not mask.any():
        return float("nan")
    mean = float(np.average(value_arr[mask], weights=weight_arr[mask]))
    variance = float(np.average(np.square(value_arr[mask] - mean), weights=weight_arr[mask]))
    return math.sqrt(max(variance, 0.0))

