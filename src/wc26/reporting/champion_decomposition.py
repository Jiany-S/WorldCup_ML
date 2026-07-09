"""Champion-rate decomposition and tournament realism helpers."""

from __future__ import annotations

from typing import Any

import pandas as pd


KNOCKOUT_OPPONENT_COLUMNS: dict[str, str] = {
    "round_of_32": "round_of_32_opponent",
    "round_of_16": "round_of_16_opponent",
    "quarter_final": "quarter_final_opponent",
    "semi_final": "semi_final_opponent",
    "final": "final_opponent",
}


def champion_top15_by_model(champion_rates_by_model: pd.DataFrame) -> pd.DataFrame:
    """Return top-15 champion rates for each simulated model variant."""
    if champion_rates_by_model.empty:
        return pd.DataFrame()
    rows: list[pd.DataFrame] = []
    for variant, frame in champion_rates_by_model.groupby("model_variant"):
        top = frame.sort_values("champion_rate", ascending=False).head(15).copy()
        top.insert(0, "rank", range(1, len(top) + 1))
        top["model_variant"] = variant
        rows.append(top[["model_variant", "rank", "team", "champion_rate"]])
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def champion_disagreement(champion_rates_by_model: pd.DataFrame) -> pd.DataFrame:
    """Summarize teams with the largest champion-rate spread across variants."""
    if champion_rates_by_model.empty:
        return pd.DataFrame()
    pivot = champion_rates_by_model.pivot_table(
        index="team",
        columns="model_variant",
        values="champion_rate",
        aggfunc="first",
    ).fillna(0.0)
    out = pivot.reset_index()
    variants = [col for col in out.columns if col != "team"]
    if not variants:
        return pd.DataFrame()
    out["min_champion_rate"] = out[variants].min(axis=1)
    out["max_champion_rate"] = out[variants].max(axis=1)
    out["champion_rate_spread"] = out["max_champion_rate"] - out["min_champion_rate"]
    return out.sort_values("champion_rate_spread", ascending=False, ignore_index=True)


def opponent_frequencies_from_traces(
    traces: pd.DataFrame,
    fixtures: pd.DataFrame,
    *,
    num_sims: int,
    model_variant: str,
) -> pd.DataFrame:
    """Summarize group and knockout opponent frequencies from path traces."""
    rows: list[dict[str, Any]] = []
    teams = sorted(set(fixtures["team_a"].astype(str)).union(set(fixtures["team_b"].astype(str))))
    for team in teams:
        group_opponents = sorted(
            {
                str(row["team_b"]) if str(row["team_a"]) == team else str(row["team_a"])
                for row in fixtures.to_dict(orient="records")
                if str(row.get("team_a")) == team or str(row.get("team_b")) == team
            }
        )
        for opponent in group_opponents:
            rows.append(
                {
                    "model_variant": model_variant,
                    "team": team,
                    "round": "group",
                    "opponent": opponent,
                    "count": int(num_sims),
                    "frequency_over_all_sims": 1.0,
                    "reached_round_count": int(num_sims),
                    "frequency_given_reached_round": 1.0,
                }
            )
    if not traces.empty:
        for variant, team_df in traces.groupby(["model_variant", "team"]):
            variant_name, team = variant
            for round_name, col in KNOCKOUT_OPPONENT_COLUMNS.items():
                opponents = team_df[col].dropna().astype(str).str.strip()
                opponents = opponents[opponents.ne("")]
                reached = int(len(opponents))
                for opponent, count in opponents.value_counts().items():
                    rows.append(
                        {
                            "model_variant": variant_name,
                            "team": team,
                            "round": round_name,
                            "opponent": opponent,
                            "count": int(count),
                            "frequency_over_all_sims": float(count / num_sims),
                            "reached_round_count": reached,
                            "frequency_given_reached_round": float(count / reached) if reached else 0.0,
                        }
                    )
    return pd.DataFrame(rows)


