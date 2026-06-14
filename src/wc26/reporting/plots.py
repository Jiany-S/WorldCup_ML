"""Matplotlib plotting helpers for final report artifacts."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def _plt():
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise ImportError("Reporting plots require matplotlib. Install it to generate report figures.") from exc
    return plt


def _prepare_output(path: str | Path) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def champion_probability_bar_plot(champion_rates: pd.DataFrame, output_path: str | Path, top_n: int = 10) -> Path:
    """Write a horizontal champion-probability bar plot."""
    from wc26.reporting.tables import champion_probability_table

    plt = _plt()
    table = champion_probability_table(champion_rates, top_n=top_n).sort_values("champion_rate")
    out = _prepare_output(output_path)
    fig, ax = plt.subplots(figsize=(8, max(4, 0.35 * len(table))))
    ax.barh(table["team"], table["champion_rate"])
    ax.set_xlabel("Champion probability")
    ax.set_title(f"Top {len(table)} Champion Probabilities")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def calibration_plot(calibration: pd.DataFrame, output_path: str | Path, title: str = "Calibration") -> Path:
    """Write a calibration plot from binned prediction frequencies."""
    required = {"predicted_mean", "observed_frequency"}
    missing = required - set(calibration.columns)
    if missing:
        raise ValueError(f"Missing calibration columns: {sorted(missing)}")
    plt = _plt()
    out = _prepare_output(output_path)
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot([0, 1], [0, 1], linestyle="--", color="0.5", label="perfect")
    ax.plot(calibration["predicted_mean"], calibration["observed_frequency"], marker="o", label="observed")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Observed frequency")
    ax.set_title(title)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def stage_probability_plot(
    stage_rates: pd.DataFrame,
    output_path: str | Path,
    stage_col: str = "reach_final_rate",
    top_n: int = 10,
) -> Path:
    """Write a horizontal bar plot for a stage probability column."""
    from wc26.reporting.tables import top_stage_probability_table

    plt = _plt()
    table = top_stage_probability_table(stage_rates, stage_col=stage_col, top_n=top_n).sort_values(stage_col)
    out = _prepare_output(output_path)
    fig, ax = plt.subplots(figsize=(8, max(4, 0.35 * len(table))))
    ax.barh(table["team"], table[stage_col])
    ax.set_xlabel(stage_col.replace("_", " "))
    ax.set_title(f"Top {len(table)} {stage_col.replace('_', ' ')}")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out
