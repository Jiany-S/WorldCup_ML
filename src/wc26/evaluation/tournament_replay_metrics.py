"""Metrics for historical World Cup tournament replay validation."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from wc26.evaluation.metrics import PROBABILITY_COLUMNS, validate_probability_columns


STAGE_ORDER = {
    "group": 0,
    "group_stage": 0,
    "round_of_16": 1,
    "quarter_final": 2,
    "semi_final": 3,
    "third_place": 3,
    "final": 4,
    "runner_up": 4,
    "champion": 5,
}


def match_replay_metrics(predictions: pd.DataFrame, actual_results: pd.DataFrame) -> dict[str, float]:
    """Compute match-level replay metrics from fixture predictions and actual scores."""
    if predictions.empty and actual_results.empty:
        return _nan_metrics(
            [
                "match_log_loss",
                "match_brier_score",
                "goal_mae",
                "exact_score_accuracy",
                "favorite_calibration",
                "draw_calibration",
                "upset_capture_score",
            ]
        )
    required_pred = {"fixture_id", "p_team_a_win", "p_draw", "p_team_b_win", "lambda_a", "lambda_b"}
    required_actual = {"fixture_id", "goals_a", "goals_b"}
    if not required_pred.issubset(predictions.columns) or not required_actual.issubset(actual_results.columns):
        raise ValueError("Replay needs IDs, both score rates, all three probabilities and regulation goals")

    keys = ["fixture_id"] + [k for k in ("team_a", "team_b") if k in predictions and k in actual_results]
    if any(frame.fixture_id.isna().any() or not frame.fixture_id.is_unique for frame in (predictions, actual_results)):
        raise ValueError("Replay requires unique, non-missing fixture IDs")
    pred = predictions[[*keys, *PROBABILITY_COLUMNS, "lambda_a", "lambda_b"]]
    merged = pred.merge(actual_results[[*keys, "goals_a", "goals_b"]], on=keys, validate="1:1")
    if not len(predictions) == len(merged) == len(actual_results):
        raise ValueError("Replay fixture IDs or team order do not match")
    for field in ("goals_a", "goals_b", "lambda_a", "lambda_b"):
        values = pd.to_numeric(merged[field], errors="coerce").to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f"Invalid replay values for {field}")
        if field.startswith("goals_") and not np.equal(values, np.floor(values)).all():
            raise ValueError("Regulation goals must be whole numbers")
        merged[field] = values
    validate_probability_columns(merged)
    probs = merged[PROBABILITY_COLUMNS].astype(float)
    goals_a, goals_b = merged["goals_a"], merged["goals_b"]
    outcome_idx = np.where(goals_a > goals_b, 0, np.where(goals_a == goals_b, 1, 2))
    chosen = probs.to_numpy()[np.arange(len(probs)), outcome_idx]
    one_hot = np.zeros((len(probs), 3), dtype=float)
    one_hot[np.arange(len(probs)), outcome_idx] = 1.0

    lambda_a, lambda_b = merged["lambda_a"], merged["lambda_b"]
    favorite_idx = probs.to_numpy().argmax(axis=1)
    draw_pred = probs["p_draw"].to_numpy()
    favorite_correct = favorite_idx == outcome_idx
    upset_actual = (favorite_idx != outcome_idx) & (favorite_idx != 1)

    return {
        "match_log_loss": float(-np.log(chosen.clip(min=1e-12)).mean()),
        "match_brier_score": float(np.mean(np.sum((probs.to_numpy() - one_hot) ** 2, axis=1))),
        "goal_mae": float(np.mean(np.abs(lambda_a - goals_a) + np.abs(lambda_b - goals_b)) / 2.0),
        "exact_score_accuracy": float(((np.rint(lambda_a) == goals_a) & (np.rint(lambda_b) == goals_b)).mean()),
        "favorite_calibration": float(favorite_correct.mean()),
        "draw_calibration": float(np.mean(np.abs(draw_pred - (outcome_idx == 1).astype(float)))),
        "upset_capture_score": float(upset_actual.mean()),
    }


def tournament_replay_metrics(
    stage_rates: pd.DataFrame,
    champion_rates: pd.DataFrame,
    actual_results: pd.DataFrame,
) -> dict[str, float]:
    """Compute tournament-level metrics against the actual achieved stages."""
    actual = actual_stage_summary(actual_results)
    if stage_rates.empty or not actual:
        return _nan_metrics(
            [
                "actual_champion_probability",
                "actual_runner_up_reach_final_probability",
                "actual_semi_finalists_reach_semi_probability",
                "actual_quarter_finalists_reach_quarter_probability",
                "stage_probability_rank_correlation",
                "average_probability_assigned_to_actual_stage",
                "overconfidence_score",
            ]
        )
    stage = stage_rates.set_index("team")
    if not stage.index.is_unique:
        raise ValueError("Duplicate stage probabilities")
    champ_team = actual.get("champion")
    runner_up = actual.get("runner_up")
    semi = actual.get("semi_finalists", set())
    quarter = actual.get("quarter_finalists", set())
    champion_probability = _team_probability(champion_rates, champ_team, "champion_rate")
    runner_probability = _team_probability(stage_rates, runner_up, "reach_final_rate")
    semi_probability = _mean_probability(stage_rates, semi, "reach_semi_final_rate")
    quarter_probability = _mean_probability(stage_rates, quarter, "reach_quarter_final_rate")

    achieved = pd.Series({team: STAGE_ORDER.get(stage_name, 0) for team, stage_name in actual.get("stage_by_team", {}).items()})
    common = [team for team in achieved.index if team in stage.index]
    if common:
        stage_prob = stage.loc[common, "champion_rate"].rank(method="average")
        actual_rank = achieved.loc[common].rank(method="average")
        rank_corr = float(stage_prob.corr(actual_rank)) if len(common) > 1 else float("nan")
        assigned = [
            _actual_stage_probability(stage.loc[team], str(actual["stage_by_team"][team]))
            for team in common
        ]
        avg_assigned = float(np.nanmean(assigned))
    else:
        rank_corr = float("nan")
        avg_assigned = float("nan")

    max_champ = float(pd.to_numeric(champion_rates.get("champion_rate", pd.Series(dtype=float)), errors="coerce").max()) if not champion_rates.empty else float("nan")
    overconfidence = float(max_champ - champion_probability) if np.isfinite(max_champ) and np.isfinite(champion_probability) else float("nan")
    result = {
        "actual_champion_probability": champion_probability,
        "actual_runner_up_reach_final_probability": runner_probability,
        "actual_semi_finalists_reach_semi_probability": semi_probability,
        "actual_quarter_finalists_reach_quarter_probability": quarter_probability,
        "stage_probability_rank_correlation": rank_corr,
        "average_probability_assigned_to_actual_stage": avg_assigned,
        "overconfidence_score": overconfidence,
    }
    if champ_team and set(stage.index) == set(achieved.index):
        scores = stage_scores(stage_rates, actual_results)
        result.update({key + "_brier": float(value) for key, value in scores.groupby("stage").squared_error.mean().items()})
        result["mean_stage_brier"] = float(scores.squared_error.mean())
    return result


def stage_scores(stage_rates: pd.DataFrame, actual_results: pd.DataFrame) -> pd.DataFrame:
    """Score all five cumulative advancement events for every 32-team replay entrant."""
    actual = actual_stage_summary(actual_results)
    rates = stage_rates.set_index("team")
    if not rates.index.is_unique or not actual.get("champion") or set(rates.index) != set(actual["stage_by_team"]):
        raise ValueError("Expected the full replay population and a resolved final")
    achieved = pd.Series(actual["stage_by_team"]).map(STAGE_ORDER).reindex(rates.index)
    rows = []
    previous = np.ones(len(rates))
    for level, key in enumerate(("reach_round_of_16", "reach_quarter_final", "reach_semi_final",
                                 "reach_final", "champion"), start=1):
        column = "qualify_rate" if level == 1 and key + "_rate" not in rates else key + "_rate"
        p = rates[column].to_numpy(dtype=float)
        if not np.isfinite(p).all() or (p < 0).any() or (p > previous + 1e-12).any():
            raise ValueError("Stage probabilities must be finite and nested")
        truth = (achieved.to_numpy() >= level).astype(int)
        rows.append(pd.DataFrame(dict(team=rates.index, stage=key, probability=p,
                                      reached=truth, squared_error=(p - truth) ** 2)))
        previous = p
    return pd.concat(rows, ignore_index=True)


def actual_stage_summary(actual_results: pd.DataFrame) -> dict[str, Any]:
    """Infer champion, runner-up, semi-finalists, and quarter-finalists from results."""
    if actual_results.empty or not {"team_a", "team_b", "goals_a", "goals_b"}.issubset(actual_results.columns):
        return {}
    rows = actual_results.copy()
    if "stage" in rows.columns:
        stage_source = rows["stage"]
    else:
        stage_source = pd.Series([""] * len(rows), index=rows.index)
    rows["stage_key"] = stage_source.astype(str).str.lower().str.replace(" ", "_").str.replace("-", "_")
    winners: dict[str, str] = {}
    losers: dict[str, str] = {}
    for row in rows.itertuples(index=False):
        stage = str(getattr(row, "stage_key", ""))
        if stage in ("group", "group_stage", ""):
            continue
        winner = _fixture_winner(row)
        loser = str(row.team_b) if winner == str(row.team_a) else str(row.team_a)
        winners[stage] = winner
        losers[stage] = loser

    stage_by_team = {team: "group_stage" for team in sorted(set(rows["team_a"].astype(str)).union(rows["team_b"].astype(str)))}
    for stage_name, reached_stage in (
        ("round_of_16", "round_of_16"),
        ("quarter_final", "quarter_final"),
        ("semi_final", "semi_final"),
        ("final", "runner_up"),
    ):
        for row in rows[rows["stage_key"].eq(stage_name)].itertuples(index=False):
            stage_by_team[str(row.team_a)] = reached_stage
            stage_by_team[str(row.team_b)] = reached_stage
    champion = winners.get("final")
    runner_up = losers.get("final")
    if champion:
        stage_by_team[champion] = "champion"
    if runner_up:
        stage_by_team[runner_up] = "runner_up"

    semi_teams = set()
    for row in rows[rows["stage_key"].isin(["semi_final", "final"])].itertuples(index=False):
        semi_teams.update([str(row.team_a), str(row.team_b)])
    quarter_teams = set(semi_teams)
    for row in rows[rows["stage_key"].isin(["quarter_final"])].itertuples(index=False):
        quarter_teams.update([str(row.team_a), str(row.team_b)])
    return {
        "champion": champion,
        "runner_up": runner_up,
        "semi_finalists": semi_teams,
        "quarter_finalists": quarter_teams,
        "stage_by_team": stage_by_team,
    }


def _fixture_winner(row: Any) -> str:
    goals_a, goals_b = float(row.goals_a), float(row.goals_b)
    if not np.isfinite([goals_a, goals_b]).all():
        raise ValueError("Unresolved knockout winner")
    winner = getattr(row, "knockout_winner", None)
    if winner is not None and not pd.isna(winner) and str(winner).strip():
        if str(winner) not in (str(row.team_a), str(row.team_b)):
            raise ValueError("Invalid knockout winner")
        if goals_a != goals_b and (goals_a > goals_b) != (str(winner) == str(row.team_a)):
            raise ValueError("Knockout winner contradicts regulation score")
        return str(winner)
    if goals_a == goals_b:
        raise ValueError("Unresolved knockout winner")
    if goals_a > goals_b:
        return str(getattr(row, "team_a"))
    return str(getattr(row, "team_b"))


def _team_probability(frame: pd.DataFrame, team: str | None, column: str) -> float:
    if team is None or frame.empty or column not in frame.columns:
        return float("nan")
    rows = frame[frame["team"].astype(str).eq(str(team))]
    if rows.empty:
        return float("nan")
    return float(pd.to_numeric(rows[column], errors="coerce").iloc[0])


def _mean_probability(frame: pd.DataFrame, teams: set[str], column: str) -> float:
    if not teams or frame.empty or column not in frame.columns:
        return float("nan")
    values = [_team_probability(frame, team, column) for team in teams]
    values = [value for value in values if np.isfinite(value)]
    return float(np.mean(values)) if values else float("nan")


def _actual_stage_probability(row: pd.Series, stage_name: str) -> float:
    """Probability of finishing at the observed stage, excluding later rounds."""
    final = float(row.get("reach_final_rate", np.nan))
    semi = float(row.get("reach_semi_final_rate", np.nan))
    quarter = float(row.get("reach_quarter_final_rate", np.nan))
    reached = float(row.get("reach_round_of_16_rate", row.get("qualify_rate", np.nan)))
    if stage_name == "champion":
        return float(row.get("champion_rate", np.nan))
    if stage_name == "runner_up":
        return final - float(row.get("champion_rate", np.nan))
    if stage_name == "semi_final":
        return semi - final
    if stage_name == "quarter_final":
        return quarter - semi
    if stage_name == "round_of_16":
        return reached - quarter
    return 1.0 - reached


def _nan_metrics(names: list[str]) -> dict[str, float]:
    return {name: float("nan") for name in names}
