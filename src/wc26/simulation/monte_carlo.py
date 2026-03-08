"""Monte Carlo tournament simulation skeleton."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from wc26.simulation.rules_2026 import advance_from_groups, apply_match_result, empty_group_table, rank_group_table


def _sample_goals_from_rates(lambda_a: float, lambda_b: float, rng: np.random.Generator) -> tuple[int, int]:
    return int(rng.poisson(lambda_a)), int(rng.poisson(lambda_b))


def _sample_goals_from_outcome_probs(
    p_team_a_win: float,
    p_draw: float,
    p_team_b_win: float,
    rng: np.random.Generator,
) -> tuple[int, int]:
    outcome = rng.choice(["a", "d", "b"], p=[p_team_a_win, p_draw, p_team_b_win])
    if outcome == "a":
        return 1, 0
    if outcome == "b":
        return 0, 1
    return 1, 1


def _resolve_fixture_goals(row: pd.Series, rng: np.random.Generator) -> tuple[int, int]:
    if {"lambda_a", "lambda_b"}.issubset(row.index):
        return _sample_goals_from_rates(float(row["lambda_a"]), float(row["lambda_b"]), rng)
    if {"p_team_a_win", "p_draw", "p_team_b_win"}.issubset(row.index):
        return _sample_goals_from_outcome_probs(
            p_team_a_win=float(row["p_team_a_win"]),
            p_draw=float(row["p_draw"]),
            p_team_b_win=float(row["p_team_b_win"]),
            rng=rng,
        )
    raise ValueError("Fixtures must include either lambda_a/lambda_b or p_team_a_win/p_draw/p_team_b_win columns")


def simulate_group_stage(fixtures: pd.DataFrame, rng: np.random.Generator | None = None) -> dict[str, pd.DataFrame]:
    """Simulate group standings from fixture probabilities or score rates."""
    required = {"group", "team_a", "team_b"}
    missing = required - set(fixtures.columns)
    if missing:
        raise ValueError(f"Missing fixture columns: {sorted(missing)}")

    rng = rng or np.random.default_rng()
    group_tables: dict[str, pd.DataFrame] = {}

    for group, group_df in fixtures.groupby("group"):
        teams = sorted(set(group_df["team_a"]).union(set(group_df["team_b"])))
        group_tables[group] = empty_group_table(teams)

    for row in fixtures.itertuples(index=False):
        goals_a, goals_b = _resolve_fixture_goals(pd.Series(row._asdict()), rng=rng)
        group_tables[row.group] = apply_match_result(
            group_tables[row.group], team_a=row.team_a, team_b=row.team_b, goals_a=goals_a, goals_b=goals_b
        )

    return {group: rank_group_table(table) for group, table in group_tables.items()}


def simulate_tournament(
    fixtures: pd.DataFrame,
    n_sims: int = 200,
    rng_seed: int = 42,
) -> dict[str, Any]:
    """Run tournament-level Monte Carlo simulation.

    Current Sprint 1 scope returns group-stage qualification rates.
    Knockout bracket progression is intentionally left as a placeholder.
    """
    rng = np.random.default_rng(rng_seed)
    teams = sorted(set(fixtures["team_a"]).union(set(fixtures["team_b"])))
    qualification_counts = {team: 0 for team in teams}
    last_advancers: dict[str, pd.DataFrame] | None = None

    for _ in range(n_sims):
        ranked_groups = simulate_group_stage(fixtures, rng=rng)
        advancers = advance_from_groups(ranked_groups)
        last_advancers = advancers
        qualified_teams = set(advancers["top_two"]["team"]).union(set(advancers["best_third"]["team"]))
        for team in qualified_teams:
            qualification_counts[team] += 1

    qual_df = pd.DataFrame(
        {
            "team": list(qualification_counts.keys()),
            "qualify_rate": [count / n_sims for count in qualification_counts.values()],
        }
    ).sort_values("qualify_rate", ascending=False, ignore_index=True)

    return {
        "qualification_rates": qual_df,
        "last_advancers": last_advancers,
        "knockout_placeholder": "TODO: map best-third combinations into full round-of-32 bracket",
    }