def pairwise_strength_rank(pairwise: pd.DataFrame) -> pd.DataFrame:
    """Rank teams from an ordered pairwise matrix using expected points."""
    if pairwise.empty or not {"team_a", "p_team_a_win", "p_draw"}.issubset(pairwise.columns):
        return pd.DataFrame(columns=["team", "pairwise_strength_score", "pairwise_strength_rank", "strength_value", "strength_source"])
    out = pairwise.copy()
    out["pairwise_strength_score"] = 3.0 * pd.to_numeric(out["p_team_a_win"], errors="coerce").fillna(0.0) + pd.to_numeric(out["p_draw"], errors="coerce").fillna(0.0)
    grouped = out.groupby("team_a", as_index=False)["pairwise_strength_score"].mean().rename(columns={"team_a": "team"})
    grouped["strength_value"] = grouped["pairwise_strength_score"]
    grouped["strength_source"] = "pairwise_matrix"
    grouped["pairwise_strength_rank"] = grouped["pairwise_strength_score"].rank(method="first", ascending=False).astype(int)
    return grouped.sort_values("pairwise_strength_rank", ignore_index=True)


def team_strength_rank(fixtures: pd.DataFrame, fixture_predictions: pd.DataFrame) -> pd.DataFrame:
    """Build a fallback strength ranking from team ratings or predicted lambdas."""
    rows: list[dict[str, Any]] = []
    for frame in (fixtures, fixture_predictions):
        for side in ("a", "b"):
            team_col = f"team_{side}"
            for rating_col in (f"team_{side}_rating", f"team_{side}_elo_rating", f"rating_{side}"):
                if {team_col, rating_col}.issubset(frame.columns):
                    values = pd.to_numeric(frame[rating_col], errors="coerce")
                    rows.extend(
                        {"team": str(team), "strength_value": float(value)}
                        for team, value in zip(frame[team_col], values)
                        if pd.notna(value)
                    )
    if not rows and not fixture_predictions.empty:
        for row in fixture_predictions.to_dict("records"):
            if "lambda_a" in row and "lambda_b" in row:
                rows.append({"team": str(row["team_a"]), "strength_value": float(row["lambda_a"]) - float(row["lambda_b"])})
                rows.append({"team": str(row["team_b"]), "strength_value": float(row["lambda_b"]) - float(row["lambda_a"])})
    if not rows:
        return pd.DataFrame(
            columns=[
                "team",
                "fallback_rating_strength_score",
                "fallback_strength_rank",
                "strength_value",
                "strength_source",
            ]
        )
    out = pd.DataFrame(rows).groupby("team", as_index=False)["strength_value"].mean()
    out["fallback_rating_strength_score"] = out["strength_value"]
    out["fallback_strength_rank"] = out["fallback_rating_strength_score"].rank(method="first", ascending=False).astype(int)
    out["strength_source"] = "rating_fallback"
    return out.sort_values("fallback_strength_rank", ignore_index=True)


def combine_strength_sources(pairwise_strength: pd.DataFrame, fallback_strength: pd.DataFrame) -> pd.DataFrame:
    """Combine pairwise and fallback strength without mixing score scales."""
    pairwise = pairwise_strength.copy() if pairwise_strength is not None else pd.DataFrame()
    fallback = fallback_strength.copy() if fallback_strength is not None else pd.DataFrame()
    columns = [
        "team",
        "pairwise_strength_rank",
        "pairwise_strength_score",
        "fallback_strength_rank",
        "fallback_rating_strength_score",
        "strength_value",
        "strength_source",
    ]
    if pairwise.empty and fallback.empty:
        return pd.DataFrame(columns=columns)
    if pairwise.empty:
        out = fallback.copy()
        out["pairwise_strength_rank"] = pd.NA
        out["pairwise_strength_score"] = pd.NA
        return out.reindex(columns=columns)
    out = pairwise.copy()
    if not fallback.empty:
        existing = set(out["team"].astype(str))
        fallback_only = fallback[~fallback["team"].astype(str).isin(existing)].copy()
        out["fallback_strength_rank"] = out["team"].map(dict(zip(fallback["team"], fallback["fallback_strength_rank"])))
        out["fallback_rating_strength_score"] = out["team"].map(dict(zip(fallback["team"], fallback["fallback_rating_strength_score"])))
        if not fallback_only.empty:
            fallback_only["pairwise_strength_rank"] = pd.NA
            fallback_only["pairwise_strength_score"] = pd.NA
            out = pd.concat([out, fallback_only.dropna(axis=1, how="all")], ignore_index=True)
    else:
        out["fallback_strength_rank"] = pd.NA
        out["fallback_rating_strength_score"] = pd.NA
    out["strength_source"] = out["strength_source"].fillna("missing")
    return out.reindex(columns=columns)


