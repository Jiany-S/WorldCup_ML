"""Monte Carlo tournament simulation skeleton."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from wc26.models.interface import MatchPredictionModel
from wc26.simulation.outputs import simulation_diagnostics
from wc26.simulation.rules_2026 import (
    BEST_THIRD_SLOTS,
    KNOCKOUT_MATCH_INFO,
    KNOCKOUT_PROGRESSIONS,
    ROUND_OF_32_FIXED_MATCHES,
    ROUND_OF_32_THIRD_PLACE_HOSTS,
    advance_from_groups,
    build_full_knockout_bracket,
    venue_context,
    reapply_head_to_head,
    _load_third_place_combination_map,
)
from wc26.utils.parsing import parse_bool


DEFAULT_PENALTY_STRENGTH_ALPHA = 0.15
DEFAULT_PENALTY_MIN_PROBABILITY = 0.40
DEFAULT_PENALTY_MAX_PROBABILITY = 0.60


def penalty_shootout_probability(
    lambda_a: float | None,
    lambda_b: float | None,
    *,
    alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
) -> float:
    """Return mildly strength-adjusted penalty shootout probability for team A.

    Penalties should not inherit the full regular-time lambda edge. The edge is
    log(lambda_a / lambda_b), passed through a low-alpha sigmoid; missing or
    invalid lambdas fall back to 50/50.
    """
    try:
        a = float(lambda_a) if lambda_a is not None else float("nan")
        b = float(lambda_b) if lambda_b is not None else float("nan")
    except (TypeError, ValueError):
        return 0.5
    if not np.isfinite(a) or not np.isfinite(b) or a <= 0 or b <= 0:
        return 0.5
    edge = np.log(a / b)
    raw = float(1.0 / (1.0 + np.exp(-float(alpha) * edge)))
    lo = min(float(min_probability), float(max_probability))
    hi = max(float(min_probability), float(max_probability))
    return float(np.clip(raw, lo, hi)) if lo <= 0.5 <= hi else raw


def _progress_iter(
    n_sims: int,
    *,
    show_progress: bool = False,
    progress_label: str | None = None,
    progress_update_every: int = 1000,
):
    """Return an iterator over simulation indexes with optional progress reporting."""
    if not show_progress:
        return range(n_sims)
    label = progress_label or "simulations"
    try:
        from tqdm import tqdm  # type: ignore

        return tqdm(range(n_sims), total=n_sims, desc=label)
    except Exception:
        update_every = max(int(progress_update_every), 1)

        def _fallback():
            for idx in range(n_sims):
                current = idx + 1
                if current == 1 or current == n_sims or current % update_every == 0:
                    pct = 100.0 * current / max(n_sims, 1)
                    print(f"{label}: {current}/{n_sims} simulations ({pct:.1f}%)")
                yield idx

        return _fallback()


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
    context: pd.Series | dict[str, Any],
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


def _empty_group_stats(teams: list[str]) -> dict[str, dict[str, int]]:
    return {
        team: {
            "played": 0,
            "won": 0,
            "drawn": 0,
            "lost": 0,
            "goals_for": 0,
            "goals_against": 0,
            "goal_difference": 0,
            "points": 0,
        }
        for team in teams
    }


def _apply_direct_match_result(
    stats: dict[str, dict[str, int]],
    *,
    team_a: str,
    team_b: str,
    goals_a: int,
    goals_b: int,
) -> None:
    for team, goals_for, goals_against in ((team_a, goals_a, goals_b), (team_b, goals_b, goals_a)):
        row = stats[team]
        row["played"] += 1
        row["goals_for"] += int(goals_for)
        row["goals_against"] += int(goals_against)
        row["goal_difference"] = row["goals_for"] - row["goals_against"]

    if goals_a > goals_b:
        stats[team_a]["won"] += 1
        stats[team_a]["points"] += 3
        stats[team_b]["lost"] += 1
    elif goals_b > goals_a:
        stats[team_b]["won"] += 1
        stats[team_b]["points"] += 3
        stats[team_a]["lost"] += 1
    else:
        stats[team_a]["drawn"] += 1
        stats[team_b]["drawn"] += 1
        stats[team_a]["points"] += 1
        stats[team_b]["points"] += 1


def _head_to_head_values(group_results: list[dict[str, Any]], teams: list[str]) -> dict[str, dict[str, int]]:
    values = {
        team: {
            "head_to_head_points": 0,
            "head_to_head_goal_difference": 0,
            "head_to_head_goals_for": 0,
            "_head_to_head_goals_against": 0,
        }
        for team in teams
    }
    team_set = set(teams)
    for result in group_results:
        team_a = str(result["team_a"])
        team_b = str(result["team_b"])
        if team_a not in team_set or team_b not in team_set:
            continue
        goals_a = int(result["goals_a"])
        goals_b = int(result["goals_b"])
        values[team_a]["head_to_head_goals_for"] += goals_a
        values[team_a]["_head_to_head_goals_against"] += goals_b
        values[team_b]["head_to_head_goals_for"] += goals_b
        values[team_b]["_head_to_head_goals_against"] += goals_a
        if goals_a > goals_b:
            values[team_a]["head_to_head_points"] += 3
        elif goals_b > goals_a:
            values[team_b]["head_to_head_points"] += 3
        else:
            values[team_a]["head_to_head_points"] += 1
            values[team_b]["head_to_head_points"] += 1

    for team, row in values.items():
        row["head_to_head_goal_difference"] = row["head_to_head_goals_for"] - row["_head_to_head_goals_against"]
        row.pop("_head_to_head_goals_against", None)
    return values


def _rank_group_stats_rows(
    stats: dict[str, dict[str, int]],
    group_results: list[dict[str, Any]],
    rng: np.random.Generator | None = None,
) -> list[dict[str, Any]]:
    rows = []
    h2h_by_team = {
        team: {
            "head_to_head_points": 0,
            "head_to_head_goal_difference": 0,
            "head_to_head_goals_for": 0,
        }
        for team in stats
    }
    points_to_teams: dict[int, list[str]] = {}
    for team, values in stats.items():
        points_to_teams.setdefault(values["points"], []).append(team)
    for teams in points_to_teams.values():
        if len(teams) > 1:
            h2h_by_team.update(_head_to_head_values(group_results, teams))

    for team, values in stats.items():
        rows.append(
            {
                "team": team,
                **values,
                "conduct_score": values.get("conduct_score", 0.0),
                "fifa_ranking_score": values.get("fifa_ranking_score", 0.0),
                "random_lot": float(rng.random()) if rng is not None else 0.0,
                **h2h_by_team[team],
            }
        )

    rows.sort(
        key=lambda row: (
            -row["points"],
            -row["head_to_head_points"],
            -row["head_to_head_goal_difference"],
            -row["head_to_head_goals_for"],
            -row["goal_difference"],
            -row["goals_for"],
            -row["conduct_score"],
            -row["fifa_ranking_score"],
            row["random_lot"],
            row["team"],
        )
    )
    return reapply_head_to_head(rows, group_results)


def _rank_group_stats(
    stats: dict[str, dict[str, int]],
    group_results: list[dict[str, Any]],
    rng: np.random.Generator | None = None,
) -> pd.DataFrame:
    return pd.DataFrame(_rank_group_stats_rows(stats, group_results, rng=rng))


def _penalty_winner(
    team_a: str,
    team_b: str,
    lambda_a: float,
    lambda_b: float,
    rng: np.random.Generator,
    penalty_strength_alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    penalty_min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    penalty_max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
) -> tuple[str, str]:
    p_a = penalty_shootout_probability(
        lambda_a,
        lambda_b,
        alpha=penalty_strength_alpha,
        min_probability=penalty_min_probability,
        max_probability=penalty_max_probability,
    )
    winner = str(rng.choice([team_a, team_b], p=[p_a, 1.0 - p_a]))
    loser = team_b if winner == team_a else team_a
    return winner, loser


def _knockout_rates(
    model: MatchPredictionModel, team_a: str, team_b: str, match: pd.Series | dict[str, Any]
) -> tuple[float, float]:
    """Call home-first models in host order, then return rates in bracket order."""
    context = dict(match)
    venue = context.get("venue", "")
    site = venue_context(team_a, team_b, venue)
    reverse = site["host_team_b"]
    if reverse:
        team_a, team_b = team_b, team_a
        site = venue_context(team_a, team_b, venue)
        if "team_a_slot" in context or "team_b_slot" in context:
            context["team_a_slot"], context["team_b_slot"] = context.get("team_b_slot"), context.get("team_a_slot")
    context.update(team_a=team_a, team_b=team_b, **site)
    a, b = _predict_score_rates(model, team_a, team_b, neutral_site=context["neutral_site"], context=context)
    return (b, a) if reverse else (a, b)


def _simulate_knockout_match(
    match_row: pd.Series,
    model: MatchPredictionModel,
    rng: np.random.Generator,
    penalty_strength_alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    penalty_min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    penalty_max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
) -> dict[str, Any]:
    team_a = str(match_row["team_a"])
    team_b = str(match_row["team_b"])
    lambda_a, lambda_b = _knockout_rates(model, team_a, team_b, match_row)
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
        winner, loser = _penalty_winner(
            team_a,
            team_b,
            lambda_a,
            lambda_b,
            rng,
            penalty_strength_alpha,
            penalty_min_probability,
            penalty_max_probability,
        )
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
    penalty_strength_alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    penalty_min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    penalty_max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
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

        outcomes[int(current["match_no"])] = _simulate_knockout_match(
            current,
            model=model,
            rng=rng,
            penalty_strength_alpha=penalty_strength_alpha,
            penalty_min_probability=penalty_min_probability,
            penalty_max_probability=penalty_max_probability,
        )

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
    group_stats: dict[str, dict[str, dict[str, int]]] = {}
    group_results: dict[str, list[dict[str, Any]]] = {}

    for group, group_df in fixtures.groupby("group"):
        teams = sorted(set(group_df["team_a"]).union(set(group_df["team_b"])))
        group_stats[group] = _empty_group_stats(teams)
        group_results[group] = []

    for row in fixtures.itertuples(index=False):
        row_series = pd.Series(row._asdict())
        if _has_fixture_prediction_columns(row_series):
            goals_a, goals_b = _resolve_fixture_goals(row_series, rng=rng)
        elif model is not None:
            goals_a, goals_b = _fixture_goals_from_model(row_series, model=model, rng=rng)
        else:
            goals_a, goals_b = _resolve_fixture_goals(row_series, rng=rng)
        _apply_direct_match_result(
            group_stats[row.group],
            team_a=row.team_a,
            team_b=row.team_b,
            goals_a=goals_a,
            goals_b=goals_b,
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
        group: _rank_group_stats(stats, group_results[group], rng=rng)
        for group, stats in group_stats.items()
    }


def _can_use_fast_full_tournament(fixtures: pd.DataFrame, model: MatchPredictionModel | None) -> bool:
    if model is None or not {"group", "team_a", "team_b", "lambda_a", "lambda_b"}.issubset(fixtures.columns):
        return False
    teams = set(fixtures["team_a"].astype(str)).union(set(fixtures["team_b"].astype(str)))
    return len(teams) == 48 and fixtures["group"].nunique() == 12


def _fixture_rows_by_group(fixtures: pd.DataFrame) -> dict[str, list[dict[str, Any]]]:
    rows_by_group: dict[str, list[dict[str, Any]]] = {}
    for row in fixtures.to_dict(orient="records"):
        rows_by_group.setdefault(str(row["group"]), []).append(row)
    return rows_by_group


def _simulate_group_rows(
    rows: list[dict[str, Any]],
    rng: np.random.Generator,
) -> list[dict[str, Any]]:
    teams = sorted({str(row["team_a"]) for row in rows} | {str(row["team_b"]) for row in rows})
    stats = _empty_group_stats(teams)
    results: list[dict[str, Any]] = []
    for row in rows:
        team_a = str(row["team_a"])
        team_b = str(row["team_b"])
        if "lambda_a" in row and "lambda_b" in row:
            goals_a, goals_b = _sample_goals_from_rates(float(row["lambda_a"]), float(row["lambda_b"]), rng)
        else:
            goals_a, goals_b = _sample_goals_from_outcome_probs(
                float(row["p_team_a_win"]),
                float(row["p_draw"]),
                float(row["p_team_b_win"]),
                rng,
            )
        _apply_direct_match_result(stats, team_a=team_a, team_b=team_b, goals_a=goals_a, goals_b=goals_b)
        results.append({"team_a": team_a, "team_b": team_b, "goals_a": goals_a, "goals_b": goals_b})
    return _rank_group_stats_rows(stats, results, rng=rng)


def _advance_from_ranked_rows(ranked_groups: dict[str, list[dict[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    top_two: list[dict[str, Any]] = []
    third_rows: list[dict[str, Any]] = []
    for group, rows in ranked_groups.items():
        for place, row in enumerate(rows[:2], start=1):
            out = dict(row)
            out["group"] = group
            out["group_place"] = place
            top_two.append(out)
        if len(rows) >= 3:
            third = dict(rows[2])
            third["group"] = group
            third_rows.append(third)

    third_rows.sort(
        key=lambda row: (
            -row["points"],
            -row["goal_difference"],
            -row["goals_for"],
            -row.get("conduct_score", 0.0),
            -row.get("fifa_ranking_score", 0.0),
            row.get("random_lot", 0.0),
            row["team"],
        )
    )
    best_third = third_rows[:BEST_THIRD_SLOTS]
    for idx, row in enumerate(best_third, start=1):
        row["third_place_rank"] = idx
        row["group_place"] = 3
    return {"top_two": top_two, "best_third": best_third}


def _initial_path_traces(
    ranked_groups: dict[str, list[dict[str, Any]]],
    *,
    qualified_teams: set[str],
    best_third_teams: set[str],
    sim_id: int,
    model_variant: str,
) -> dict[str, dict[str, Any]]:
    traces: dict[str, dict[str, Any]] = {}
    knockout_columns = [
        "round_of_32_opponent",
        "round_of_16_opponent",
        "quarter_final_opponent",
        "semi_final_opponent",
        "final_opponent",
    ]
    for group, rows in ranked_groups.items():
        for idx, row in enumerate(rows, start=1):
            team = str(row["team"])
            if idx in (1, 2) or team in best_third_teams:
                qualified_as = f"{group}{idx}"
            else:
                qualified_as = None
            trace = {
                "sim_id": int(sim_id),
                "model_variant": model_variant,
                "team": team,
                "group": group,
                "group_finish_position": int(idx),
                "qualified_as": qualified_as,
                "eliminated_stage": None if team in qualified_teams else "group_stage",
                "champion": False,
            }
            for col in knockout_columns:
                trace[col] = None
            traces[team] = trace
    return traces


def _seed_lookup_rows(advancers: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, Any]]:
    return {f"{row['group']}{int(row['group_place'])}": row for row in advancers["top_two"]}


def _build_full_knockout_rows(advancers: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    seeds = _seed_lookup_rows(advancers)
    best_third = advancers["best_third"]
    if len(best_third) != BEST_THIRD_SLOTS:
        raise ValueError(f"Expected {BEST_THIRD_SLOTS} best third-placed teams, got {len(best_third)}")
    combination_key = "".join(sorted(str(row["group"]) for row in best_third))
    combination_map = _load_third_place_combination_map()
    if combination_key not in combination_map:
        raise ValueError(f"Unsupported third-place combination for bracket mapping: {combination_key}")
    third_assignment = combination_map[combination_key]
    third_lookup = {
        str(row["group"]): {
            "slot": f"{row['group']}3",
            "team": row["team"],
            "group": row["group"],
            "group_place": 3,
            "third_place_rank": row["third_place_rank"],
        }
        for row in best_third
    }

    rows: list[dict[str, Any]] = []
    for match_no, (home_seed, away_seed) in ROUND_OF_32_FIXED_MATCHES.items():
        info = KNOCKOUT_MATCH_INFO[match_no]
        rows.append(
            {
                "match_no": match_no,
                "stage": info["stage"],
                "date": info["date"],
                "venue": info["venue"],
                "team_a_slot": home_seed,
                "team_a": seeds[home_seed]["team"],
                "team_b_slot": away_seed,
                "team_b": seeds[away_seed]["team"],
            }
        )
    for match_no, host_seed in ROUND_OF_32_THIRD_PLACE_HOSTS.items():
        group = third_assignment[host_seed]
        info = KNOCKOUT_MATCH_INFO[match_no]
        rows.append(
            {
                "match_no": match_no,
                "stage": info["stage"],
                "date": info["date"],
                "venue": info["venue"],
                "team_a_slot": host_seed,
                "team_a": seeds[host_seed]["team"],
                "team_b_slot": third_lookup[group]["slot"],
                "team_b": third_lookup[group]["team"],
                "third_place_combination": combination_key,
            }
        )
    for match_no, (stage, source_a, source_b) in KNOCKOUT_PROGRESSIONS.items():
        team_a_slot = f"W{source_a}"
        team_b_slot = f"W{source_b}"
        if match_no == 103:
            team_a_slot = f"L{source_a}"
            team_b_slot = f"L{source_b}"
        rows.append(
            {
                "match_no": match_no,
                "stage": stage,
                "date": KNOCKOUT_MATCH_INFO[match_no]["date"],
                "venue": KNOCKOUT_MATCH_INFO[match_no]["venue"],
                "team_a_slot": team_a_slot,
                "team_a": None,
                "team_b_slot": team_b_slot,
                "team_b": None,
            }
        )
    return sorted(rows, key=lambda row: int(row["match_no"]))


def _predict_cached_rates(
    model: MatchPredictionModel,
    team_a: str,
    team_b: str,
    context: dict[str, Any],
    cache: dict[tuple, tuple[float, float]],
) -> tuple[float, float]:
    venue = context.get("venue", "")
    key = (team_a, team_b, venue, context.get("stage"), context.get("date"))
    if key not in cache:
        cache[key] = _knockout_rates(model, team_a, team_b, context)
    return cache[key]


def _simulate_knockout_rows(
    bracket_rows: list[dict[str, Any]],
    model: MatchPredictionModel,
    rng: np.random.Generator,
    rate_cache: dict[tuple, tuple[float, float]],
    traces_by_team: dict[str, dict[str, Any]] | None = None,
    penalty_strength_alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    penalty_min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    penalty_max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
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

        team_a = str(team_a)
        team_b = str(team_b)
        lambda_a, lambda_b = _predict_cached_rates(model, team_a, team_b, current, rate_cache)
        regular_goals_a, regular_goals_b = _sample_goals_from_rates(lambda_a, lambda_b, rng)
        extra_goals_a = 0
        extra_goals_b = 0
        total_goals_a = regular_goals_a
        total_goals_b = regular_goals_b
        decided_by = "regular_time"
        if total_goals_a == total_goals_b:
            extra_goals_a, extra_goals_b = _sample_goals_from_rates(lambda_a / 3.0, lambda_b / 3.0, rng)
            total_goals_a += extra_goals_a
            total_goals_b += extra_goals_b
            decided_by = "extra_time"
        if total_goals_a == total_goals_b:
            winner, loser = _penalty_winner(
                team_a,
                team_b,
                lambda_a,
                lambda_b,
                rng,
                penalty_strength_alpha,
                penalty_min_probability,
                penalty_max_probability,
            )
            decided_by = "penalties"
        elif total_goals_a > total_goals_b:
            winner, loser = team_a, team_b
        else:
            winner, loser = team_b, team_a

        stage = str(current["stage"])
        if traces_by_team is not None and stage in opponent_columns:
            traces_by_team[team_a][opponent_columns[stage]] = team_b
            traces_by_team[team_b][opponent_columns[stage]] = team_a
            if stage == "final":
                traces_by_team[winner]["champion"] = True
                traces_by_team[winner]["eliminated_stage"] = "champion"
                traces_by_team[loser]["eliminated_stage"] = "final"
            else:
                traces_by_team[loser]["eliminated_stage"] = stage

        outcomes[int(current["match_no"])] = {
            "match_no": int(current["match_no"]),
            "stage": str(current["stage"]),
            "date": str(current["date"]),
            "venue": str(current["venue"]),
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
    return [outcomes[match_no] for match_no in sorted(outcomes)]


def _simulate_tournament_fast(
    fixtures: pd.DataFrame,
    *,
    n_sims: int,
    rng_seed: int,
    model: MatchPredictionModel,
    collect_traces: bool = False,
    model_variant: str | None = None,
    show_progress: bool = False,
    progress_label: str | None = None,
    progress_update_every: int = 1000,
    penalty_strength_alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    penalty_min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    penalty_max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
) -> dict[str, Any]:
    rng = np.random.default_rng(rng_seed)
    rows_by_group = _fixture_rows_by_group(fixtures)
    teams = sorted(set(fixtures["team_a"].astype(str)).union(set(fixtures["team_b"].astype(str))))
    qualification_counts = {team: 0 for team in teams}
    reach_round_of_16_counts = {team: 0 for team in teams}
    reach_quarter_final_counts = {team: 0 for team in teams}
    reach_semi_final_counts = {team: 0 for team in teams}
    reach_final_counts = {team: 0 for team in teams}
    champion_counts = {team: 0 for team in teams}
    last_advancers_rows: dict[str, list[dict[str, Any]]] | None = None
    last_knockout_rows: list[dict[str, Any]] | None = None
    last_bracket_rows: list[dict[str, Any]] | None = None
    rate_cache: dict[tuple, tuple[float, float]] = {}
    trace_rows: list[dict[str, Any]] = []

    for sim_idx in _progress_iter(
        n_sims,
        show_progress=show_progress,
        progress_label=progress_label,
        progress_update_every=progress_update_every,
    ):
        ranked_groups = {
            group: _simulate_group_rows(group_rows, rng)
            for group, group_rows in rows_by_group.items()
        }
        advancers = _advance_from_ranked_rows(ranked_groups)
        last_advancers_rows = advancers
        qualified_teams = {row["team"] for row in advancers["top_two"]} | {row["team"] for row in advancers["best_third"]}
        traces_by_team = (
            _initial_path_traces(
                ranked_groups,
                qualified_teams=qualified_teams,
                best_third_teams={row["team"] for row in advancers["best_third"]},
                sim_id=sim_idx,
                model_variant=str(model_variant or "unknown"),
            )
            if collect_traces
            else None
        )
        for team in qualified_teams:
            qualification_counts[str(team)] += 1

        if len(advancers["top_two"]) >= 24 and len(advancers["best_third"]) >= 8:
            bracket_rows = _build_full_knockout_rows(advancers)
            knockout_rows = _simulate_knockout_rows(
                bracket_rows,
                model=model,
                rng=rng,
                rate_cache=rate_cache,
                traces_by_team=traces_by_team,
                penalty_strength_alpha=penalty_strength_alpha,
                penalty_min_probability=penalty_min_probability,
                penalty_max_probability=penalty_max_probability,
            )
            last_knockout_rows = knockout_rows
            last_bracket_rows = bracket_rows
            for result in knockout_rows:
                if result["stage"] == "round_of_32":
                    reach_round_of_16_counts[result["winner"]] += 1
                elif result["stage"] == "round_of_16":
                    reach_quarter_final_counts[result["winner"]] += 1
                elif result["stage"] == "quarter_final":
                    reach_semi_final_counts[result["winner"]] += 1
                elif result["stage"] == "semi_final":
                    reach_final_counts[result["winner"]] += 1
                elif result["stage"] == "final":
                    champion_counts[result["winner"]] += 1
        if traces_by_team is not None:
            trace_rows.extend(traces_by_team[team] for team in sorted(traces_by_team))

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
    full_tournament = last_knockout_rows is not None
    diagnostics = simulation_diagnostics(stage_rates, champion_rates, full_tournament=full_tournament)
    full_bracket = pd.DataFrame(last_bracket_rows) if last_bracket_rows is not None else None
    return {
        "qualification_rates": qual_df,
        "stage_rates": stage_rates,
        "champion_rates": champion_rates,
        "diagnostics": diagnostics,
        "last_advancers": {
            "top_two": pd.DataFrame(last_advancers_rows["top_two"]),
            "best_third": pd.DataFrame(last_advancers_rows["best_third"]),
        }
        if last_advancers_rows is not None
        else None,
        "round_of_32_bracket": full_bracket[full_bracket["stage"] == "round_of_32"].reset_index(drop=True)
        if full_bracket is not None
        else None,
        "full_knockout_bracket": full_bracket,
        "last_knockout_results": pd.DataFrame(last_knockout_rows).reset_index(drop=True)
        if last_knockout_rows is not None
        else None,
        "knockout_note": (
            "Full knockout simulation supplies venue context, then applies extra time and penalties."
            if last_knockout_rows is not None
            else "Full knockout simulation requires a 12-group bracket and a fitted protocol-compatible model."
        ),
        "path_traces": pd.DataFrame(trace_rows) if collect_traces else None,
    }


def simulate_tournament(
    fixtures: pd.DataFrame,
    n_sims: int = 200,
    rng_seed: int = 42,
    model: MatchPredictionModel | None = None,
    collect_traces: bool = False,
    model_variant: str | None = None,
    show_progress: bool = False,
    progress_label: str | None = None,
    progress_update_every: int = 1000,
    penalty_strength_alpha: float = DEFAULT_PENALTY_STRENGTH_ALPHA,
    penalty_min_probability: float = DEFAULT_PENALTY_MIN_PROBABILITY,
    penalty_max_probability: float = DEFAULT_PENALTY_MAX_PROBABILITY,
) -> dict[str, Any]:
    """Run tournament-level Monte Carlo simulation.

    Full-tournament simulations use the official 2026 knockout path when a full
    12-group bracket can be formed and a baseline model is available.
    """
    if n_sims <= 0:
        raise ValueError("n_sims must be positive")
    if _can_use_fast_full_tournament(fixtures, model):
        return _simulate_tournament_fast(
            fixtures,
            n_sims=n_sims,
            rng_seed=rng_seed,
            model=model,
            collect_traces=collect_traces,
            model_variant=model_variant,
            show_progress=show_progress,
            progress_label=progress_label,
            progress_update_every=progress_update_every,
            penalty_strength_alpha=penalty_strength_alpha,
            penalty_min_probability=penalty_min_probability,
            penalty_max_probability=penalty_max_probability,
        )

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
    rate_cache: dict[tuple[str, str], tuple[float, float]] = {}
    trace_rows: list[dict[str, Any]] = []

    for sim_idx in _progress_iter(
        n_sims,
        show_progress=show_progress,
        progress_label=progress_label,
        progress_update_every=progress_update_every,
    ):
        ranked_groups = simulate_group_stage(fixtures, rng=rng, model=model)
        advancers = advance_from_groups(ranked_groups, rng=rng)
        last_advancers = advancers
        qualified_teams = set(advancers["top_two"]["team"]).union(set(advancers["best_third"]["team"]))
        traces_by_team = (
            _initial_path_traces(
                {group: ranking.to_dict(orient="records") for group, ranking in ranked_groups.items()},
                qualified_teams={str(team) for team in qualified_teams},
                best_third_teams=set(advancers["best_third"]["team"].astype(str)),
                sim_id=sim_idx,
                model_variant=str(model_variant or "unknown"),
            )
            if collect_traces
            else None
        )
        for team in qualified_teams:
            qualification_counts[team] += 1

        if model is not None and len(advancers["top_two"]) >= 24 and len(advancers["best_third"]) >= 8:
            full_bracket = build_full_knockout_bracket(advancers)
            if traces_by_team is not None:
                knockout_rows = _simulate_knockout_rows(
                    full_bracket.to_dict(orient="records"),
                    model=model,
                    rng=rng,
                    rate_cache=rate_cache,
                    traces_by_team=traces_by_team,
                    penalty_strength_alpha=penalty_strength_alpha,
                    penalty_min_probability=penalty_min_probability,
                    penalty_max_probability=penalty_max_probability,
                )
                knockout_results = pd.DataFrame(knockout_rows).reset_index(drop=True)
            else:
                knockout_results = simulate_knockout_bracket(
                    full_bracket,
                    model=model,
                    rng=rng,
                    penalty_strength_alpha=penalty_strength_alpha,
                    penalty_min_probability=penalty_min_probability,
                    penalty_max_probability=penalty_max_probability,
                )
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
        if traces_by_team is not None:
            trace_rows.extend(traces_by_team[team] for team in sorted(traces_by_team))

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
            "Full knockout simulation uses extra time and mildly strength-adjusted penalties."
            if last_knockout_results is not None
            else "Full knockout simulation requires a 12-group bracket and a fitted protocol-compatible model."
        ),
        "path_traces": pd.DataFrame(trace_rows) if collect_traces else None,
    }
