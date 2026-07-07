"""Model-comparison helpers for final evaluation tables."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import pandas as pd


REQUIRED_METRIC_COLUMNS = ["log_loss", "brier_score"]
MODEL_COLUMNS = ["model_name", "model_variant"]


def _iter_named_tables(
    tables: Mapping[str, pd.DataFrame] | Sequence[pd.DataFrame],
) -> list[tuple[str, pd.DataFrame]]:
    if isinstance(tables, Mapping):
        return [(str(name), table) for name, table in tables.items() if table is not None and not table.empty]
    return [(f"model_{idx + 1}", table) for idx, table in enumerate(tables) if table is not None and not table.empty]


def _with_model_columns(table: pd.DataFrame, fallback_name: str) -> pd.DataFrame:
    out = table.copy()
    if "model_name" not in out.columns:
        out["model_name"] = fallback_name
    if "model_variant" not in out.columns:
        out["model_variant"] = out["model_name"].astype(str)
    return out


def compare_prediction_metric_tables(
    metric_tables: Mapping[str, pd.DataFrame] | Sequence[pd.DataFrame],
) -> pd.DataFrame:
    """Combine metric tables and sort by log loss then Brier score."""
    frames: list[pd.DataFrame] = []
    for fallback_name, table in _iter_named_tables(metric_tables):
        frame = _with_model_columns(table, fallback_name)
        missing = set(REQUIRED_METRIC_COLUMNS) - set(frame.columns)
        if missing:
            raise ValueError(f"Missing metric columns for {fallback_name}: {sorted(missing)}")
        frames.append(frame)
    if not frames:
        return pd.DataFrame(columns=MODEL_COLUMNS + REQUIRED_METRIC_COLUMNS)
    combined = pd.concat(frames, ignore_index=True)
    sort_cols = [col for col in ["log_loss", "brier_score", "rps"] if col in combined.columns]
    return combined.sort_values(sort_cols, ascending=True, ignore_index=True)


def summarize_model_metrics(metrics: pd.DataFrame) -> pd.DataFrame:
    """Summarize model metrics across splits for report comparison."""
    if metrics.empty:
        return pd.DataFrame(
            columns=["model_name", "model_variant", "n_splits", "n_predictions", "log_loss", "brier_score", "rps"]
        )
    missing = set(MODEL_COLUMNS + REQUIRED_METRIC_COLUMNS) - set(metrics.columns)
    if missing:
        raise ValueError(f"Missing columns for metric summary: {sorted(missing)}")
    frame = metrics.copy()
    if "split" in frame.columns and frame["split"].astype(str).eq("combined").any():
        non_combined = frame[~frame["split"].astype(str).eq("combined")].copy()
        if not non_combined.empty:
            frame = non_combined
    if "n_predictions" not in frame.columns:
        frame["n_predictions"] = 0
    summary = (
        frame.groupby(MODEL_COLUMNS, as_index=False)
        .agg(
            n_splits=("log_loss", "size"),
            n_predictions=("n_predictions", "sum"),
            log_loss=("log_loss", "mean"),
            brier_score=("brier_score", "mean"),
        )
        .sort_values(["log_loss", "brier_score"], ascending=True, ignore_index=True)
    )
    if "rps" in frame.columns:
        rps = frame.groupby(MODEL_COLUMNS, as_index=False).agg(rps=("rps", "mean"))
        summary = summary.drop(columns=["rps"], errors="ignore").merge(rps, on=MODEL_COLUMNS, how="left")
        summary = summary.sort_values(["log_loss", "brier_score", "rps"], ascending=True, ignore_index=True)
    return summary


def _combine_prediction_tables(
    prediction_tables: Mapping[str, pd.DataFrame] | Sequence[pd.DataFrame] | None,
) -> pd.DataFrame:
    if prediction_tables is None:
        return pd.DataFrame()
    frames = [_with_model_columns(table, name) for name, table in _iter_named_tables(prediction_tables)]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def build_model_comparison_table(
    metric_tables: Mapping[str, pd.DataFrame] | Sequence[pd.DataFrame],
    prediction_tables: Mapping[str, pd.DataFrame] | Sequence[pd.DataFrame] | None = None,
) -> dict[str, pd.DataFrame]:
    """Build final comparison detail, summary, and optional prediction tables."""
    metrics = compare_prediction_metric_tables(metric_tables)
    return {
        "metrics": metrics,
        "summary": summarize_model_metrics(metrics),
        "predictions": _combine_prediction_tables(prediction_tables),
    }
