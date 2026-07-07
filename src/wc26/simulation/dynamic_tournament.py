"""Optional dynamic tournament simulation with per-simulation state updates."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import numpy as np
import pandas as pd

from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.simulation.dynamic_match import simulate_dynamic_match
from wc26.simulation.monte_carlo import (
    _advance_from_ranked_rows,
    _apply_direct_match_result,
    _build_full_knockout_rows,
    _empty_group_stats,
    _initial_path_traces,
    _rank_group_stats_rows,
)
from wc26.simulation.outputs import simulation_diagnostics


class TournamentDynamicState:
    """Simulation-local dynamic team state store."""

    def __init__(
        self,
        base_lookup: dict[str, dict[str, float]],
        *,
        group_update_weight: float = 0.08,
        knockout_update_weight: float = 0.12,
        max_state_delta_per_match: float = 0.06,
    ) -> None:
        self.lookup = deepcopy(base_lookup)
        self.group_update_weight = group_update_weight
        self.knockout_update_weight = knockout_update_weight
        self.max_state_delta_per_match = max_state_delta_per_match

    def update_after_match(
        self,
        result: dict[str, Any],
        *,
        stage: str,
        trace_meta: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Update team states from one simulated match payload."""
        payload = result.get("state_update_payload", {})
        weight = self.knockout_update_weight if stage != "group" else self.group_update_weight
        trace_rows: list[dict[str, Any]] = []
        for team, values in payload.items():
            state = self.lookup.setdefault(str(team), {})
            pre_attack = float(state.get("attack_score", 0.5))
            pre_defense = float(state.get("defense_score", 0.5))
            pre_form = float(state.get("form_score", 0.5))
            xg_for = float(values.get("xg_for", 1.2))
            xg_against = float(values.get("xg_against", 1.2))
            goals_for = float(values.get("goals_for", 0.0))
            goals_against = float(values.get("goals_against", 0.0))
            attack_delta = np.clip((0.7 * xg_for + 0.3 * goals_for - 1.2) * weight, -self.max_state_delta_per_match, self.max_state_delta_per_match)
            defense_delta = np.clip((1.2 - (0.7 * xg_against + 0.3 * goals_against)) * weight, -self.max_state_delta_per_match, self.max_state_delta_per_match)
            state["attack_score"] = float(np.clip(state.get("attack_score", 0.5) + attack_delta, 0.0, 1.0))
            state["defense_score"] = float(np.clip(state.get("defense_score", 0.5) + defense_delta, 0.0, 1.0))
            state["chance_creation_score"] = float(np.clip(state.get("chance_creation_score", 0.5) + attack_delta, 0.0, 1.0))
            state["chance_prevention_score"] = float(np.clip(state.get("chance_prevention_score", 0.5) + defense_delta, 0.0, 1.0))
            state["form_score"] = float(np.clip(state.get("form_score", 0.5) + (attack_delta + defense_delta) / 2.0, 0.0, 1.0))
            state["overall_strength_score"] = float(
                np.clip((state.get("attack_score", 0.5) + state.get("defense_score", 0.5) + state.get("form_score", 0.5)) / 3.0, 0.0, 1.0)
            )
            state["uncertainty_score"] = float(np.clip(state.get("uncertainty_score", 1.0) * 0.98, 0.0, 1.0))
            if trace_meta is not None:
                team_a = str(result.get("team_a"))
                team_b = str(result.get("team_b"))
                trace_rows.append(
                    {
                        "sim_id": trace_meta.get("sim_id"),
                        "model_variant": trace_meta.get("model_variant"),
                        "match_no": trace_meta.get("match_no"),
                        "stage": stage,
                        "team": str(team),
                        "opponent": team_b if str(team) == team_a else team_a,
                        "pre_attack_score": pre_attack,
                        "post_attack_score": float(state.get("attack_score", 0.5)),
                        "pre_defense_score": pre_defense,
                        "post_defense_score": float(state.get("defense_score", 0.5)),
                        "pre_form_score": pre_form,
                        "post_form_score": float(state.get("form_score", 0.5)),
                        "xg_for": xg_for,
                        "xg_against": xg_against,
                        "goals_for": goals_for,
                        "goals_against": goals_against,
                        "state_update_weight": weight,
                    }
                )
        return trace_rows


