"""Tournament simulation with known-result locking."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from wc26.app.result_locking import KNOCKOUT_STAGES, known_result_lookup, normalize_known_results, validate_known_results
from wc26.app.scenario_state import TournamentScenario
from wc26.models.interface import MatchPredictionModel
from wc26.simulation.monte_carlo import (
    _advance_from_ranked_rows,
    _apply_direct_match_result,
    _build_full_knockout_rows,
    _empty_group_stats,
    _fixture_rows_by_group,
    _initial_path_traces,
    _penalty_winner,
    _predict_cached_rates,
    _rank_group_stats_rows,
    _sample_goals_from_outcome_probs,
    _sample_goals_from_rates,
    simulation_diagnostics,
)


def simulate_tournament_with_known_results(
    fixtures: pd.DataFrame,
    known_results: pd.DataFrame | list[dict[str, Any]] | None,
    model: MatchPredictionModel,
    n_sims: int,
    rng_seed: int,
    scenario: TournamentScenario | None = None,
) -> dict[str, Any]:
    """Run a tournament simulation while forcing supplied actual results."""
    scenario = scenario or TournamentScenario(n_sims=n_sims, random_seed=rng_seed)
    known = validate_known_results(normalize_known_results(known_results), fixtures)
    lookup = known_result_lookup(known)
    rng = np.random.default_rng(rng_seed)
    rows_by_group = _fixture_rows_by_group(fixtures)
    teams = sorted(set(fixtures["team_a"].astype(str)).union(set(fixtures["team_b"].astype(str))))
    counts = {
        "qualify": {team: 0 for team in teams},
        "r16": {team: 0 for team in teams},
        "qf": {team: 0 for team in teams},
        "sf": {team: 0 for team in teams},
        "final": {team: 0 for team in teams},
        "champion": {team: 0 for team in teams},
    }
    last_advancers = None
    last_bracket_rows = None
    last_knockout_rows = None
    trace_rows: list[dict[str, Any]] = []
    rate_cache: dict[tuple[str, str], tuple[float, float]] = {}

    for sim_idx in range(int(n_sims)):
        ranked_groups = {group: _simulate_group_rows_with_locks(rows, lookup, rng) for group, rows in rows_by_group.items()}
        advancers = _advance_from_ranked_rows(ranked_groups)
        last_advancers = advancers
        qualified = {row["team"] for row in advancers["top_two"]} | {row["team"] for row in advancers["best_third"]}
        traces_by_team = (
            _initial_path_traces(
                ranked_groups,
                qualified_teams={str(team) for team in qualified},
                best_third_teams={str(row["team"]) for row in advancers["best_third"]},
                sim_id=sim_idx,
                model_variant=scenario.model_variant,
            )
            if scenario.collect_path_traces
            else None
        )
        for team in qualified:
            counts["qualify"].setdefault(str(team), 0)
            counts["qualify"][str(team)] += 1
        if len(advancers["top_two"]) >= 24 and len(advancers["best_third"]) >= 8:
            bracket_rows = _build_full_knockout_rows(advancers)
            knockout_rows = _simulate_knockout_rows_with_locks(
                bracket_rows,
                lookup["match_no"],
                model,
                rng,
                rate_cache,
                traces_by_team,
                scenario,
            )
            _count_knockout(knockout_rows, counts)
            last_bracket_rows = bracket_rows
            last_knockout_rows = knockout_rows
        if traces_by_team is not None:
            trace_rows.extend(traces_by_team[team] for team in sorted(traces_by_team))

    stage_rates = _stage_rates(teams, counts, int(n_sims))
    champion_rates = stage_rates[["team", "champion_rate"]].sort_values("champion_rate", ascending=False, ignore_index=True)
    full_tournament = last_knockout_rows is not None
    diagnostics = simulation_diagnostics(stage_rates, champion_rates, full_tournament=full_tournament)
    locked_results = known.copy().reset_index(drop=True)
    remaining = _remaining_fixture_predictions(fixtures, known)
    return {
        "qualification_rates": stage_rates[["team", "qualify_rate"]],
        "stage_rates": stage_rates,
        "champion_rates": champion_rates,
        "fixture_predictions": fixtures.copy().reset_index(drop=True),
        "locked_results": locked_results,
        "remaining_fixture_predictions": remaining,
        "simulation_diagnostics": diagnostics,
        "diagnostics": diagnostics,
        "last_advancers": {
            "top_two": pd.DataFrame(last_advancers["top_two"]),
            "best_third": pd.DataFrame(last_advancers["best_third"]),
        }
        if last_advancers is not None
        else None,
        "full_knockout_bracket": pd.DataFrame(last_bracket_rows) if last_bracket_rows is not None else None,
        "last_knockout_results": pd.DataFrame(last_knockout_rows) if last_knockout_rows is not None else None,
        "path_traces": pd.DataFrame(trace_rows) if scenario.collect_path_traces else None,
    }


def _simulate_group_rows_with_locks(
    rows: list[dict[str, Any]],
    lookup: dict[str, dict[Any, dict[str, Any]]],
    rng: np.random.Generator,
) -> list[dict[str, Any]]:
    teams = sorted({str(row["team_a"]) for row in rows} | {str(row["team_b"]) for row in rows})
    stats = _empty_group_stats(teams)
    results: list[dict[str, Any]] = []
    for row in rows:
        team_a = str(row["team_a"])
        team_b = str(row["team_b"])
        known = _known_for_fixture(row, lookup)
        if known is not None:
            _require_same_teams(known, team_a, team_b)
            goals_a = int(known["goals_a"])
            goals_b = int(known["goals_b"])
        elif "lambda_a" in row and "lambda_b" in row:
            goals_a, goals_b = _sample_goals_from_rates(float(row["lambda_a"]), float(row["lambda_b"]), rng)
        else:
            goals_a, goals_b = _sample_goals_from_outcome_probs(
                float(row["p_team_a_win"]), float(row["p_draw"]), float(row["p_team_b_win"]), rng
            )
        _apply_direct_match_result(stats, team_a=team_a, team_b=team_b, goals_a=goals_a, goals_b=goals_b)
        results.append({"team_a": team_a, "team_b": team_b, "goals_a": goals_a, "goals_b": goals_b})
    return _rank_group_stats_rows(stats, results, rng=rng)


def _simulate_knockout_rows_with_locks(
    bracket_rows: list[dict[str, Any]],
    known_by_match_no: dict[int, dict[str, Any]],
    model: MatchPredictionModel,
    rng: np.random.Generator,
    rate_cache: dict[tuple[str, str], tuple[float, float]],
    traces_by_team: dict[str, dict[str, Any]] | None,
    scenario: TournamentScenario,
) -> list[dict[str, Any]]:
    outcomes: dict[int, dict[str, Any]] = {}
    for raw in bracket_rows:
        current = dict(raw)
        team_a, team_b = _resolve_knockout_teams(current, outcomes)
        match_no = int(current["match_no"])
        if match_no in known_by_match_no:
            result = _locked_knockout_result(current, known_by_match_no[match_no], team_a, team_b)
        else:
            result = _simulated_knockout_result(current, model, rng, rate_cache, scenario)
        _update_traces(result, traces_by_team)
        outcomes[match_no] = result
    return [outcomes[match_no] for match_no in sorted(outcomes)]


def _resolve_knockout_teams(current: dict[str, Any], outcomes: dict[int, dict[str, Any]]) -> tuple[str, str]:
    for side in ("a", "b"):
        team_key = f"team_{side}"
        slot_key = f"team_{side}_slot"
        team = current.get(team_key)
        if team is not None and not pd.isna(team):
            continue
        slot = str(current[slot_key])
        source = int(slot[1:])
        if source not in outcomes:
            raise ValueError(f"Known future-round result is inconsistent before match {current['match_no']}")
        current[team_key] = outcomes[source]["winner"] if slot.startswith("W") else outcomes[source]["loser"]
    return str(current["team_a"]), str(current["team_b"])


def _locked_knockout_result(current: dict[str, Any], known: dict[str, Any], team_a: str, team_b: str) -> dict[str, Any]:
    _require_same_teams(known, team_a, team_b)
    winner = _known_winner(known)
    if winner not in {team_a, team_b}:
        raise ValueError(f"Known result winner '{winner}' is not in match {team_a} vs {team_b}")
    loser = team_b if winner == team_a else team_a
    goals_a = int(known["goals_a"])
    goals_b = int(known["goals_b"])
    return {
        "match_no": int(current["match_no"]),
        "stage": str(current["stage"]),
        "date": str(current.get("date", "")),
        "venue": str(current.get("venue", "")),
        "team_a": team_a,
        "team_b": team_b,
        "regular_goals_a": goals_a,
        "regular_goals_b": goals_b,
        "extra_goals_a": 0,
        "extra_goals_b": 0,
        "goals_a": goals_a,
        "goals_b": goals_b,
        "winner": winner,
        "loser": loser,
        "decided_by": str(known.get("decided_by") or "regular_time"),
    }


def _simulated_knockout_result(
    current: dict[str, Any],
    model: MatchPredictionModel,
    rng: np.random.Generator,
    rate_cache: dict[tuple[str, str], tuple[float, float]],
    scenario: TournamentScenario,
) -> dict[str, Any]:
    team_a = str(current["team_a"])
    team_b = str(current["team_b"])
    lambda_a, lambda_b = _predict_cached_rates(model, team_a, team_b, current, rate_cache)
    regular_a, regular_b = _sample_goals_from_rates(lambda_a, lambda_b, rng)
    extra_a = extra_b = 0
    goals_a, goals_b = regular_a, regular_b
    decided_by = "regular_time"
    if goals_a == goals_b:
        extra_a, extra_b = _sample_goals_from_rates(lambda_a / 3.0, lambda_b / 3.0, rng)
        goals_a += extra_a
        goals_b += extra_b
        decided_by = "extra_time"
    if goals_a == goals_b:
        winner, loser = _penalty_winner(
            team_a,
            team_b,
            lambda_a,
            lambda_b,
            rng,
            scenario.penalty_strength_alpha,
            scenario.penalty_min_probability,
            scenario.penalty_max_probability,
        )
        decided_by = "penalties"
    elif goals_a > goals_b:
        winner, loser = team_a, team_b
    else:
        winner, loser = team_b, team_a
    return {
        "match_no": int(current["match_no"]),
        "stage": str(current["stage"]),
        "date": str(current.get("date", "")),
        "venue": str(current.get("venue", "")),
        "team_a": team_a,
        "team_b": team_b,
        "regular_goals_a": regular_a,
        "regular_goals_b": regular_b,
        "extra_goals_a": extra_a,
        "extra_goals_b": extra_b,
        "goals_a": goals_a,
        "goals_b": goals_b,
        "winner": winner,
        "loser": loser,
        "decided_by": decided_by,
    }


def _known_for_fixture(row: dict[str, Any], lookup: dict[str, dict[Any, dict[str, Any]]]) -> dict[str, Any] | None:
    fixture_id = row.get("fixture_id")
    if fixture_id in lookup["fixture_id"]:
        return lookup["fixture_id"][fixture_id]
    match_no = row.get("match_no")
    if match_no is not None and not pd.isna(match_no) and int(match_no) in lookup["match_no"]:
        return lookup["match_no"][int(match_no)]
    stage_team_key = (str(row.get("stage", "group")).strip().lower(), tuple(sorted([str(row["team_a"]), str(row["team_b"])])))
    if stage_team_key in lookup.get("stage_teams", {}):
        return lookup["stage_teams"][stage_team_key]
    return None


def _known_winner(known: dict[str, Any]) -> str:
    winner = known.get("winner")
    if winner is not None and not pd.isna(winner) and str(winner) != "":
        return str(winner)
    return str(known["team_a"]) if int(known["goals_a"]) > int(known["goals_b"]) else str(known["team_b"])


def _require_same_teams(known: dict[str, Any], team_a: str, team_b: str) -> None:
    if {str(known["team_a"]), str(known["team_b"])} != {team_a, team_b}:
        raise ValueError(f"Known result teams do not match resolved fixture teams: {team_a} vs {team_b}")


def _count_knockout(knockout_rows: list[dict[str, Any]], counts: dict[str, dict[str, int]]) -> None:
    stage_to_key = {
        "round_of_32": "r16",
        "round_of_16": "qf",
        "quarter_final": "sf",
        "semi_final": "final",
        "final": "champion",
    }
    for result in knockout_rows:
        key = stage_to_key.get(str(result["stage"]))
        if key is None:
            continue
        team = str(result["winner"])
        counts[key].setdefault(team, 0)
        counts[key][team] += 1


def _update_traces(result: dict[str, Any], traces_by_team: dict[str, dict[str, Any]] | None) -> None:
    if traces_by_team is None:
        return
    opponent_columns = {
        "round_of_32": "round_of_32_opponent",
        "round_of_16": "round_of_16_opponent",
        "quarter_final": "quarter_final_opponent",
        "semi_final": "semi_final_opponent",
        "final": "final_opponent",
    }
    stage = str(result["stage"])
    if stage not in opponent_columns:
        return
    team_a = str(result["team_a"])
    team_b = str(result["team_b"])
    winner = str(result["winner"])
    loser = str(result["loser"])
    traces_by_team[team_a][opponent_columns[stage]] = team_b
    traces_by_team[team_b][opponent_columns[stage]] = team_a
    if stage == "final":
        traces_by_team[winner]["champion"] = True
        traces_by_team[winner]["eliminated_stage"] = "champion"
        traces_by_team[loser]["eliminated_stage"] = "final"
    else:
        traces_by_team[loser]["eliminated_stage"] = stage


def _stage_rates(teams: list[str], counts: dict[str, dict[str, int]], n_sims: int) -> pd.DataFrame:
    rows = []
    for team in sorted(set(teams) | set(counts["champion"])):
        rows.append(
            {
                "team": team,
                "qualify_rate": counts["qualify"].get(team, 0) / n_sims,
                "reach_round_of_16_rate": counts["r16"].get(team, 0) / n_sims,
                "reach_quarter_final_rate": counts["qf"].get(team, 0) / n_sims,
                "reach_semi_final_rate": counts["sf"].get(team, 0) / n_sims,
                "reach_final_rate": counts["final"].get(team, 0) / n_sims,
                "champion_rate": counts["champion"].get(team, 0) / n_sims,
            }
        )
    return pd.DataFrame(rows).sort_values(["champion_rate", "reach_final_rate", "qualify_rate"], ascending=False, ignore_index=True)


def _remaining_fixture_predictions(fixtures: pd.DataFrame, known: pd.DataFrame) -> pd.DataFrame:
    out = fixtures.copy()
    if known.empty:
        return out.reset_index(drop=True)
    known_keys = set()
    for row in known.itertuples(index=False):
        if row.fixture_id is not None and not pd.isna(row.fixture_id):
            known_keys.add(("fixture_id", row.fixture_id))
        if row.match_no is not pd.NA and not pd.isna(row.match_no):
            known_keys.add(("match_no", int(row.match_no)))
        known_keys.add(("stage_teams", (str(row.stage), tuple(sorted([str(row.team_a), str(row.team_b)])))))
    keep = []
    for row in out.to_dict(orient="records"):
        key_id = ("fixture_id", row.get("fixture_id"))
        key_no = ("match_no", int(row["match_no"])) if row.get("match_no") is not None and not pd.isna(row.get("match_no")) else None
        key_stage = (
            "stage_teams",
            (str(row.get("stage", "group")).strip().lower(), tuple(sorted([str(row["team_a"]), str(row["team_b"])]))),
        )
        keep.append(key_id not in known_keys and key_no not in known_keys and key_stage not in known_keys)
    return out.loc[keep].reset_index(drop=True)


def validate_no_future_inconsistency(results: pd.DataFrame, bracket_rows: list[dict[str, Any]], model: MatchPredictionModel) -> None:
    """Validate future-round known results against simulated prerequisite paths."""
    if not set(normalize_known_results(results)["stage"]).intersection(KNOCKOUT_STAGES):
        return
    scenario = TournamentScenario(n_sims=1)
    _simulate_knockout_rows_with_locks(bracket_rows, known_result_lookup(results)["match_no"], model, np.random.default_rng(1), {}, None, scenario)
