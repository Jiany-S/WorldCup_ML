"""Convert model probabilities into model-derived fair odds."""

from __future__ import annotations

import numpy as np
import pandas as pd

ODDS_COLUMNS = [
    "fixture_id",
    "team_a",
    "team_b",
    "p_team_a_win",
    "p_draw",
    "p_team_b_win",
    "fair_decimal_team_a",
    "fair_decimal_draw",
    "fair_decimal_team_b",
    "fair_american_team_a",
    "fair_american_draw",
    "fair_american_team_b",
    "with_margin_decimal_team_a",
    "with_margin_decimal_draw",
    "with_margin_decimal_team_b",
    "model_variant",
    "margin_pct",
]


def probability_to_decimal(probability: float) -> float:
    """Return fair decimal odds from probability."""
    p = max(float(probability), 1e-9)
    return 1.0 / p


def decimal_to_american(decimal_odds: float) -> int:
    """Convert decimal odds to American odds."""
    dec = float(decimal_odds)
    if dec >= 2.0:
        return int(round((dec - 1.0) * 100))
    return int(round(-100 / max(dec - 1.0, 1e-9)))


def build_fair_odds(predictions: pd.DataFrame, *, margin_pct: float = 0.0) -> pd.DataFrame:
    """Build fair and synthetic margin-adjusted odds from prediction probabilities."""
    rows = []
    overround = 1.0 + float(margin_pct) / 100.0
    for row in predictions.to_dict("records"):
        probs = {
            "team_a": _prob(row.get("p_team_a_win")),
            "draw": _prob(row.get("p_draw")),
            "team_b": _prob(row.get("p_team_b_win")),
        }
        fair = {key: probability_to_decimal(value) for key, value in probs.items()}
        margin = {key: probability_to_decimal(min(value * overround, 0.999999)) for key, value in probs.items()}
        rows.append(
            {
                "fixture_id": row.get("fixture_id"),
                "team_a": row.get("team_a"),
                "team_b": row.get("team_b"),
                "p_team_a_win": probs["team_a"],
                "p_draw": probs["draw"],
                "p_team_b_win": probs["team_b"],
                "fair_decimal_team_a": fair["team_a"],
                "fair_decimal_draw": fair["draw"],
                "fair_decimal_team_b": fair["team_b"],
                "fair_american_team_a": decimal_to_american(fair["team_a"]),
                "fair_american_draw": decimal_to_american(fair["draw"]),
                "fair_american_team_b": decimal_to_american(fair["team_b"]),
                "with_margin_decimal_team_a": margin["team_a"],
                "with_margin_decimal_draw": margin["draw"],
                "with_margin_decimal_team_b": margin["team_b"],
                "model_variant": row.get("model_variant"),
                "margin_pct": float(margin_pct),
            }
        )
    return pd.DataFrame(rows, columns=ODDS_COLUMNS)


def _prob(value: object) -> float:
    parsed = pd.to_numeric(value, errors="coerce")
    if pd.isna(parsed):
        return 1e-9
    return float(np.clip(parsed, 1e-9, 0.999999))
