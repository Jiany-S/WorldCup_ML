"""Simulation output schemas and diagnostics."""

from __future__ import annotations

from typing import Any

import pandas as pd


STAGE_RATE_COLUMNS = [
    "team",
    "qualify_rate",
    "reach_round_of_16_rate",
    "reach_quarter_final_rate",
    "reach_semi_final_rate",
    "reach_final_rate",
    "champion_rate",
]


def validate_stage_rates(stage_rates: pd.DataFrame) -> None:
    """Validate stable stage-rate columns and monotonic advancement probabilities."""
    missing = set(STAGE_RATE_COLUMNS) - set(stage_rates.columns)
    if missing:
        raise ValueError(f"Missing stage-rate columns: {sorted(missing)}")
    rates = stage_rates[STAGE_RATE_COLUMNS[1:]].astype(float)
    if ((rates < 0) | (rates > 1)).any().any():
        raise ValueError("Stage rates must be between 0 and 1")
    ordered = STAGE_RATE_COLUMNS[1:]
    for left, right in zip(ordered, ordered[1:]):
        if (stage_rates[left].astype(float) + 1e-12 < stage_rates[right].astype(float)).any():
            raise ValueError(f"Stage rates must be monotonic: {left} >= {right}")


def validate_champion_rates(champion_rates: pd.DataFrame, *, require_full_tournament: bool = True) -> None:
    """Validate champion-rate output from full tournament simulations."""
    missing = {"team", "champion_rate"} - set(champion_rates.columns)
    if missing:
        raise ValueError(f"Missing champion-rate columns: {sorted(missing)}")
    rates = champion_rates["champion_rate"].astype(float)
    if ((rates < 0) | (rates > 1)).any():
        raise ValueError("Champion rates must be between 0 and 1")
    total = float(rates.sum())
    if require_full_tournament and abs(total - 1.0) > 1e-9:
        raise ValueError("Champion rates must sum to 1 for full tournament simulations")


def simulation_diagnostics(
    stage_rates: pd.DataFrame,
    champion_rates: pd.DataFrame,
    *,
    full_tournament: bool,
) -> dict[str, Any]:
    """Return basic simulation sanity diagnostics."""
    validate_stage_rates(stage_rates)
    validate_champion_rates(champion_rates, require_full_tournament=full_tournament)
    return {
        "n_teams": int(len(stage_rates)),
        "qualify_rate_sum": float(stage_rates["qualify_rate"].sum()),
        "champion_rate_sum": float(champion_rates["champion_rate"].sum()),
        "full_tournament": bool(full_tournament),
        "monotonic_stage_rates": True,
        "upset_rate_note": "Upset-rate diagnostics require pre-match ratings and are planned as a later extension.",
    }
