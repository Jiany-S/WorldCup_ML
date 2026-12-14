"""Reusable scoring metrics for match-outcome predictions."""

from __future__ import annotations

import math
from typing import Iterable

import pandas as pd


PROBABILITY_COLUMNS = ["p_team_a_win", "p_draw", "p_team_b_win"]
OUTCOMES = ["team_a_win", "draw", "team_b_win"]


def validate_probability_columns(predictions: pd.DataFrame, tolerance: float = 1e-6) -> None:
    """Validate probability columns on a model-predictions table."""
    missing = set(PROBABILITY_COLUMNS) - set(predictions.columns)
    if missing:
        raise ValueError(f"Missing probability columns: {sorted(missing)}")
    probs = predictions[PROBABILITY_COLUMNS].astype(float)
    if probs.isna().any().any() or ((probs < 0) | (probs > 1)).any().any():
        raise ValueError("Prediction probabilities must be between 0 and 1")
    bad_sum = (probs.sum(axis=1) - 1.0).abs() > tolerance
    if bad_sum.any():
        raise ValueError("Prediction probabilities must sum to 1")


def log_loss(predictions: pd.DataFrame, actual_col: str = "actual_outcome") -> float:
    """Compute multiclass log loss for team-a win/draw/team-b win predictions."""
    validate_probability_columns(predictions)
    if actual_col not in predictions.columns:
        raise ValueError(f"Missing actual outcome column: {actual_col}")
    losses: list[float] = []
    for row in predictions.itertuples(index=False):
        actual = getattr(row, actual_col)
        if actual not in OUTCOMES:
            raise ValueError(f"Unknown actual outcome: {actual}")
        prob = getattr(row, f"p_{actual}")
        losses.append(-math.log(max(min(float(prob), 1 - 1e-12), 1e-12)))
    if not losses:
        raise ValueError("Cannot score an empty prediction table")
    return sum(losses) / len(losses)


def brier_score(predictions: pd.DataFrame, actual_col: str = "actual_outcome") -> float:
    """Compute multiclass Brier score for outcome probabilities."""
    validate_probability_columns(predictions)
    if actual_col not in predictions.columns:
        raise ValueError(f"Missing actual outcome column: {actual_col}")
    scores: list[float] = []
    for row in predictions.itertuples(index=False):
        actual = getattr(row, actual_col)
        if actual not in OUTCOMES:
            raise ValueError(f"Unknown actual outcome: {actual}")
        scores.append(
            sum((float(getattr(row, f"p_{outcome}")) - (1.0 if actual == outcome else 0.0)) ** 2 for outcome in OUTCOMES)
        )
    if not scores:
        raise ValueError("Cannot score an empty prediction table")
    return sum(scores) / len(scores)


def ranked_probability_score(predictions: pd.DataFrame, actual_col: str = "actual_outcome") -> float:
    """Compute ranked probability score for ordered 1X2 outcomes.

    Outcome order is team-a win, draw, team-b win. RPS compares cumulative
    predicted probabilities with cumulative one-hot actual outcomes and is a
    proper score for ordered categorical predictions.
    """
    validate_probability_columns(predictions)
    if actual_col not in predictions.columns:
        raise ValueError(f"Missing actual outcome column: {actual_col}")
    scores: list[float] = []
    for row in predictions.itertuples(index=False):
        actual = getattr(row, actual_col)
        if actual not in OUTCOMES:
            raise ValueError(f"Unknown actual outcome: {actual}")
        pred_cumulative = []
        actual_cumulative = []
        pred_running = 0.0
        actual_running = 0.0
        for outcome in OUTCOMES[:-1]:
            pred_running += float(getattr(row, f"p_{outcome}"))
            actual_running += 1.0 if actual == outcome else 0.0
            pred_cumulative.append(pred_running)
            actual_cumulative.append(actual_running)
        scores.append(sum((p - a) ** 2 for p, a in zip(pred_cumulative, actual_cumulative)) / (len(OUTCOMES) - 1))
    if not scores:
        raise ValueError("Cannot score an empty prediction table")
    return sum(scores) / len(scores)


def score_prediction_table(predictions: pd.DataFrame, actual_col: str = "actual_outcome") -> pd.DataFrame:
    """Return a one-row metric table for a model-predictions table."""
    return pd.DataFrame(
        [
            {
                "n_predictions": len(predictions),
                "log_loss": log_loss(predictions, actual_col=actual_col),
                "brier_score": brier_score(predictions, actual_col=actual_col),
                "rps": ranked_probability_score(predictions, actual_col=actual_col),
            }
        ]
    )
