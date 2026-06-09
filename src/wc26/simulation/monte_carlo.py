"""Monte Carlo tournament simulation skeleton."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from wc26.models.interface import MatchPredictionModel
from wc26.simulation.outputs import simulation_diagnostics
from wc26.simulation.rules_2026 import (
    advance_from_groups,
    apply_match_result,
    build_full_knockout_bracket,
    empty_group_table,
    rank_group_table,
)
from wc26.utils.parsing import parse_bool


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


def _fixture_goals_from_model(
    row: pd.Series,
    model: MatchPredictionModel,
    rng: np.random.Generator,
) -> tuple[int, int]:
    lambda_a, lambda_b = _predict_score_rates(
        model,
        str(row["team_a"]),
        str(row["team_b"]),
        neutral_site=parse_bool(row.get("neutral_site", True)),
        context=row,
    )
    return _sample_goals_from_rates(lambda_a, lambda_b, rng)


def _predict_score_rates(
    model: MatchPredictionModel,
    team_a: str,
    team_b: str,
    *,
    neutral_site: bool,
    context: pd.Series,
) -> tuple[float, float]:
    try:
        return model.predict_score_rates(team_a, team_b, neutral_site=neutral_site, context=context)
    except TypeError as exc:
        if "context" not in str(exc):
            raise
        return model.predict_score_rates(team_a, team_b, neutral_site=neutral_site)


def _has_fixture_prediction_columns(row: pd.Series) -> bool:
    return {"lambda_a", "lambda_b"}.issubset(row.index) or {
        "p_team_a_win",
        "p_draw",
        "p_team_b_win",
    }.issubset(row.index)


def _penalty_winner(
    team_a: str,
    team_b: str,
    lambda_a: float,
    lambda_b: float,
    rng: np.random.Generator,
) -> tuple[str, str]:
    total = max(lambda_a + lambda_b, 1e-9)
    winner = str(rng.choice([team_a, team_b], p=[lambda_a / total, lambda_b / total]))
    loser = team_b if winner == team_a else team_a
    return winner, loser


def _simulate_knockout_match(
    match_row: pd.Series,
    model: MatchPredictionModel,
    rng: np.random.Generator,
) -> dict[str, Any]:
    team_a = str(match_row["team_a"])
    team_b = str(match_row["team_b"])
    lambda_a, lambda_b = _predict_score_rates(model, team_a, team_b, neutral_site=True, context=match_row)
    regular_goals_a, regular_goals_b = _sample_goals_from_rates(lambda_a, lambda_b, rng)
    extra_goals_a = 0
    extra_goals_b = 0
    decided_by = "regular_time"

    total_goals_a = regular_goals_a
    total_goals_b = regular_goals_b
    if total_goals_a == total_goals_b:
        extra_goals_a, extra_goals_b = _sample_goals_from_rates(lambda_a / 3.0, lambda_b / 3.0, rng)
        total_goals_a += extra_goals_a
        total_goals_b += extra_goals_b
        decided_by = "extra_time"

    if total_goals_a == total_goals_b:
        winner, loser = _penalty_winner(team_a, team_b, lambda_a, lambda_b, rng)
        decided_by = "penalties"
    elif total_goals_a > total_goals_b:
        winner, loser = team_a, team_b
    else:
        winner, loser = team_b, team_a

    return {
        "match_no": int(match_row["match_no"]),
        "stage": str(match_row["stage"]),
        "date": str(match_row["date"]),
        "venue": str(match_row["venue"]),
        "team_a": team_a,
        "team_b": team_b,
        "regular_goals_a": regular_goals_a,
        "regular_goals_b": regular_goals_b,
        "extra_goals_a": extra_goals_a,
        "extra_goals_b": extra_goals_b,
        "goals_a": total_goals_a,
        "goals_b": total_goals_b,
        "winner": winner,
        "loser": loser,
        "decided_by": decided_by,
    }


def simulate_knockout_bracket(
    bracket: pd.DataFrame,
    model: MatchPredictionModel,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Simulate a full knockout bracket from the round of 32 to the final."""
    match_rows = bracket.sort_values("match_no").reset_index(drop=True)
    outcomes: dict[int, dict[str, Any]] = {}

    for row in match_rows.itertuples(index=False):
        current = pd.Series(row._asdict())
        team_a = current["team_a"]
        team_b = current["team_b"]

        if team_a is None or pd.isna(team_a):
            source_match = int(str(current["team_a_slot"])[1:])
            source_outcome = outcomes[source_match]
            team_a = source_outcome["winner"] if str(current["team_a_slot"]).startswith("W") else source_outcome["loser"]
            current["team_a"] = team_a

        if team_b is None or pd.isna(team_b):
            source_match = int(str(current["team_b_slot"])[1:])
            source_outcome = outcomes[source_match]
            team_b = source_outcome["winner"] if str(current["team_b_slot"]).startswith("W") else source_outcome["loser"]
            current["team_b"] = team_b

        outcomes[int(current["match_no"])] = _simulate_knockout_match(current, model=model, rng=rng)

    return pd.DataFrame([outcomes[match_no] for match_no in sorted(outcomes)]).reset_index(drop=True)