def simulate_dynamic_tournament(
    fixtures: pd.DataFrame,
    *,
    n_sims: int,
    rng_seed: int,
    model: DynamicStrengthModel,
    collect_traces: bool = False,
    model_variant: str = "dynamic_v1",
    group_update_weight: float = 0.08,
    knockout_update_weight: float = 0.12,
    max_state_delta_per_match: float = 0.06,
    collect_state_traces: bool = False,
    penalty_strength_alpha: float = 0.15,
    penalty_min_probability: float = 0.40,
    penalty_max_probability: float = 0.60,
) -> dict[str, Any]:
    """Run a dynamic World Cup simulation with per-simulation state updates."""
    if n_sims <= 0:
        raise ValueError("n_sims must be positive")
    rng = np.random.default_rng(rng_seed)
    teams = sorted(set(fixtures["team_a"].astype(str)).union(set(fixtures["team_b"].astype(str))))
    counts = {name: {team: 0 for team in teams} for name in ["qualify", "r16", "qf", "sf", "final", "champion"]}
    trace_rows: list[dict[str, Any]] = []
    state_trace_rows: list[dict[str, Any]] = []
    last_knockout_rows: list[dict[str, Any]] | None = None
    last_bracket_rows: list[dict[str, Any]] | None = None
    last_advancers_rows: dict[str, list[dict[str, Any]]] | None = None
    original_lookup = deepcopy(model.team_state_lookup_)
    try:
        for sim_idx in range(n_sims):
            state = TournamentDynamicState(
                original_lookup,
                group_update_weight=group_update_weight,
                knockout_update_weight=knockout_update_weight,
                max_state_delta_per_match=max_state_delta_per_match,
            )
            model.team_state_lookup_ = state.lookup
            ranked_groups = _simulate_dynamic_groups(
                fixtures,
                model=model,
                rng=rng,
                state=state,
                sim_id=sim_idx,
                model_variant=model_variant,
                collect_state_traces=collect_state_traces,
                state_trace_rows=state_trace_rows,
            )
            advancers = _advance_from_ranked_rows(ranked_groups)
            last_advancers_rows = advancers
            qualified = {row["team"] for row in advancers["top_two"]} | {row["team"] for row in advancers["best_third"]}
            traces_by_team = (
                _initial_path_traces(
                    ranked_groups,
                    qualified_teams=qualified,
                    best_third_teams={row["team"] for row in advancers["best_third"]},
                    sim_id=sim_idx,
                    model_variant=model_variant,
                )
                if collect_traces
                else None
            )
            for team in qualified:
                counts["qualify"][str(team)] += 1
            if len(advancers["top_two"]) >= 24 and len(advancers["best_third"]) >= 8:
                bracket_rows = _build_full_knockout_rows(advancers)
                knockout_rows = _simulate_dynamic_knockout_rows(
                    bracket_rows,
                    model=model,
                    rng=rng,
                    state=state,
                    traces_by_team=traces_by_team,
                    sim_id=sim_idx,
                    model_variant=model_variant,
                    collect_state_traces=collect_state_traces,
                    state_trace_rows=state_trace_rows,
                    penalty_strength_alpha=penalty_strength_alpha,
                    penalty_min_probability=penalty_min_probability,
                    penalty_max_probability=penalty_max_probability,
                )
                last_knockout_rows = knockout_rows
                last_bracket_rows = bracket_rows
                for result in knockout_rows:
                    winner = result["winner"]
                    if result["stage"] == "round_of_32":
                        counts["r16"][winner] += 1
                    elif result["stage"] == "round_of_16":
                        counts["qf"][winner] += 1
                    elif result["stage"] == "quarter_final":
                        counts["sf"][winner] += 1
                    elif result["stage"] == "semi_final":
                        counts["final"][winner] += 1
                    elif result["stage"] == "final":
                        counts["champion"][winner] += 1
            if traces_by_team is not None:
                trace_rows.extend(traces_by_team[team] for team in sorted(traces_by_team))
    finally:
        model.team_state_lookup_ = original_lookup

    stage_rates = pd.DataFrame(
        {
            "team": teams,
            "qualify_rate": [counts["qualify"][team] / n_sims for team in teams],
            "reach_round_of_16_rate": [counts["r16"][team] / n_sims for team in teams],
            "reach_quarter_final_rate": [counts["qf"][team] / n_sims for team in teams],
            "reach_semi_final_rate": [counts["sf"][team] / n_sims for team in teams],
            "reach_final_rate": [counts["final"][team] / n_sims for team in teams],
            "champion_rate": [counts["champion"][team] / n_sims for team in teams],
        }
    ).sort_values(["champion_rate", "reach_final_rate", "qualify_rate"], ascending=False, ignore_index=True)
    champion_rates = stage_rates[["team", "champion_rate"]].sort_values("champion_rate", ascending=False, ignore_index=True)
    diagnostics = simulation_diagnostics(stage_rates, champion_rates, full_tournament=last_knockout_rows is not None)
    full_bracket = pd.DataFrame(last_bracket_rows) if last_bracket_rows is not None else None
    return {
        "qualification_rates": stage_rates[["team", "qualify_rate"]].sort_values("qualify_rate", ascending=False, ignore_index=True),
        "stage_rates": stage_rates,
        "champion_rates": champion_rates,
        "diagnostics": diagnostics,
        "last_advancers": {
            "top_two": pd.DataFrame(last_advancers_rows["top_two"]),
            "best_third": pd.DataFrame(last_advancers_rows["best_third"]),
        }
        if last_advancers_rows is not None
        else None,
        "round_of_32_bracket": full_bracket[full_bracket["stage"] == "round_of_32"].reset_index(drop=True) if full_bracket is not None else None,
        "full_knockout_bracket": full_bracket,
        "last_knockout_results": pd.DataFrame(last_knockout_rows).reset_index(drop=True) if last_knockout_rows is not None else None,
        "knockout_note": "Dynamic tournament simulation uses in-game chunks and simulation-local state updates.",
        "path_traces": pd.DataFrame(trace_rows) if collect_traces else None,
        "dynamic_state_traces": pd.DataFrame(state_trace_rows) if collect_state_traces else None,
    }


