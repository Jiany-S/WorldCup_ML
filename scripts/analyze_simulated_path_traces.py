"""Analyze simulated World Cup path traces without changing model behavior."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from scripts import diagnose_simulated_paths
from wc26.utils.script_runner import load_csv_frame, load_yaml_config, run_script


TRACE_COLUMNS = diagnose_simulated_paths.TRACE_COLUMNS
OPPONENT_COLUMNS = diagnose_simulated_paths.OPPONENT_STAGE_COLUMNS
FREQUENCY_COLUMNS = diagnose_simulated_paths.OPPONENT_FREQUENCY_COLUMNS
ROUNDS = ["round_of_32", "round_of_16", "quarter_final", "semi_final", "final"]
ROUND_LABELS = {
    "round_of_32": "R32",
    "round_of_16": "R16",
    "quarter_final": "QF",
    "semi_final": "SF",
    "final": "Final",
}
ROUND_INDEX = {round_name: idx for idx, round_name in enumerate(ROUNDS, start=1)}
SELECTED_TEAMS = "Argentina,Morocco,Iran,Belgium,Portugal,Spain,Brazil,France,Germany,England"
PAIR_COMPARISONS = [
    ("Argentina", "Brazil"),
    ("Morocco", "France"),
    ("Iran", "Germany"),
    ("Belgium", "England"),
    ("Portugal", "Spain"),
]
PATH_BY_SIM_COLUMNS = [
    "sim_id",
    "model_variant",
    "team",
    "qualified_as",
    "group_finish_position",
    "eliminated_stage",
    "champion",
    "knockout_rounds_played",
    "path_opponent_count",
    "path_avg_opponent_strength",
    "path_max_opponent_strength",
    "path_min_opponent_strength",
    "path_top_5_opponents",
    "path_top_10_opponents",
    "path_top_16_opponents",
    "path_bottom_16_opponents",
    "pre_final_top_10_opponents",
    "final_opponent_strength",
    "avoided_top_10_until_final",
    "avoided_top_10_until_semi",
    "first_top_10_round",
    "first_top_16_round",
]


def _parse_teams(raw: str) -> list[str]:
    return [team.strip() for team in raw.split(",") if team.strip()]


def _display_path(path: str | Path) -> str:
    raw = Path(path)
    resolved = raw if raw.is_absolute() else ROOT / raw
    try:
        return resolved.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return raw.as_posix()


def _console_safe(text: str) -> str:
    encoding = sys.stdout.encoding or "utf-8"
    return text.encode(encoding, errors="replace").decode(encoding)


def _nonempty(series: pd.Series) -> pd.Series:
    return series.notna() & series.astype(str).str.strip().ne("")


def _markdown_table(frame: pd.DataFrame, columns: list[str] | None = None, *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows available._\n"
    subset = frame if columns is None else frame.loc[:, [col for col in columns if col in frame.columns]]
    subset = subset.head(max_rows)
    headers = list(subset.columns)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in subset.itertuples(index=False):
        lines.append("| " + " | ".join("" if pd.isna(value) else str(value) for value in row) + " |")
    return "\n".join(lines) + "\n"


def validate_trace_columns(traces: pd.DataFrame) -> list[str]:
    """Return validation errors for trace columns."""
    if list(traces.columns) != TRACE_COLUMNS:
        return [f"Trace columns differ from required schema: {list(traces.columns)}"]
    return []


def validate_one_champion_per_sim(traces: pd.DataFrame) -> list[str]:
    """Return errors when a model/simulation does not have exactly one champion."""
    errors: list[str] = []
    counts = traces.assign(champion_bool=traces["champion"].astype(bool)).groupby(
        ["model_variant", "sim_id"]
    )["champion_bool"].sum()
    bad = counts[counts.ne(1)]
    if not bad.empty:
        errors.append(f"{len(bad)} model/sim groups do not have exactly one champion")
    return errors


def infer_num_sims_from_traces(traces: pd.DataFrame) -> int:
    """Infer the number of simulations per model variant from trace ids."""
    counts = traces.groupby("model_variant")["sim_id"].nunique()
    if counts.empty:
        return 0
    return int(counts.max())


def validate_trace_row_count(traces: pd.DataFrame, num_sims: int | None = None, teams_per_sim: int = 48) -> list[str]:
    """Return errors for unexpected trace row counts per model variant."""
    expected_sims = num_sims or infer_num_sims_from_traces(traces)
    rows = traces.groupby("model_variant").size()
    bad = rows[rows.ne(expected_sims * teams_per_sim)]
    if not bad.empty:
        return [f"Unexpected trace rows per variant: {bad.to_dict()}"]
    return []


def validate_no_opponents_after_elimination(traces: pd.DataFrame) -> list[str]:
    """Return errors when a team has opponents after its eliminated stage."""
    later = {
        "group_stage": ROUNDS,
        "round_of_32": ROUNDS[1:],
        "round_of_16": ROUNDS[2:],
        "quarter_final": ROUNDS[3:],
        "semi_final": ROUNDS[4:],
        "final": [],
        "champion": [],
    }
    errors = []
    for row in traces.itertuples(index=False):
        stage = str(row.eliminated_stage)
        for round_name in later.get(stage, []):
            value = getattr(row, OPPONENT_COLUMNS[round_name])
            if pd.notna(value) and str(value).strip():
                errors.append(f"{row.model_variant}/{row.sim_id}/{row.team} has {round_name} after {stage}")
                if len(errors) >= 5:
                    return errors
    return errors


def validate_qualified_as_format(traces: pd.DataFrame) -> list[str]:
    """Return errors for invalid qualified_as labels."""
    qualified = traces.loc[_nonempty(traces["qualified_as"]), "qualified_as"].astype(str)
    if not qualified.str.match(r"^[A-L][123]$").all():
        return ["qualified_as must be empty or a slot label A1-L3"]
    group_exits = traces.loc[~_nonempty(traces["qualified_as"]), "eliminated_stage"].astype(str)
    if not group_exits.empty and not group_exits.eq("group_stage").all():
        return ["empty qualified_as rows must be group_stage eliminations"]
    return []


def validate_frequency_denominators(freq: pd.DataFrame, num_sims: int | None = None) -> list[str]:
    """Return errors for malformed opponent-frequency denominators."""
    if list(freq.columns) != FREQUENCY_COLUMNS:
        return [f"Frequency columns differ from required schema: {list(freq.columns)}"]
    errors: list[str] = []
    if (freq["count"] > freq["reached_round_count"]).any():
        errors.append("count cannot exceed reached_round_count")
    if num_sims is not None:
        expected = freq["count"] / num_sims
        if not expected.round(12).eq(freq["frequency_over_all_sims"].round(12)).all():
            errors.append("frequency_over_all_sims does not equal count / num_sims")
    reached = freq["reached_round_count"].replace(0, pd.NA)
    expected_given = (freq["count"] / reached).fillna(0.0)
    if not expected_given.round(12).eq(freq["frequency_given_reached_round"].round(12)).all():
        errors.append("frequency_given_reached_round does not equal count / reached_round_count")
    return errors


def validation_summary(traces: pd.DataFrame, freq: pd.DataFrame, num_sims: int | None = None) -> pd.DataFrame:
    """Return a validation summary table for report diagnostics."""
    checks = {
        "required trace columns present": validate_trace_columns(traces),
        "trace row count": validate_trace_row_count(traces, num_sims=num_sims),
        "one champion per sim/model": validate_one_champion_per_sim(traces),
        "no opponents after elimination": validate_no_opponents_after_elimination(traces),
        "valid qualified_as labels": validate_qualified_as_format(traces),
        "frequency denominators": validate_frequency_denominators(freq, num_sims=num_sims),
    }
    return pd.DataFrame(
        [
            {"check": name, "status": "pass" if not errors else "fail", "details": "; ".join(errors)}
            for name, errors in checks.items()
        ]
    )


def build_team_strength_table(
    fixture_input: pd.DataFrame | None = None,
    team_features: pd.DataFrame | None = None,
    stage_rates: pd.DataFrame | None = None,
    champion_rates: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Build a team strength table from existing processed data.

    Higher strength_value and strength_percentile always mean a stronger team.
    """
    source = "unavailable"
    values: pd.DataFrame | None = None
    feature = team_features if team_features is not None and not team_features.empty else fixture_input
    if feature is not None and not feature.empty:
        candidates = [
            ("rating_a", "rating_b", "fixture_or_team_features:rating"),
            ("team_a_rating", "team_b_rating", "fixture_or_team_features:team_rating"),
        ]
        for col_a, col_b, candidate_source in candidates:
            if {col_a, col_b, "team_a", "team_b"}.issubset(feature.columns):
                values = pd.concat(
                    [
                        feature[["team_a", col_a]].rename(columns={"team_a": "team", col_a: "strength_value"}),
                        feature[["team_b", col_b]].rename(columns={"team_b": "team", col_b: "strength_value"}),
                    ],
                    ignore_index=True,
                )
                source = candidate_source
                break
        if values is None:
            rank_candidates = [
                ("rating_rank_a", "rating_rank_b", "fixture_or_team_features:rating_rank_inverted"),
                ("team_a_rating_rank", "team_b_rating_rank", "fixture_or_team_features:team_rating_rank_inverted"),
            ]
            for col_a, col_b, candidate_source in rank_candidates:
                if {col_a, col_b, "team_a", "team_b"}.issubset(feature.columns):
                    ranks = pd.concat(
                        [
                            feature[["team_a", col_a]].rename(columns={"team_a": "team", col_a: "raw_rank"}),
                            feature[["team_b", col_b]].rename(columns={"team_b": "team", col_b: "raw_rank"}),
                        ],
                        ignore_index=True,
                    )
                    max_rank = float(ranks["raw_rank"].max())
                    ranks["strength_value"] = max_rank + 1.0 - ranks["raw_rank"].astype(float)
                    values = ranks[["team", "strength_value"]]
                    source = candidate_source
                    break
    if values is None and stage_rates is not None and {"team", "champion_rate"}.issubset(stage_rates.columns):
        values = stage_rates[["team", "champion_rate"]].rename(columns={"champion_rate": "strength_value"})
        source = "stage_rates:champion_rate_proxy"
    if values is None and champion_rates is not None and {"team", "champion_rate"}.issubset(champion_rates.columns):
        values = champion_rates[["team", "champion_rate"]].rename(columns={"champion_rate": "strength_value"})
        source = "champion_rates:champion_rate_proxy"
    if values is None:
        return pd.DataFrame(columns=["team", "strength_source", "strength_value", "strength_rank", "strength_percentile"])

    table = values.dropna(subset=["team", "strength_value"]).copy()
    table["team"] = table["team"].astype(str)
    table["strength_value"] = pd.to_numeric(table["strength_value"], errors="coerce")
    table = table.dropna(subset=["strength_value"]).groupby("team", as_index=False)["strength_value"].mean()
    table["strength_source"] = source
    table["strength_rank"] = table["strength_value"].rank(method="dense", ascending=False).astype(int)
    table["strength_percentile"] = table["strength_value"].rank(method="average", pct=True, ascending=True)
    return table[["team", "strength_source", "strength_value", "strength_rank", "strength_percentile"]].sort_values(
        "strength_rank", ignore_index=True
    )


