"""Optional in-game dynamic match simulation."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.simulation.monte_carlo import (
    DEFAULT_PENALTY_MAX_PROBABILITY,
    DEFAULT_PENALTY_MIN_PROBABILITY,
    DEFAULT_PENALTY_STRENGTH_ALPHA,
    penalty_shootout_probability,
)
from wc26.utils.parsing import parse_bool


def simulate_dynamic_match(
    team_a: str,
    team_b: str,
    model: DynamicStrengthModel,
    *,
    context: pd.Series | dict[str, Any] | None = None,
    rng: np.random.Generator,
    knockout: bool = False,
    minute_step: int = 5,
    extra_time: bool = True,
    penalties: bool = True,
    state: dict[str, Any] | None = None,
    include_trace: bool = False,
    neutral_site: bool | None = None,
    penalty_strength_alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    penalty_min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    penalty_max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
) -> dict[str, Any]:
    """Simulate a match in minute chunks using dynamic score rates."""
    if minute_step <= 0 or 90 % minute_step != 0:
        raise ValueError("minute_step must be a positive divisor of 90")
    ctx = dict(context) if isinstance(context, dict) else context.to_dict() if isinstance(context, pd.Series) else {}
    if state:
        ctx.update(state.get("context", {}))
    is_neutral = parse_bool(ctx.get("neutral_site", True)) if neutral_site is None else bool(neutral_site)
    lambda_a, lambda_b = model.predict_score_rates(team_a, team_b, neutral_site=is_neutral, context=ctx)
    goals_a, goals_b, xg_a, xg_b, shots_a, shots_b, trace = _simulate_period(
        lambda_a,
        lambda_b,
        minutes=90,
        minute_step=minute_step,
        rng=rng,
        start_minute=0,
        include_trace=include_trace,
    )
    regular_goals_a = goals_a
    regular_goals_b = goals_b
    extra_goals_a = 0
    extra_goals_b = 0
    decided_by = "regular_time"
    if knockout and goals_a == goals_b and extra_time:
        ea, eb, exga, exgb, esa, esb, extra_trace = _simulate_period(
            lambda_a * 0.32,
            lambda_b * 0.32,
            minutes=30,
            minute_step=minute_step,
            rng=rng,
            start_minute=90,
            include_trace=include_trace,
        )
        extra_goals_a, extra_goals_b = ea, eb
        goals_a += ea
        goals_b += eb
        xg_a += exga
        xg_b += exgb
        shots_a += esa
        shots_b += esb
        trace.extend(extra_trace)
        decided_by = "extra_time"
    if knockout and goals_a == goals_b and penalties:
        p_a = _penalty_probability(
            lambda_a,
            lambda_b,
            alpha=penalty_strength_alpha,
            min_probability=penalty_min_probability,
            max_probability=penalty_max_probability,
        )
        winner = str(rng.choice([team_a, team_b], p=[p_a, 1.0 - p_a]))
        loser = team_b if winner == team_a else team_a
        decided_by = "penalties"
    elif goals_a > goals_b:
        winner, loser = team_a, team_b
    elif goals_b > goals_a:
        winner, loser = team_b, team_a
    else:
        winner, loser = None, None
    shots_on_target_a = int(rng.binomial(max(shots_a, 0), 0.36))
    shots_on_target_b = int(rng.binomial(max(shots_b, 0), 0.36))
    dominance_total = max(xg_a + xg_b, 1e-9)
    return {
        "team_a": team_a,
        "team_b": team_b,
        "lambda_a": float(lambda_a),
        "lambda_b": float(lambda_b),
        "neutral_site": is_neutral,
        "goals_a": int(goals_a),
        "goals_b": int(goals_b),
        "regular_goals_a": int(regular_goals_a),
        "regular_goals_b": int(regular_goals_b),
        "extra_goals_a": int(extra_goals_a),
        "extra_goals_b": int(extra_goals_b),
        "xg_a": float(xg_a),
        "xg_b": float(xg_b),
        "shots_a": int(shots_a),
        "shots_b": int(shots_b),
        "shots_on_target_a": shots_on_target_a,
        "shots_on_target_b": shots_on_target_b,
        "dominance_a": float(xg_a / dominance_total),
        "dominance_b": float(xg_b / dominance_total),
        "winner": winner,
        "loser": loser,
        "decided_by": decided_by if winner is not None else "draw",
        "game_state_trace": trace if include_trace else None,
        "state_update_payload": {
            team_a: {"goals_for": goals_a, "goals_against": goals_b, "xg_for": xg_a, "xg_against": xg_b, "shots_for": shots_a, "shots_against": shots_b},
            team_b: {"goals_for": goals_b, "goals_against": goals_a, "xg_for": xg_b, "xg_against": xg_a, "shots_for": shots_b, "shots_against": shots_a},
        },
    }


def _simulate_period(
    lambda_a: float,
    lambda_b: float,
    *,
    minutes: int,
    minute_step: int,
    rng: np.random.Generator,
    start_minute: int,
    include_trace: bool,
) -> tuple[int, int, float, float, int, int, list[dict[str, Any]]]:
    goals_a = 0
    goals_b = 0
    xg_a = 0.0
    xg_b = 0.0
    shots_a = 0
    shots_b = 0
    trace: list[dict[str, Any]] = []
    chunks = minutes // minute_step
    for chunk in range(chunks):
        minute = start_minute + (chunk + 1) * minute_step
        late = minute >= 70
        state_edge = goals_a - goals_b
        risk_a = 1.12 if late and state_edge < 0 else 0.94 if late and state_edge > 0 else 1.0
        risk_b = 1.12 if late and state_edge > 0 else 0.94 if late and state_edge < 0 else 1.0
        fatigue = 0.96 if minute >= 75 else 1.0
        chunk_xg_a = max(lambda_a * minute_step / 90.0 * risk_a * fatigue, 0.0)
        chunk_xg_b = max(lambda_b * minute_step / 90.0 * risk_b * fatigue, 0.0)
        ga = int(rng.poisson(chunk_xg_a))
        gb = int(rng.poisson(chunk_xg_b))
        goals_a += ga
        goals_b += gb
        xg_a += chunk_xg_a
        xg_b += chunk_xg_b
        shots_a += int(rng.poisson(max(chunk_xg_a * 8.0, 0.1)))
        shots_b += int(rng.poisson(max(chunk_xg_b * 8.0, 0.1)))
        if include_trace:
            trace.append({"minute": minute, "goals_a": goals_a, "goals_b": goals_b, "xg_a": xg_a, "xg_b": xg_b})
    return goals_a, goals_b, xg_a, xg_b, shots_a, shots_b, trace


def _penalty_probability(
    lambda_a: float,
    lambda_b: float,
    *,
    alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
) -> float:
    return penalty_shootout_probability(
        lambda_a,
        lambda_b,
        alpha=alpha,
        min_probability=min_probability,
        max_probability=max_probability,
    )
