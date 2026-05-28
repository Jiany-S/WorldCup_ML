"""Lightweight baseline-model evaluation helpers."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from wc26.models.baseline import BaselinePoissonModel
from wc26.utils.parsing import parse_bool


def _actual_outcome(row: pd.Series) -> str:
    if float(row["goals_a"]) > float(row["goals_b"]):
        return "team_a_win"
    if float(row["goals_b"]) > float(row["goals_a"]):
        return "team_b_win"
    return "draw"


def evaluate_outcome_probabilities(
    matches: pd.DataFrame,
    *,
    holdout_rows: int = 5,
    neutral_site_default: bool = True,
) -> dict[str, Any]:
    """Fit on earlier rows and evaluate outcome probabilities on a small holdout split."""
    required = {"team_a", "team_b", "goals_a", "goals_b"}
    missing = required - set(matches.columns)
    if missing:
        raise ValueError(f"Missing columns for evaluation: {sorted(missing)}")

    clean = matches.dropna(subset=["goals_a", "goals_b"]).copy()
    if len(clean) < 3:
        raise ValueError("Need at least three scored matches for evaluation")

    split_index = max(1, len(clean) - holdout_rows)
    train = clean.iloc[:split_index]
    holdout = clean.iloc[split_index:]
    if holdout.empty:
        raise ValueError("Holdout split is empty; increase input data or reduce holdout_rows")

    model = BaselinePoissonModel().fit(train)
    prediction_rows: list[dict[str, Any]] = []
    log_losses: list[float] = []
    brier_scores: list[float] = []

    for row in holdout.itertuples(index=False):
        neutral_site = parse_bool(getattr(row, "neutral_site", neutral_site_default))
        probs = model.predict_match_outcome_probs(row.team_a, row.team_b, neutral_site=neutral_site)
        actual = _actual_outcome(pd.Series(row._asdict()))
        actual_vector = {
            "team_a_win": 1.0 if actual == "team_a_win" else 0.0,
            "draw": 1.0 if actual == "draw" else 0.0,
            "team_b_win": 1.0 if actual == "team_b_win" else 0.0,
        }
        clipped_actual_prob = max(min(probs[actual], 1 - 1e-12), 1e-12)
        log_losses.append(-math.log(clipped_actual_prob))
        brier_scores.append(
            sum((probs[outcome] - actual_vector[outcome]) ** 2 for outcome in actual_vector)
        )
        prediction_rows.append(
            {
                "team_a": row.team_a,
                "team_b": row.team_b,
                "actual_outcome": actual,
                "p_team_a_win": probs["team_a_win"],
                "p_draw": probs["draw"],
                "p_team_b_win": probs["team_b_win"],
            }
        )

    return {
        "train_rows": len(train),
        "holdout_rows": len(holdout),
        "log_loss": sum(log_losses) / len(log_losses),
        "brier_score": sum(brier_scores) / len(brier_scores),
        "predictions": pd.DataFrame(prediction_rows),
        "note": "Smoke-level evaluation only; useful for sanity checks, not production validation.",
    }