def compute_opponent_frequencies(traces: pd.DataFrame, teams: list[str] | None = None) -> pd.DataFrame:
    """Compute opponent frequency rows from traces."""
    selected = traces if teams is None else traces[traces["team"].isin(teams)]
    rows: list[dict[str, Any]] = []
    sim_counts = selected.groupby("model_variant")["sim_id"].nunique().to_dict()
    for (variant, team), team_df in selected.groupby(["model_variant", "team"]):
        num_sims = int(sim_counts.get(variant, 0))
        for round_name, col in OPPONENT_COLUMNS.items():
            opponents = team_df[col].dropna().astype(str).str.strip()
            opponents = opponents[opponents.ne("")]
            reached_round_count = int(len(opponents))
            for opponent, count in opponents.value_counts().items():
                rows.append(
                    {
                        "model_variant": variant,
                        "team": team,
                        "round": round_name,
                        "opponent": opponent,
                        "count": int(count),
                        "frequency_over_all_sims": float(count / num_sims) if num_sims else 0.0,
                        "reached_round_count": reached_round_count,
                        "frequency_given_reached_round": float(count / reached_round_count)
                        if reached_round_count
                        else 0.0,
                    }
                )
    return pd.DataFrame(rows, columns=FREQUENCY_COLUMNS)