def champion_decomposition(stage_rates: pd.DataFrame, opponent_freq: pd.DataFrame, strength: pd.DataFrame) -> pd.DataFrame:
    """Decompose champion rates into conversion, path, and strength diagnostics."""
    out = stage_rates.copy()
    champion_rate = pd.to_numeric(out["champion_rate"], errors="coerce")
    final_rate = pd.to_numeric(out["reach_final_rate"], errors="coerce")
    semifinal_rate = pd.to_numeric(out.get("reach_semi_final_rate", pd.Series(0.0, index=out.index)), errors="coerce")
    quarterfinal_rate = pd.to_numeric(out.get("reach_quarter_final_rate", pd.Series(0.0, index=out.index)), errors="coerce")
    out["champion_given_final"] = (champion_rate / final_rate.where(final_rate.gt(0))).fillna(0.0).astype(float)
    out["final_given_semifinal"] = (final_rate / semifinal_rate.where(semifinal_rate.gt(0))).fillna(0.0).astype(float)
    out["semifinal_given_quarterfinal"] = (semifinal_rate / quarterfinal_rate.where(quarterfinal_rate.gt(0))).fillna(0.0).astype(float)
    if not strength.empty and "pairwise_strength_score" in strength.columns:
        pairwise_values = pd.to_numeric(strength["pairwise_strength_score"], errors="coerce")
        fallback_values = pd.to_numeric(strength.get("fallback_rating_strength_score", pd.Series(index=strength.index)), errors="coerce")
        strength_values = pairwise_values.where(pairwise_values.notna(), fallback_values)
        strength_lookup = dict(zip(strength["team"], strength_values))
    else:
        strength_lookup = {}
    difficulties = []
    for team, frame in opponent_freq.groupby("team") if not opponent_freq.empty else []:
        knock = frame[frame["round"].ne("group")].copy()
        if knock.empty:
            avg = 0.0
        else:
            values = knock["opponent"].map(strength_lookup).fillna(0.0)
            weights = pd.to_numeric(knock["frequency_over_all_sims"], errors="coerce").fillna(0.0)
            avg = float((values * weights).sum() / weights.sum()) if weights.sum() > 0 else 0.0
        group = frame[frame["round"].eq("group")]
        group_values = group["opponent"].map(strength_lookup).fillna(0.0)
        group_avg = float(group_values.mean()) if len(group_values) else 0.0
        difficulties.append({"team": team, "average_opponent_strength_faced": group_avg, "average_knockout_path_difficulty": avg})
    difficulty = pd.DataFrame(difficulties, columns=["team", "average_opponent_strength_faced", "average_knockout_path_difficulty"])
    out = out.merge(difficulty, on="team", how="left").merge(
        strength[
            [
                column
                for column in [
                    "team",
                    "pairwise_strength_rank",
                    "pairwise_strength_score",
                    "fallback_strength_rank",
                    "fallback_rating_strength_score",
                    "strength_source",
                ]
                if column in strength.columns
            ]
        ],
        on="team",
        how="left",
    )
    out["average_opponent_strength_faced"] = pd.to_numeric(out["average_opponent_strength_faced"], errors="coerce").fillna(0.0)
    out["average_knockout_path_difficulty"] = pd.to_numeric(out["average_knockout_path_difficulty"], errors="coerce").fillna(0.0)
    out["pairwise_strength_rank"] = pd.to_numeric(out["pairwise_strength_rank"], errors="coerce")
    out["pairwise_strength_score"] = pd.to_numeric(out.get("pairwise_strength_score"), errors="coerce")
    out["fallback_strength_rank"] = pd.to_numeric(out.get("fallback_strength_rank"), errors="coerce")
    out["fallback_rating_strength_score"] = pd.to_numeric(out.get("fallback_rating_strength_score"), errors="coerce")
    out["strength_source"] = out.get("strength_source", pd.Series(index=out.index, dtype=object)).fillna("missing")
    out["champion_rank"] = pd.to_numeric(out["champion_rate"], errors="coerce").rank(method="first", ascending=False).astype(int)
    out["champion_minus_pairwise_rank"] = out["champion_rank"] - out["pairwise_strength_rank"]
    out["overall_strength_rank"] = out["pairwise_strength_rank"].where(out["pairwise_strength_rank"].notna(), out["fallback_strength_rank"])
    out["champion_minus_overall_strength_rank"] = out["champion_rank"] - out["overall_strength_rank"]
    out["path_difficulty_rank"] = out["average_knockout_path_difficulty"].rank(method="first", ascending=False).astype(int)
    mean_difficulty = float(out["average_knockout_path_difficulty"].mean()) if len(out) else 0.0
    out["path_advantage_score"] = mean_difficulty - out["average_knockout_path_difficulty"]
    out["tournament_path_advantage_score"] = out["path_advantage_score"]
    return out.sort_values("champion_rate", ascending=False, ignore_index=True)