def simulate_group_stage(
    fixtures: pd.DataFrame,
    rng: np.random.Generator | None = None,
    model: MatchPredictionModel | None = None,
) -> dict[str, pd.DataFrame]:
    """Simulate group standings from fixture probabilities or score rates."""
    required = {"group", "team_a", "team_b"}
    missing = required - set(fixtures.columns)
    if missing:
        raise ValueError(f"Missing fixture columns: {sorted(missing)}")

    rng = rng or np.random.default_rng()
    group_tables: dict[str, pd.DataFrame] = {}
    group_results: dict[str, list[dict[str, Any]]] = {}

    for group, group_df in fixtures.groupby("group"):
        teams = sorted(set(group_df["team_a"]).union(set(group_df["team_b"])))
        group_tables[group] = empty_group_table(teams)
        group_results[group] = []

    for row in fixtures.itertuples(index=False):
        row_series = pd.Series(row._asdict())
        if _has_fixture_prediction_columns(row_series):
            goals_a, goals_b = _resolve_fixture_goals(row_series, rng=rng)
        elif model is not None:
            goals_a, goals_b = _fixture_goals_from_model(row_series, model=model, rng=rng)
        else:
            goals_a, goals_b = _resolve_fixture_goals(row_series, rng=rng)
        group_tables[row.group] = apply_match_result(
            group_tables[row.group], team_a=row.team_a, team_b=row.team_b, goals_a=goals_a, goals_b=goals_b
        )
        group_results[row.group].append(
            {
                "team_a": row.team_a,
                "team_b": row.team_b,
                "goals_a": goals_a,
                "goals_b": goals_b,
            }
        )

    return {
        group: rank_group_table(table, group_results=pd.DataFrame(group_results[group]))
        for group, table in group_tables.items()
    }


def simulate_tournament(
    fixtures: pd.DataFrame,
    n_sims: int = 200,
    rng_seed: int = 42,
    model: MatchPredictionModel | None = None,
) -> dict[str, Any]:
    """Run tournament-level Monte Carlo simulation.

    Full-tournament simulations use the official 2026 knockout path when a full
    12-group bracket can be formed and a baseline model is available.
    """
    if n_sims <= 0:
        raise ValueError("n_sims must be positive")

    rng = np.random.default_rng(rng_seed)
    teams = sorted(set(fixtures["team_a"]).union(set(fixtures["team_b"])))
    qualification_counts = {team: 0 for team in teams}
    reach_round_of_16_counts = {team: 0 for team in teams}
    reach_quarter_final_counts = {team: 0 for team in teams}
    reach_semi_final_counts = {team: 0 for team in teams}
    reach_final_counts = {team: 0 for team in teams}
    champion_counts = {team: 0 for team in teams}
    last_advancers: dict[str, pd.DataFrame] | None = None
    last_knockout_results: pd.DataFrame | None = None
    last_full_bracket: pd.DataFrame | None = None

    for _ in range(n_sims):
        ranked_groups = simulate_group_stage(fixtures, rng=rng, model=model)
        advancers = advance_from_groups(ranked_groups)
        last_advancers = advancers
        qualified_teams = set(advancers["top_two"]["team"]).union(set(advancers["best_third"]["team"]))
        for team in qualified_teams:
            qualification_counts[team] += 1

        if model is not None and len(advancers["top_two"]) >= 24 and len(advancers["best_third"]) >= 8:
            full_bracket = build_full_knockout_bracket(advancers)
            knockout_results = simulate_knockout_bracket(full_bracket, model=model, rng=rng)
            last_knockout_results = knockout_results
            last_full_bracket = full_bracket
            for result in knockout_results.itertuples(index=False):
                if result.stage == "round_of_32":
                    reach_round_of_16_counts[result.winner] += 1
                elif result.stage == "round_of_16":
                    reach_quarter_final_counts[result.winner] += 1
                elif result.stage == "quarter_final":
                    reach_semi_final_counts[result.winner] += 1
                elif result.stage == "semi_final":
                    reach_final_counts[result.winner] += 1
                elif result.stage == "final":
                    champion_counts[result.winner] += 1

    qual_df = pd.DataFrame(
        {
            "team": list(qualification_counts.keys()),
            "qualify_rate": [count / n_sims for count in qualification_counts.values()],
        }
    ).sort_values("qualify_rate", ascending=False, ignore_index=True)

    stage_rates = pd.DataFrame(
        {
            "team": teams,
            "qualify_rate": [qualification_counts[team] / n_sims for team in teams],
            "reach_round_of_16_rate": [reach_round_of_16_counts[team] / n_sims for team in teams],
            "reach_quarter_final_rate": [reach_quarter_final_counts[team] / n_sims for team in teams],
            "reach_semi_final_rate": [reach_semi_final_counts[team] / n_sims for team in teams],
            "reach_final_rate": [reach_final_counts[team] / n_sims for team in teams],
            "champion_rate": [champion_counts[team] / n_sims for team in teams],
        }
    ).sort_values(["champion_rate", "reach_final_rate", "qualify_rate"], ascending=False, ignore_index=True)
    champion_rates = stage_rates[["team", "champion_rate"]].sort_values(
        "champion_rate", ascending=False, ignore_index=True
    )
    full_tournament = last_knockout_results is not None
    diagnostics = simulation_diagnostics(stage_rates, champion_rates, full_tournament=full_tournament)
    return {
        "qualification_rates": qual_df,
        "stage_rates": stage_rates,
        "champion_rates": champion_rates,
        "diagnostics": diagnostics,
        "last_advancers": last_advancers,
        "round_of_32_bracket": last_full_bracket[last_full_bracket["stage"] == "round_of_32"].reset_index(drop=True)
        if last_full_bracket is not None
        else None,
        "full_knockout_bracket": last_full_bracket,
        "last_knockout_results": last_knockout_results,
        "knockout_note": (
            "Full knockout simulation uses extra time and penalties on neutral-site baseline rates."
            if last_knockout_results is not None
            else "Full knockout simulation requires a 12-group bracket and a fitted protocol-compatible model."
        ),
    }