def _opponent_rows(traces: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for trace in traces[traces["team"].isin(teams)].itertuples(index=False):
        for round_name, col in OPPONENT_COLUMNS.items():
            opponent = getattr(trace, col)
            if pd.notna(opponent) and str(opponent).strip():
                rows.append(
                    {
                        "sim_id": trace.sim_id,
                        "model_variant": trace.model_variant,
                        "team": trace.team,
                        "round": round_name,
                        "opponent": str(opponent),
                    }
                )
    return pd.DataFrame(rows)


def _enrich_opponents(opponents: pd.DataFrame, strength: pd.DataFrame) -> pd.DataFrame:
    if opponents.empty:
        return opponents.assign(
            strength_value=pd.Series(dtype=float),
            strength_rank=pd.Series(dtype=float),
            strength_percentile=pd.Series(dtype=float),
        )
    return opponents.merge(
        strength[["team", "strength_value", "strength_rank", "strength_percentile"]].rename(
            columns={
                "team": "opponent",
                "strength_value": "opponent_strength",
                "strength_rank": "opponent_strength_rank",
                "strength_percentile": "difficulty_index",
            }
        ),
        on="opponent",
        how="left",
    )


def compute_team_round_path_metrics(traces: pd.DataFrame, strength: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    """Compute selected-team path metrics by model variant and round."""
    opponents = _enrich_opponents(_opponent_rows(traces, teams), strength)
    sim_counts = traces.groupby("model_variant")["sim_id"].nunique().to_dict()
    total_teams = max(len(strength), 1)
    rows: list[dict[str, Any]] = []
    for variant in sorted(traces["model_variant"].astype(str).unique()):
        for team in teams:
            for round_name in ROUNDS:
                group = opponents[
                    opponents["model_variant"].eq(variant)
                    & opponents["team"].eq(team)
                    & opponents["round"].eq(round_name)
                ]
                num_sims = int(sim_counts.get(variant, 0))
                reached = int(len(group))
                counts = group["opponent"].value_counts()
                most_common = counts.index[0] if not counts.empty else None
                most_count = int(counts.iloc[0]) if not counts.empty else 0
                rank = group["opponent_strength_rank"]
                diff = group["difficulty_index"]
                rows.append(
                    {
                        "model_variant": variant,
                        "team": team,
                        "round": round_name,
                        "num_sims": num_sims,
                        "reached_round_count": reached,
                        "reached_round_rate": reached / num_sims if num_sims else 0.0,
                        "unique_opponents": int(group["opponent"].nunique()),
                        "most_common_opponent": most_common,
                        "most_common_opponent_count": most_count,
                        "most_common_opponent_rate_given_reached": most_count / reached if reached else 0.0,
                        "most_common_opponent_rate_overall": most_count / num_sims if num_sims else 0.0,
                        "avg_opponent_strength": group["opponent_strength"].mean(),
                        "median_opponent_strength": group["opponent_strength"].median(),
                        "avg_opponent_strength_rank": rank.mean(),
                        "median_opponent_strength_rank": rank.median(),
                        "top_5_opponent_rate": rank.le(5).mean() if reached else 0.0,
                        "top_10_opponent_rate": rank.le(10).mean() if reached else 0.0,
                        "top_16_opponent_rate": rank.le(16).mean() if reached else 0.0,
                        "bottom_16_opponent_rate": rank.gt(max(total_teams - 16, 0)).mean() if reached else 0.0,
                        "unrated_opponent_count": int(rank.isna().sum()),
                        "difficulty_index_mean": diff.mean(),
                        "difficulty_index_median": diff.median(),
                        "difficulty_index_p25": diff.quantile(0.25) if reached else math.nan,
                        "difficulty_index_p75": diff.quantile(0.75) if reached else math.nan,
                    }
                )
    return pd.DataFrame(rows)


def compute_path_difficulty_by_sim(traces: pd.DataFrame, strength: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    """Compute whole-path difficulty metrics per team and simulation."""
    opponents = _enrich_opponents(_opponent_rows(traces, teams), strength)
    total_teams = max(len(strength), 1)
    keys = ["model_variant", "sim_id", "team"]
    base = traces[traces["team"].isin(teams)][
        [
            "sim_id",
            "model_variant",
            "team",
            "qualified_as",
            "group_finish_position",
            "eliminated_stage",
            "champion",
        ]
    ].copy()
    if opponents.empty:
        out = base.assign(
            knockout_rounds_played=0,
            path_opponent_count=0,
            path_avg_opponent_strength=math.nan,
            path_max_opponent_strength=math.nan,
            path_min_opponent_strength=math.nan,
            path_top_5_opponents=0,
            path_top_10_opponents=0,
            path_top_16_opponents=0,
            path_bottom_16_opponents=0,
            pre_final_top_10_opponents=0,
            final_opponent_strength=math.nan,
            avoided_top_10_until_final=True,
            avoided_top_10_until_semi=True,
            first_top_10_round=None,
            first_top_16_round=None,
        )
        return out[PATH_BY_SIM_COLUMNS]

    work = opponents.copy()
    work["top_5"] = work["opponent_strength_rank"].le(5).fillna(False).astype(int)
    work["top_10"] = work["opponent_strength_rank"].le(10).fillna(False).astype(int)
    work["top_16"] = work["opponent_strength_rank"].le(16).fillna(False).astype(int)
    work["bottom_16"] = work["opponent_strength_rank"].gt(max(total_teams - 16, 0)).fillna(False).astype(int)
    work["pre_final_top_10"] = (work["round"].ne("final") & work["opponent_strength_rank"].le(10)).fillna(False).astype(int)
    work["pre_semi_top_10"] = (
        work["round"].isin(["round_of_32", "round_of_16", "quarter_final"])
        & work["opponent_strength_rank"].le(10)
    ).fillna(False).astype(int)
    grouped = work.groupby(keys, as_index=False).agg(
        knockout_rounds_played=("opponent", "size"),
        path_opponent_count=("opponent", "size"),
        path_avg_opponent_strength=("difficulty_index", "mean"),
        path_max_opponent_strength=("difficulty_index", "max"),
        path_min_opponent_strength=("difficulty_index", "min"),
        path_top_5_opponents=("top_5", "sum"),
        path_top_10_opponents=("top_10", "sum"),
        path_top_16_opponents=("top_16", "sum"),
        path_bottom_16_opponents=("bottom_16", "sum"),
        pre_final_top_10_opponents=("pre_final_top_10", "sum"),
        pre_semi_top_10_opponents=("pre_semi_top_10", "sum"),
    )
    final_strength = (
        work[work["round"].eq("final")]
        .groupby(keys, as_index=False)["difficulty_index"]
        .first()
        .rename(columns={"difficulty_index": "final_opponent_strength"})
    )
    first_top10 = _first_elite_round(work, "top_10", "first_top_10_round")
    first_top16 = _first_elite_round(work, "top_16", "first_top_16_round")
    out = base.merge(grouped, on=keys, how="left")
    out = out.merge(final_strength, on=keys, how="left")
    out = out.merge(first_top10, on=keys, how="left")
    out = out.merge(first_top16, on=keys, how="left")
    count_cols = [
        "knockout_rounds_played",
        "path_opponent_count",
        "path_top_5_opponents",
        "path_top_10_opponents",
        "path_top_16_opponents",
        "path_bottom_16_opponents",
        "pre_final_top_10_opponents",
        "pre_semi_top_10_opponents",
    ]
    out[count_cols] = out[count_cols].fillna(0).astype(int)
    out["avoided_top_10_until_final"] = out["pre_final_top_10_opponents"].eq(0)
    out["avoided_top_10_until_semi"] = out["pre_semi_top_10_opponents"].eq(0)
    out = out.drop(columns=["pre_semi_top_10_opponents"])
    return out[PATH_BY_SIM_COLUMNS]


def _first_elite_round(work: pd.DataFrame, flag_col: str, output_col: str) -> pd.DataFrame:
    elite = work[work[flag_col].eq(1)].copy()
    if elite.empty:
        return pd.DataFrame(columns=["model_variant", "sim_id", "team", output_col])
    elite["round_index"] = elite["round"].map(ROUND_INDEX)
    first = elite.sort_values("round_index").groupby(["model_variant", "sim_id", "team"], as_index=False).first()
    first[output_col] = first["round"].map(ROUND_LABELS)
    return first[["model_variant", "sim_id", "team", output_col]]


def compute_path_difficulty_summary(path_by_sim: pd.DataFrame) -> pd.DataFrame:
    """Aggregate whole-path difficulty metrics per team."""
    rows: list[dict[str, Any]] = []
    for (variant, team), team_df in path_by_sim.groupby(["model_variant", "team"]):
        qualified = _nonempty(team_df["qualified_as"])
        champions = team_df["champion"].astype(bool)
        final = _nonempty(team_df["final_opponent_strength"].astype("object"))
        semi = team_df["knockout_rounds_played"].ge(4)
        eliminated = ~champions
        rows.append(
            {
                "model_variant": variant,
                "team": team,
                "qualification_rate": qualified.mean(),
                "champion_rate": champions.mean(),
                "final_rate": final.mean(),
                "semi_final_rate": semi.mean(),
                "avg_path_difficulty_all_sims": team_df["path_avg_opponent_strength"].mean(),
                "avg_path_difficulty_when_qualified": team_df.loc[qualified, "path_avg_opponent_strength"].mean(),
                "avg_path_difficulty_when_champion": team_df.loc[champions, "path_avg_opponent_strength"].mean(),
                "avg_path_difficulty_when_eliminated": team_df.loc[eliminated, "path_avg_opponent_strength"].mean(),
                "avg_top_10_opponents_when_champion": team_df.loc[champions, "path_top_10_opponents"].mean(),
                "avoided_top_10_until_final_rate": team_df["avoided_top_10_until_final"].mean(),
                "avoided_top_10_until_semi_rate": team_df["avoided_top_10_until_semi"].mean(),
                "first_top_10_round_mode": _mode_or_none(team_df["first_top_10_round"]),
                "first_top_16_round_mode": _mode_or_none(team_df["first_top_16_round"]),
            }
        )
    return pd.DataFrame(rows)


def _mode_or_none(series: pd.Series) -> Any:
    values = series.dropna()
    if values.empty:
        return None
    return values.mode().iloc[0]


def compute_slot_frequencies(traces: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    """Compute slot frequencies and outcomes for selected teams."""
    selected = traces[traces["team"].isin(teams) & _nonempty(traces["qualified_as"])].copy()
    sim_counts = traces.groupby("model_variant")["sim_id"].nunique().to_dict()
    rows: list[dict[str, Any]] = []
    for (variant, team, slot), group in selected.groupby(["model_variant", "team", "qualified_as"]):
        num_sims = int(sim_counts.get(variant, 0))
        qualified_total = int(selected[selected["model_variant"].eq(variant) & selected["team"].eq(team)].shape[0])
        champion_count = int(group["champion"].astype(bool).sum())
        final_count = int(_nonempty(group["final_opponent"].astype("object")).sum())
        semi_count = int(_nonempty(group["semi_final_opponent"].astype("object")).sum())
        count = int(len(group))
        rows.append(
            {
                "model_variant": variant,
                "team": team,
                "qualified_as": slot,
                "count": count,
                "frequency_over_all_sims": count / num_sims if num_sims else 0.0,
                "frequency_given_qualified": count / qualified_total if qualified_total else 0.0,
                "champion_count_from_slot": champion_count,
                "champion_rate_from_slot": champion_count / count if count else 0.0,
                "final_count_from_slot": final_count,
                "final_rate_from_slot": final_count / count if count else 0.0,
                "semi_final_count_from_slot": semi_count,
                "semi_final_rate_from_slot": semi_count / count if count else 0.0,
            }
        )
    return pd.DataFrame(rows)


def compute_group_finish_outcomes(traces: pd.DataFrame, path_by_sim: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    """Compute outcomes by group finish position."""
    selected = traces[traces["team"].isin(teams)].copy()
    merged = selected.merge(
        path_by_sim[
            ["model_variant", "sim_id", "team", "path_avg_opponent_strength"]
        ],
        on=["model_variant", "sim_id", "team"],
        how="left",
    )
    sim_counts = traces.groupby("model_variant")["sim_id"].nunique().to_dict()
    rows: list[dict[str, Any]] = []
    for (variant, team, position), group in merged.groupby(["model_variant", "team", "group_finish_position"]):
        count = int(len(group))
        qualified = _nonempty(group["qualified_as"])
        champion_count = int(group["champion"].astype(bool).sum())
        final_count = int(_nonempty(group["final_opponent"].astype("object")).sum())
        rows.append(
            {
                "model_variant": variant,
                "team": team,
                "group_finish_position": int(position),
                "count": count,
                "frequency_over_all_sims": count / int(sim_counts.get(variant, 1)),
                "qualified_count": int(qualified.sum()),
                "qualified_rate_from_position": qualified.mean(),
                "champion_count": champion_count,
                "champion_rate_from_position": champion_count / count if count else 0.0,
                "final_count": final_count,
                "final_rate_from_position": final_count / count if count else 0.0,
                "average_path_difficulty_from_position": group["path_avg_opponent_strength"].mean(),
            }
        )
    return pd.DataFrame(rows)


def compute_elite_exposure(traces: pd.DataFrame, strength: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    """Compute elite-opponent exposure by round."""
    opponents = _enrich_opponents(_opponent_rows(traces, teams), strength)
    total_teams = max(len(strength), 1)
    rows: list[dict[str, Any]] = []
    for (variant, team, round_name), group in opponents.groupby(["model_variant", "team", "round"]):
        reached = int(len(group))
        rank = group["opponent_strength_rank"]
        rows.append(
            {
                "model_variant": variant,
                "team": team,
                "round": round_name,
                "reached_round_count": reached,
                "top_5_opponent_count": int(rank.le(5).sum()),
                "top_5_opponent_rate": rank.le(5).mean() if reached else 0.0,
                "top_10_opponent_count": int(rank.le(10).sum()),
                "top_10_opponent_rate": rank.le(10).mean() if reached else 0.0,
                "top_16_opponent_count": int(rank.le(16).sum()),
                "top_16_opponent_rate": rank.le(16).mean() if reached else 0.0,
                "bottom_16_opponent_count": int(rank.gt(max(total_teams - 16, 0)).sum()),
                "bottom_16_opponent_rate": rank.gt(max(total_teams - 16, 0)).mean() if reached else 0.0,
            }
        )
    return pd.DataFrame(rows)


def _wilson_interval(count: int, denominator: int, z: float = 1.96) -> tuple[float, float]:
    if denominator <= 0:
        return 0.0, 0.0
    p = count / denominator
    denom = 1 + z * z / denominator
    center = (p + z * z / (2 * denominator)) / denom
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * denominator)) / denominator) / denom
    return max(0.0, center - margin), min(1.0, center + margin)


def compute_rate_intervals(path_by_sim: pd.DataFrame) -> pd.DataFrame:
    """Compute Wilson 95% confidence intervals for selected path rates."""
    rows: list[dict[str, Any]] = []
    for (variant, team), group in path_by_sim.groupby(["model_variant", "team"]):
        denominators = {
            "champion_rate": len(group),
            "final_rate": len(group),
            "qualification_rate": len(group),
            "top_10_pre_final_exposure_rate": int(_nonempty(group["qualified_as"]).sum()),
        }
        counts = {
            "champion_rate": int(group["champion"].astype(bool).sum()),
            "final_rate": int(group["final_opponent_strength"].notna().sum()),
            "qualification_rate": int(_nonempty(group["qualified_as"]).sum()),
            "top_10_pre_final_exposure_rate": int(group.loc[_nonempty(group["qualified_as"]), "pre_final_top_10_opponents"].gt(0).sum()),
        }
        for metric, denominator in denominators.items():
            count = counts[metric]
            low, high = _wilson_interval(count, denominator)
            rows.append(
                {
                    "model_variant": variant,
                    "team": team,
                    "metric": metric,
                    "count": count,
                    "denominator": denominator,
                    "rate": count / denominator if denominator else 0.0,
                    "ci_lower_95": low,
                    "ci_upper_95": high,
                }
            )
    return pd.DataFrame(rows)


def compute_variant_comparison(
    path_summary: pd.DataFrame,
    opponent_freq: pd.DataFrame,
) -> pd.DataFrame:
    """Compare baseline_v1 and baseline_v2 where both are present."""
    metrics = [
        "champion_rate",
        "final_rate",
        "semi_final_rate",
        "qualification_rate",
        "avg_path_difficulty_when_qualified",
        "avg_path_difficulty_when_champion",
        "avoided_top_10_until_final_rate",
    ]
    rows: list[dict[str, Any]] = []
    for team, team_df in path_summary.groupby("team"):
        for metric in metrics:
            values = team_df.set_index("model_variant")[metric].to_dict()
            v1 = values.get("baseline_v1")
            v2 = values.get("baseline_v2")
            rows.append(_variant_row(team, metric, v1, v2))
    top10 = path_summary.assign(
        top_10_pre_final_exposure_rate=1.0 - path_summary["avoided_top_10_until_final_rate"]
    )
    for team, team_df in top10.groupby("team"):
        values = team_df.set_index("model_variant")["top_10_pre_final_exposure_rate"].to_dict()
        rows.append(_variant_row(team, "top_10_pre_final_exposure_rate", values.get("baseline_v1"), values.get("baseline_v2")))
    for round_name, metric in [("round_of_32", "most_common_r32_opponent"), ("round_of_16", "most_common_r16_opponent")]:
        top = (
            opponent_freq[opponent_freq["round"].eq(round_name)]
            .sort_values(["team", "model_variant", "count"], ascending=[True, True, False])
            .groupby(["team", "model_variant"], as_index=False)
            .head(1)
        )
        for team, team_df in top.groupby("team"):
            values = team_df.set_index("model_variant")["opponent"].to_dict()
            rows.append(_variant_row(team, metric, values.get("baseline_v1"), values.get("baseline_v2")))
    return pd.DataFrame(rows)


def _variant_row(team: str, metric: str, v1: Any, v2: Any) -> dict[str, Any]:
    delta = None
    relative = None
    if isinstance(v1, (int, float)) and isinstance(v2, (int, float)) and pd.notna(v1) and pd.notna(v2):
        delta = float(v2) - float(v1)
        relative = delta / float(v1) if float(v1) != 0 else None
    return {
        "team": team,
        "metric": metric,
        "baseline_v1": v1,
        "baseline_v2": v2,
        "delta_v2_minus_v1": delta,
        "relative_delta_v2_vs_v1": relative,
    }


def overview_from_traces(traces: pd.DataFrame, teams: list[str] | None = None) -> pd.DataFrame:
    """Compute qualification, final, semi-final, and champion rates from traces."""
    selected = traces if teams is None else traces[traces["team"].isin(teams)]
    rows: list[dict[str, Any]] = []
    for (variant, team), group in selected.groupby(["model_variant", "team"]):
        rows.append(
            {
                "model_variant": variant,
                "team": team,
                "num_sims": int(group["sim_id"].nunique()),
                "qualification_rate": _nonempty(group["qualified_as"]).mean(),
                "semi_final_rate": _nonempty(group["semi_final_opponent"].astype("object")).mean(),
                "final_rate": _nonempty(group["final_opponent"].astype("object")).mean(),
                "champion_rate": group["champion"].astype(bool).mean(),
            }
        )
    return pd.DataFrame(rows).sort_values(["model_variant", "champion_rate"], ascending=[True, False])


def build_report(
    *,
    traces: pd.DataFrame,
    opponent_freq: pd.DataFrame,
    strength: pd.DataFrame,
    team_round: pd.DataFrame,
    path_by_sim: pd.DataFrame,
    path_summary: pd.DataFrame,
    slot_freq: pd.DataFrame,
    group_outcomes: pd.DataFrame,
    elite_exposure: pd.DataFrame,
    intervals: pd.DataFrame,
    variant_comparison: pd.DataFrame,
    validation: pd.DataFrame,
    teams: list[str],
    config_path: str,
    traces_path: str,
    strength_source_path: str,
) -> str:
    """Build the human-readable simulated path analysis report."""
    num_sims = infer_num_sims_from_traces(traces)
    variants = sorted(traces["model_variant"].astype(str).unique())
    strength_source = strength["strength_source"].iloc[0] if not strength.empty else "unavailable"
    selected_overview = overview_from_traces(traces, teams)
    top_champions = overview_from_traces(traces).head(15)
    pair_rows = _pair_comparison_rows(path_summary, team_round)
    conclusions = _team_interpretations(path_summary, team_round, slot_freq, strength, teams)
    model_variant_note = (
        "Both baseline_v1 and baseline_v2 are present in traces."
        if {"baseline_v1", "baseline_v2"}.issubset(set(variants))
        else "Only one model variant is present. Generate both with: "
        "`python scripts/diagnose_simulated_paths.py --config configs/final_pipeline_report_rated_fast.yaml --num-sims 2000 --seed 42 --model-variant all`."
    )
    noise_note = _noise_note(intervals, ["Morocco", "Belgium", "Iran", "France"])
    lines = [
        "# Simulated Path Analysis",
        "",
        "## Executive Summary",
        "- This is diagnostics only; no model, bracket, qualification, raw-data, odds, scraping, or weight tuning was performed.",
        f"- The trace sample contains `{num_sims}` simulations per model variant for: {', '.join(variants)}.",
        f"- Team strength uses `{strength_source}` from `{_display_path(strength_source_path)}`.",
        "- High or surprising champion rates are interpreted as mixed effects from modeled team strength, group-slot paths, repeated opponents, elite-team exposure, and simulation noise.",
        noise_note,
        "",
        "## Inputs And Methodology",
        f"- trace file: `{_display_path(traces_path)}`",
        f"- config: `{_display_path(config_path)}`",
        f"- simulations per variant: `{num_sims}`",
        f"- model variants present: {', '.join(variants)}",
        f"- selected teams: {', '.join(teams)}",
        "- difficulty index: opponent strength percentile, so higher means a harder opponent.",
        "- caveat: these summaries explain simulated paths from the current model; they do not prove true team quality.",
        "",
        "## Sanity Checks",
        _markdown_table(validation, ["check", "status", "details"], max_rows=20),
        f"- trace rows: `{len(traces)}`",
        f"- unique sim ids per variant: `{traces.groupby('model_variant')['sim_id'].nunique().to_dict()}`",
        "",
        "## Champion Final Qualification Overview",
        "### Selected Teams",
        _markdown_table(selected_overview, ["model_variant", "team", "qualification_rate", "semi_final_rate", "final_rate", "champion_rate"], max_rows=40),
        "### Top 15 Champion Teams",
        _markdown_table(top_champions, ["model_variant", "team", "qualification_rate", "final_rate", "champion_rate"], max_rows=30),
        "",
        "## Group And Slot Effects",
        "### Group Finish Outcomes",
        _markdown_table(group_outcomes, ["model_variant", "team", "group_finish_position", "count", "qualified_rate_from_position", "champion_rate_from_position", "final_rate_from_position", "average_path_difficulty_from_position"], max_rows=80),
        "### Slot Distribution And Outcomes",
        _markdown_table(slot_freq, ["model_variant", "team", "qualified_as", "frequency_over_all_sims", "frequency_given_qualified", "champion_rate_from_slot", "final_rate_from_slot", "semi_final_rate_from_slot"], max_rows=80),
        "",
        "## Opponent Frequency By Round",
        _markdown_table(opponent_freq.sort_values(["model_variant", "team", "round", "count"], ascending=[True, True, True, False]), ["model_variant", "team", "round", "opponent", "count", "frequency_over_all_sims", "frequency_given_reached_round"], max_rows=160),
        "",
        "## Opponent Strength And Path Difficulty",
        "### Average Opponent Strength By Round",
        _markdown_table(team_round, ["model_variant", "team", "round", "reached_round_rate", "avg_opponent_strength_rank", "difficulty_index_mean", "top_10_opponent_rate", "bottom_16_opponent_rate"], max_rows=120),
        "### Full-Path Difficulty",
        _markdown_table(path_summary, ["model_variant", "team", "avg_path_difficulty_when_qualified", "avg_path_difficulty_when_champion", "avg_top_10_opponents_when_champion", "avoided_top_10_until_final_rate", "first_top_10_round_mode"], max_rows=40),
        "### Notable Pair Comparison",
        _markdown_table(pair_rows, max_rows=50),
        "",
        "## Elite Exposure",
        _markdown_table(elite_exposure, ["model_variant", "team", "round", "reached_round_count", "top_5_opponent_rate", "top_10_opponent_rate", "top_16_opponent_rate", "bottom_16_opponent_rate"], max_rows=120),
        "",
        "## Model Variant Comparison",
        model_variant_note,
        _markdown_table(variant_comparison, ["team", "metric", "baseline_v1", "baseline_v2", "delta_v2_minus_v1", "relative_delta_v2_vs_v1"], max_rows=120),
        "",
        "## Interpretation For Surprising Teams",
        conclusions,
        "",
        "## Rate Intervals",
        _markdown_table(intervals, ["model_variant", "team", "metric", "count", "denominator", "rate", "ci_lower_95", "ci_upper_95"], max_rows=120),
        "",
        "## Recommendations For Next Modeling Step",
        "- Recalibrate team baseline goal rates using out-of-sample validation.",
        "- Compare baseline_v1 and baseline_v2 path-adjusted outcomes before tuning weights.",
        "- Add a path-neutral team strength metric to separate team quality from bracket opportunity.",
        "- Use larger simulation counts for final narrative claims.",
        "- Only then consider model-weight tuning.",
    ]
    return "\n".join(lines).rstrip() + "\n"


def _pair_comparison_rows(path_summary: pd.DataFrame, team_round: pd.DataFrame) -> pd.DataFrame:
    rows = []
    variant = _preferred_variant(path_summary)
    summary = path_summary[path_summary["model_variant"].astype(str).eq(variant)]
    rounds = team_round[team_round["model_variant"].astype(str).eq(variant)]
    for left, right in PAIR_COMPARISONS:
        for team in (left, right):
            row = summary[summary["team"].eq(team)].head(1)
            if row.empty:
                continue
            r32 = _common_round_opponent(rounds, team, "round_of_32")
            r16 = _common_round_opponent(rounds, team, "round_of_16")
            rows.append(
                {
                    "comparison": f"{left} vs {right}",
                    "model_variant": variant,
                    "team": team,
                    "qualification_rate": row["qualification_rate"].iloc[0],
                    "final_rate": row["final_rate"].iloc[0],
                    "champion_rate": row["champion_rate"].iloc[0],
                    "average_path_difficulty": row["avg_path_difficulty_when_qualified"].iloc[0],
                    "top_10_exposure_before_final_rate": 1.0 - row["avoided_top_10_until_final_rate"].iloc[0],
                    "most_common_r32": r32,
                    "most_common_r16": r16,
                }
            )
    return pd.DataFrame(rows)


def _preferred_variant(frame: pd.DataFrame) -> str:
    variants = frame["model_variant"].astype(str).unique().tolist() if "model_variant" in frame.columns else []
    return "baseline_v2" if "baseline_v2" in variants else (variants[0] if variants else "")


def _common_round_opponent(team_round: pd.DataFrame, team: str, round_name: str) -> Any:
    row = team_round[team_round["team"].eq(team) & team_round["round"].eq(round_name)].head(1)
    if row.empty:
        return None
    return row["most_common_opponent"].iloc[0]


def _team_interpretations(
    path_summary: pd.DataFrame,
    team_round: pd.DataFrame,
    slot_freq: pd.DataFrame,
    strength: pd.DataFrame,
    teams: list[str],
) -> str:
    blocks: list[str] = []
    strength_lookup = strength.set_index("team").to_dict(orient="index")
    variant = _preferred_variant(path_summary)
    summary = path_summary[path_summary["model_variant"].astype(str).eq(variant)]
    rounds = team_round[team_round["model_variant"].astype(str).eq(variant)]
    slots_by_variant = slot_freq[slot_freq["model_variant"].astype(str).eq(variant)]
    for team in teams:
        row = summary[summary["team"].eq(team)].head(1)
        if row.empty:
            blocks.append(f"### {team}\n_No trace rows available._")
            continue
        record = row.iloc[0]
        slots = (
            slots_by_variant[slots_by_variant["team"].eq(team)]
            .sort_values("frequency_over_all_sims", ascending=False)
            .head(3)
        )
        slot_text = ", ".join(
            f"{r.qualified_as} ({r.frequency_over_all_sims:.1%})" for r in slots.itertuples(index=False)
        ) or "none"
        opponents = []
        for round_name in ROUNDS:
            r = rounds[rounds["team"].eq(team) & rounds["round"].eq(round_name)].head(1)
            if not r.empty and pd.notna(r["most_common_opponent"].iloc[0]):
                opponents.append(
                    f"{ROUND_LABELS[round_name]}: {r['most_common_opponent'].iloc[0]} "
                    f"(rank avg {r['avg_opponent_strength_rank'].iloc[0]:.1f})"
                )
        strength_rank = strength_lookup.get(team, {}).get("strength_rank")
        difficulty = record["avg_path_difficulty_when_qualified"]
        avoided = record["avoided_top_10_until_final_rate"]
        if pd.notna(strength_rank) and strength_rank <= 10 and pd.notna(difficulty) and difficulty < 0.55:
            driver = "mixed: strong team rating plus manageable path difficulty"
        elif pd.notna(difficulty) and difficulty < 0.50:
            driver = "mostly path-aided in these traces"
        elif pd.notna(strength_rank) and strength_rank <= 10:
            driver = "mostly strength-driven, with path still relevant"
        else:
            driver = "mixed or noisy; use larger traces before treating as stable"
        blocks.append(
            "\n".join(
                [
                    f"### {team}",
                    f"- model variant: {variant}",
                    f"- qualification rate: {record['qualification_rate']:.1%}",
                    f"- champion/final/semi rates: {record['champion_rate']:.1%} / {record['final_rate']:.1%} / {record['semi_final_rate']:.1%}",
                    f"- most common slots: {slot_text}",
                    f"- common opponents: {'; '.join(opponents) if opponents else 'none'}",
                    f"- strength rank: {strength_rank if strength_rank is not None else 'unrated'}",
                    f"- average qualified-path difficulty: {difficulty:.3f}" if pd.notna(difficulty) else "- average qualified-path difficulty: n/a",
                    f"- avoided top-10 until final rate: {avoided:.1%}",
                    f"- interpretation: {driver}.",
                ]
            )
        )
    return "\n\n".join(blocks)


def _noise_note(intervals: pd.DataFrame, teams: list[str]) -> str:
    champion = intervals[intervals["metric"].eq("champion_rate") & intervals["team"].isin(teams)]
    if champion.empty:
        return "- Simulation-noise intervals are unavailable."
    variants = champion["model_variant"].astype(str).unique().tolist()
    selected_variant = "baseline_v2" if "baseline_v2" in variants else variants[0]
    champion = champion[champion["model_variant"].astype(str).eq(selected_variant)]
    rows = champion.set_index("team")
    notes = []
    for left, right in [("Morocco", "Belgium"), ("Iran", "France")]:
        if left in rows.index and right in rows.index:
            l = rows.loc[left]
            r = rows.loc[right]
            overlap = not (l["ci_lower_95"] > r["ci_upper_95"] or r["ci_lower_95"] > l["ci_upper_95"])
            notes.append(f"{left} vs {right}: {'overlapping' if overlap else 'separated'} champion-rate CIs")
    return (
        f"- Simulation-noise check ({selected_variant}): " + "; ".join(notes) + "."
        if notes
        else "- Simulation-noise intervals computed."
    )


def _load_optional_csv(path: str | Path) -> pd.DataFrame | None:
    p = Path(path)
    return pd.read_csv(p) if p.exists() else None


def _ensure_traces(args: argparse.Namespace) -> None:
    if Path(args.traces).exists():
        return
    if not args.generate_if_missing:
        raise FileNotFoundError(f"Trace file does not exist: {args.traces}")
    config = load_yaml_config(args.config)
    fixtures = load_csv_frame(args.fixture_input)
    matches = load_csv_frame(args.matches, parse_dates=["date"])
    traces, _ = diagnose_simulated_paths.run_trace_simulations(
        config=config,
        fixtures=fixtures,
        matches=matches,
        model_variant=args.model_variant,
        n_sims=args.num_sims or 2000,
        random_seed=args.seed,
    )
    teams = _parse_teams(args.teams)
    freq = diagnose_simulated_paths.opponent_frequencies(traces, teams, num_sims=args.num_sims or 2000)
    Path(args.traces).parent.mkdir(parents=True, exist_ok=True)
    Path(args.opponent_frequencies).parent.mkdir(parents=True, exist_ok=True)
    traces.to_csv(args.traces, index=False)
    freq.to_csv(args.opponent_frequencies, index=False)


def _resolve_default_paths(args: argparse.Namespace, config: dict[str, Any]) -> None:
    outputs = dict(config.get("outputs", {}))
    inputs = dict(config.get("inputs", {}))
    data_out = ROOT / str(outputs.get("data_dir", "data/processed"))
    table_out = ROOT / str(outputs.get("reports_tables_dir", "reports/tables"))
    if args.traces is None:
        args.traces = str(data_out / "simulated_path_traces.csv")
    if args.opponent_frequencies is None:
        args.opponent_frequencies = str(data_out / "simulated_path_opponent_frequencies.csv")
    if args.fixture_input is None:
        args.fixture_input = str(ROOT / str(inputs.get("fixture_prediction_input", "data/processed/fixture_prediction_input_rated.csv")))
    if args.team_features is None:
        args.team_features = args.fixture_input
    if args.stage_rates is None:
        args.stage_rates = str(data_out / "final_stage_rates.csv")
    if args.champion_rates is None:
        args.champion_rates = str(data_out / "final_champion_rates.csv")
    if args.report_output is None:
        args.report_output = str(table_out / "simulated_path_analysis.md")
    for attr, filename in {
        "summary_output": "simulated_path_analysis_summary.csv",
        "team_round_output": "simulated_team_round_path_metrics.csv",
        "slot_output": "simulated_slot_frequencies.csv",
        "elite_exposure_output": "simulated_elite_exposure.csv",
        "path_by_sim_output": "simulated_path_difficulty_by_sim.csv",
        "path_summary_output": "simulated_path_difficulty_summary.csv",
        "group_finish_output": "simulated_group_finish_outcomes.csv",
        "intervals_output": "simulated_path_rate_intervals.csv",
        "variant_comparison_output": "simulated_path_variant_comparison.csv",
    }.items():
        if getattr(args, attr) is None:
            setattr(args, attr, str(data_out / filename))


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traces", default=None)
    parser.add_argument(
        "--opponent-frequencies",
        default=None,
    )
    parser.add_argument("--config", default=str(ROOT / "configs" / "final_pipeline_report_rated_fast.yaml"))
    parser.add_argument("--fixture-input", default=None)
    parser.add_argument("--team-features", default=None)
    parser.add_argument("--stage-rates", default=None)
    parser.add_argument("--champion-rates", default=None)
    parser.add_argument("--matches", default=str(ROOT / "data" / "processed" / "match_features_rated.csv"))
    parser.add_argument("--teams", default=SELECTED_TEAMS)
    parser.add_argument("--num-sims", type=int, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--generate-if-missing", action="store_true")
    parser.add_argument("--model-variant", default="baseline_v2")
    parser.add_argument("--report-output", default=None)
    parser.add_argument("--summary-output", default=None)
    parser.add_argument("--team-round-output", default=None)
    parser.add_argument("--slot-output", default=None)
    parser.add_argument("--elite-exposure-output", default=None)
    parser.add_argument("--path-by-sim-output", default=None)
    parser.add_argument("--path-summary-output", default=None)
    parser.add_argument("--group-finish-output", default=None)
    parser.add_argument("--intervals-output", default=None)
    parser.add_argument(
        "--variant-comparison-output",
        default=None,
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Run simulated path trace analysis."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        config = load_yaml_config(args.config)
        _resolve_default_paths(args, config)
        _ensure_traces(args)
        teams = _parse_teams(args.teams)
        traces = pd.read_csv(args.traces)
        if args.model_variant != "all":
            traces = traces[traces["model_variant"].astype(str).eq(args.model_variant)].reset_index(drop=True)
        inferred_sims = infer_num_sims_from_traces(traces)
        num_sims = args.num_sims or inferred_sims
        if Path(args.opponent_frequencies).exists():
            freq = pd.read_csv(args.opponent_frequencies)
            if args.model_variant != "all" and "model_variant" in freq.columns:
                freq = freq[freq["model_variant"].astype(str).eq(args.model_variant)].reset_index(drop=True)
            if validate_frequency_denominators(freq, num_sims=num_sims):
                freq = compute_opponent_frequencies(traces, teams)
        else:
            freq = compute_opponent_frequencies(traces, teams)
        fixture_input = _load_optional_csv(args.fixture_input)
        team_features = _load_optional_csv(args.team_features)
        stage_rates = _load_optional_csv(args.stage_rates)
        champion_rates = _load_optional_csv(args.champion_rates)
        strength = build_team_strength_table(
            fixture_input=fixture_input,
            team_features=team_features,
            stage_rates=stage_rates,
            champion_rates=champion_rates,
        )
        team_round = compute_team_round_path_metrics(traces, strength, teams)
        path_by_sim = compute_path_difficulty_by_sim(traces, strength, teams)
        path_summary = compute_path_difficulty_summary(path_by_sim)
        slot_freq = compute_slot_frequencies(traces, teams)
        group_outcomes = compute_group_finish_outcomes(traces, path_by_sim, teams)
        elite = compute_elite_exposure(traces, strength, teams)
        intervals = compute_rate_intervals(path_by_sim)
        variant_comparison = compute_variant_comparison(path_summary, freq)
        validation = validation_summary(traces, freq, num_sims=num_sims)
        summary = overview_from_traces(traces, teams).merge(
            path_summary,
            on=["model_variant", "team", "qualification_rate", "semi_final_rate", "final_rate", "champion_rate"],
            how="left",
        )

        outputs = {
            args.summary_output: summary,
            args.team_round_output: team_round,
            args.slot_output: slot_freq,
            args.elite_exposure_output: elite,
            args.path_by_sim_output: path_by_sim,
            args.path_summary_output: path_summary,
            args.group_finish_output: group_outcomes,
            args.intervals_output: intervals,
            args.variant_comparison_output: variant_comparison,
        }
        for path, frame in outputs.items():
            out = Path(path)
            out.parent.mkdir(parents=True, exist_ok=True)
            frame.to_csv(out, index=False)
        report = build_report(
            traces=traces,
            opponent_freq=freq[freq["team"].isin(teams)].copy(),
            strength=strength,
            team_round=team_round,
            path_by_sim=path_by_sim,
            path_summary=path_summary,
            slot_freq=slot_freq,
            group_outcomes=group_outcomes,
            elite_exposure=elite,
            intervals=intervals,
            variant_comparison=variant_comparison,
            validation=validation,
            teams=teams,
            config_path=args.config,
            traces_path=args.traces,
            strength_source_path=args.team_features,
        )
        report_path = Path(args.report_output)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report, encoding="utf-8")
        print(_console_safe(report))
        print(f"wrote simulated path analysis report to {report_path.resolve()}")

    run_script("wc26.analyze_simulated_path_traces", _run)


if __name__ == "__main__":
    main()