def suspicion_flags(
    decomposition: pd.DataFrame,
    champion_by_model: pd.DataFrame,
    calibration_confidence: pd.DataFrame,
    *,
    champion_threshold: float = 0.03,
) -> pd.DataFrame:
    """Return compact warning flags for model-card review."""
    rows: list[dict[str, Any]] = []
    if not decomposition.empty:
        top_champs = set(decomposition.sort_values("champion_rate", ascending=False).head(10)["team"])
        pairwise_only = decomposition[pd.to_numeric(decomposition["pairwise_strength_rank"], errors="coerce").notna()]
        top_strength = set(pairwise_only.sort_values("pairwise_strength_rank", na_position="last").head(10)["team"])
        overlap = len(top_champs & top_strength)
        if overlap < 6:
            rows.append({"flag": "low_champion_pairwise_top10_overlap", "team": "", "severity": "warning", "details": f"overlap={overlap}/10"})
        for limit, threshold in ((25, champion_threshold), (30, 0.02)):
            weak_high = decomposition[
                (pd.to_numeric(decomposition["pairwise_strength_rank"], errors="coerce") > limit)
                & (pd.to_numeric(decomposition["champion_rate"], errors="coerce") > threshold)
            ]
            for row in weak_high.itertuples(index=False):
                rows.append({"flag": f"high_champion_outside_top{limit}_strength", "team": row.team, "severity": "warning", "details": f"champion_rate={row.champion_rate:.4f}; strength_rank={row.pairwise_strength_rank}"})
        high_conversion = decomposition[
            (pd.to_numeric(decomposition["pairwise_strength_rank"], errors="coerce") > 16)
            & (pd.to_numeric(decomposition["champion_rate"], errors="coerce") > 0.02)
            & (pd.to_numeric(decomposition["champion_given_final"], errors="coerce") > 0.58)
        ]
        for row in high_conversion.itertuples(index=False):
            rows.append({"flag": "high_champion_given_final_non_elite", "team": row.team, "severity": "warning", "details": f"champion_given_final={row.champion_given_final:.4f}"})
    if not champion_by_model.empty:
        disagreement = champion_disagreement(champion_by_model)
        for row in disagreement.head(5).itertuples(index=False):
            if getattr(row, "champion_rate_spread", 0.0) > 0.05:
                rows.append({"flag": "large_model_disagreement", "team": row.team, "severity": "info", "details": f"champion_rate_spread={row.champion_rate_spread:.4f}"})
    if not calibration_confidence.empty:
        high_bins = calibration_confidence[pd.to_numeric(calibration_confidence["count"], errors="coerce") > 0].tail(3)
        gap = (pd.to_numeric(high_bins.get("confidence_mean", 0), errors="coerce") - pd.to_numeric(high_bins.get("accuracy", 0), errors="coerce")).abs().max()
        if pd.notna(gap) and float(gap) > 0.08:
            rows.append({"flag": "calibration_confidence_gap", "team": "", "severity": "warning", "details": f"max high-confidence gap={float(gap):.4f}"})
    return pd.DataFrame(rows, columns=["flag", "team", "severity", "details"])
