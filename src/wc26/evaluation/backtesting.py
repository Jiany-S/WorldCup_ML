"""Historical backtesting utilities for protocol-compatible match models."""

from __future__ import annotations

from typing import Callable

import pandas as pd

from wc26.evaluation.metrics import score_prediction_table
from wc26.models.interface import MatchPredictionModel
from wc26.utils.parsing import parse_bool


ModelFactory = Callable[[], MatchPredictionModel]


def _actual_outcome(row: pd.Series) -> str:
    if float(row["goals_a"]) > float(row["goals_b"]):
        return "team_a_win"
    if float(row["goals_b"]) > float(row["goals_a"]):
        return "team_b_win"
    return "draw"


def chronological_split(
    matches: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    *,
    min_train_rows: int = 1,
    min_test_rows: int = 1,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split scored matches into train rows before cutoff and test rows on/after cutoff."""
    required = {"date", "team_a", "team_b", "goals_a", "goals_b"}
    missing = required - set(matches.columns)
    if missing:
        raise ValueError(f"Missing columns for chronological split: {sorted(missing)}")

    clean = matches.dropna(subset=["goals_a", "goals_b"]).copy()
    clean["date"] = pd.to_datetime(clean["date"])
    cutoff = pd.to_datetime(cutoff_date)
    train = clean[clean["date"] < cutoff].sort_values("date").reset_index(drop=True)
    test = clean[clean["date"] >= cutoff].sort_values("date").reset_index(drop=True)
    if len(train) < min_train_rows:
        raise ValueError("Chronological split produced too few training rows")
    if len(test) < min_test_rows:
        raise ValueError("Chronological split produced too few test rows")
    return train, test


def _predict_matches(model: MatchPredictionModel, matches: pd.DataFrame, split_label: str) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for row in matches.itertuples(index=False):
        context = pd.Series(row._asdict())
        neutral_site = parse_bool(context.get("neutral_site", True))
        probs = model.predict_match_outcome_probs(
            str(context["team_a"]),
            str(context["team_b"]),
            neutral_site=neutral_site,
            context=context,
        )
        lambda_a, lambda_b = model.predict_score_rates(
            str(context["team_a"]),
            str(context["team_b"]),
            neutral_site=neutral_site,
            context=context,
        )
        rows.append(
            {
                "split": split_label,
                "date": context.get("date"),
                "competition": context.get("competition"),
                "team_a": context["team_a"],
                "team_b": context["team_b"],
                "actual_outcome": _actual_outcome(context),
                "lambda_a": lambda_a,
                "lambda_b": lambda_b,
                "p_team_a_win": probs["team_a_win"],
                "p_draw": probs["draw"],
                "p_team_b_win": probs["team_b_win"],
            }
        )
    return pd.DataFrame(rows)


def run_chronological_backtest(
    matches: pd.DataFrame,
    model_factory: ModelFactory,
    cutoff_dates: list[str | pd.Timestamp],
) -> dict[str, pd.DataFrame]:
    """Run one or more chronological backtests and return predictions plus metrics."""
    if not cutoff_dates:
        raise ValueError("At least one cutoff date is required")

    prediction_frames: list[pd.DataFrame] = []
    metric_rows: list[pd.DataFrame] = []
    for cutoff in cutoff_dates:
        train, test = chronological_split(matches, cutoff)
        model = model_factory().fit(train)
        predictions = _predict_matches(model, test, split_label=str(pd.to_datetime(cutoff).date()))
        metrics = score_prediction_table(predictions)
        metrics.insert(0, "split", str(pd.to_datetime(cutoff).date()))
        metrics.insert(1, "train_rows", len(train))
        metric_rows.append(metrics)
        prediction_frames.append(predictions)

    combined_predictions = pd.concat(prediction_frames, ignore_index=True)
    combined_metrics = score_prediction_table(combined_predictions)
    combined_metrics.insert(0, "split", "combined")
    combined_metrics.insert(1, "train_rows", 0)
    metric_rows.append(combined_metrics)
    return {
        "predictions": combined_predictions,
        "metrics": pd.concat(metric_rows, ignore_index=True),
    }


def run_rolling_origin_backtest(
    matches: pd.DataFrame,
    model_factory: ModelFactory,
    cutoff_dates: list[str | pd.Timestamp],
) -> dict[str, pd.DataFrame]:
    """Run rolling-origin backtests across multiple chronological cutoffs."""
    return run_chronological_backtest(matches, model_factory, cutoff_dates)


def leave_one_tournament_out_backtest(
    matches: pd.DataFrame,
    model_factory: ModelFactory,
    tournament: str,
    *,
    tournament_col: str = "competition",
) -> dict[str, pd.DataFrame]:
    """Train outside one tournament and evaluate only on the held-out tournament."""
    if tournament_col not in matches.columns:
        raise ValueError(f"Missing tournament column: {tournament_col}")
    train = matches[matches[tournament_col] != tournament].dropna(subset=["goals_a", "goals_b"]).copy()
    test = matches[matches[tournament_col] == tournament].dropna(subset=["goals_a", "goals_b"]).copy()
    if train.empty:
        raise ValueError("Leave-one-tournament split produced no training rows")
    if test.empty:
        raise ValueError("Leave-one-tournament split produced no test rows")

    model = model_factory().fit(train)
    predictions = _predict_matches(model, test.sort_values("date").reset_index(drop=True), split_label=tournament)
    metrics = score_prediction_table(predictions)
    metrics.insert(0, "split", tournament)
    metrics.insert(1, "train_rows", len(train))
    metrics.insert(2, "test_rows", len(test))
    return {"predictions": predictions, "metrics": metrics}