def _simulate_dynamic_groups(
    fixtures: pd.DataFrame,
    *,
    model: DynamicStrengthModel,
    rng: np.random.Generator,
    state: TournamentDynamicState,
    sim_id: int,
    model_variant: str,
    collect_state_traces: bool,
    state_trace_rows: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    ranked: dict[str, list[dict[str, Any]]] = {}
    for group, group_df in fixtures.groupby("group"):
        rows = _sort_group_fixture_rows(group_df).to_dict("records")
        teams = sorted({str(row["team_a"]) for row in rows} | {str(row["team_b"]) for row in rows})
        stats = _empty_group_stats(teams)
        results: list[dict[str, Any]] = []
        for row in rows:
            result = simulate_dynamic_match(str(row["team_a"]), str(row["team_b"]), model, context=row, rng=rng, knockout=False)
            _apply_direct_match_result(stats, team_a=str(row["team_a"]), team_b=str(row["team_b"]), goals_a=result["goals_a"], goals_b=result["goals_b"])
            results.append({"team_a": str(row["team_a"]), "team_b": str(row["team_b"]), "goals_a": result["goals_a"], "goals_b": result["goals_b"]})
            trace_meta = (
                {"sim_id": sim_id, "model_variant": model_variant, "match_no": row.get("match_no", row.get("fixture_id"))}
                if collect_state_traces
                else None
            )
            state_trace_rows.extend(state.update_after_match(result, stage="group", trace_meta=trace_meta))
        ranked[str(group)] = _rank_group_stats_rows(stats, results, rng=rng)
    return ranked


def _sort_group_fixture_rows(group_df: pd.DataFrame) -> pd.DataFrame:
    """Sort group fixtures in the order simulated state should be updated."""
    sort_cols = [col for col in ("date", "match_no", "fixture_id") if col in group_df.columns]
    if not sort_cols:
        return group_df
    return group_df.sort_values(sort_cols, kind="mergesort")


def _simulate_dynamic_knockout_rows(
    bracket_rows: list[dict[str, Any]],
    *,
    model: DynamicStrengthModel,
    rng: np.random.Generator,
    state: TournamentDynamicState,
    traces_by_team: dict[str, dict[str, Any]] | None,
    sim_id: int,
    model_variant: str,
    collect_state_traces: bool,
    state_trace_rows: list[dict[str, Any]],
    penalty_strength_alpha: float = 0.15,
    penalty_min_probability: float = 0.40,
    penalty_max_probability: float = 0.60,
) -> list[dict[str, Any]]:
    outcomes: dict[int, dict[str, Any]] = {}
    opponent_columns = {
        "round_of_32": "round_of_32_opponent",
        "round_of_16": "round_of_16_opponent",
        "quarter_final": "quarter_final_opponent",
        "semi_final": "semi_final_opponent",
        "final": "final_opponent",
    }
    for raw in bracket_rows:
        current = dict(raw)
        for side in ("team_a", "team_b"):
            if current[side] is None or pd.isna(current[side]):
                slot = str(current[f"{side}_slot"])
                source = int(slot[1:])
                current[side] = outcomes[source]["winner"] if slot.startswith("W") else outcomes[source]["loser"]
        result = simulate_dynamic_match(
            str(current["team_a"]),
            str(current["team_b"]),
            model,
            context=current,
            rng=rng,
            knockout=True,
            penalty_strength_alpha=penalty_strength_alpha,
            penalty_min_probability=penalty_min_probability,
            penalty_max_probability=penalty_max_probability,
        )
        row = {
            "match_no": int(current["match_no"]),
            "stage": str(current["stage"]),
            "date": str(current["date"]),
            "venue": str(current["venue"]),
            "team_a": str(current["team_a"]),
            "team_b": str(current["team_b"]),
            "regular_goals_a": result["regular_goals_a"],
            "regular_goals_b": result["regular_goals_b"],
            "extra_goals_a": result["extra_goals_a"],
            "extra_goals_b": result["extra_goals_b"],
            "goals_a": result["goals_a"],
            "goals_b": result["goals_b"],
            "winner": result["winner"],
            "loser": result["loser"],
            "decided_by": result["decided_by"],
        }
        stage = row["stage"]
        if traces_by_team is not None and stage in opponent_columns:
            team_a = row["team_a"]
            team_b = row["team_b"]
            winner = row["winner"]
            loser = row["loser"]
            traces_by_team[team_a][opponent_columns[stage]] = team_b
            traces_by_team[team_b][opponent_columns[stage]] = team_a
            if stage == "final":
                traces_by_team[winner]["champion"] = True
                traces_by_team[winner]["eliminated_stage"] = "champion"
                traces_by_team[loser]["eliminated_stage"] = "final"
            else:
                traces_by_team[loser]["eliminated_stage"] = stage
        outcomes[row["match_no"]] = row
        trace_meta = (
            {"sim_id": sim_id, "model_variant": model_variant, "match_no": row["match_no"]}
            if collect_state_traces
            else None
        )
        state_trace_rows.extend(state.update_after_match(result, stage=stage, trace_meta=trace_meta))
    return [outcomes[match_no] for match_no in sorted(outcomes)]
