"""Rules helpers for the FIFA World Cup 2026 format."""

from __future__ import annotations

import json
from functools import lru_cache
from itertools import combinations
from collections import defaultdict
from pathlib import Path
from typing import Iterable, Mapping

import pandas as pd
import numpy as np

NUM_TEAMS = 48
NUM_GROUPS = 12
TEAMS_PER_GROUP = 4
BEST_THIRD_SLOTS = 8
ROUND_OF_32_FIXED_MATCHES: dict[int, tuple[str, str]] = {
    73: ("A2", "B2"),
    75: ("F1", "C2"),
    76: ("C1", "F2"),
    78: ("E2", "I2"),
    83: ("K2", "L2"),
    84: ("H1", "J2"),
    86: ("J1", "H2"),
    88: ("D2", "G2"),
}
ROUND_OF_32_THIRD_PLACE_HOSTS: dict[int, str] = {
    74: "E1",
    77: "I1",
    79: "A1",
    80: "L1",
    81: "D1",
    82: "G1",
    85: "B1",
    87: "K1",
}
THIRD_PLACE_HOST_SEEDS: tuple[str, ...] = ("A1", "B1", "D1", "E1", "G1", "I1", "K1", "L1")
KNOCKOUT_PROGRESSIONS: dict[int, tuple[str, int, int]] = {
    89: ("round_of_16", 74, 77),
    90: ("round_of_16", 73, 75),
    91: ("round_of_16", 76, 78),
    92: ("round_of_16", 79, 80),
    93: ("round_of_16", 83, 84),
    94: ("round_of_16", 81, 82),
    95: ("round_of_16", 86, 88),
    96: ("round_of_16", 85, 87),
    97: ("quarter_final", 89, 90),
    98: ("quarter_final", 93, 94),
    99: ("quarter_final", 91, 92),
    100: ("quarter_final", 95, 96),
    101: ("semi_final", 97, 98),
    102: ("semi_final", 99, 100),
    103: ("third_place", 101, 102),
    104: ("final", 101, 102),
}
KNOCKOUT_MATCH_INFO: dict[int, dict[str, str]] = {
    73: {"stage": "round_of_32", "date": "2026-06-28", "venue": "Los Angeles Stadium"},
    74: {"stage": "round_of_32", "date": "2026-06-29", "venue": "Boston Stadium"},
    75: {"stage": "round_of_32", "date": "2026-06-29", "venue": "Estadio Monterrey"},
    76: {"stage": "round_of_32", "date": "2026-06-29", "venue": "Houston Stadium"},
    77: {"stage": "round_of_32", "date": "2026-06-30", "venue": "New York New Jersey Stadium"},
    78: {"stage": "round_of_32", "date": "2026-06-30", "venue": "Dallas Stadium"},
    79: {"stage": "round_of_32", "date": "2026-06-30", "venue": "Mexico City Stadium"},
    80: {"stage": "round_of_32", "date": "2026-07-01", "venue": "Atlanta Stadium"},
    81: {"stage": "round_of_32", "date": "2026-07-01", "venue": "San Francisco Bay Area Stadium"},
    82: {"stage": "round_of_32", "date": "2026-07-01", "venue": "Seattle Stadium"},
    83: {"stage": "round_of_32", "date": "2026-07-02", "venue": "Toronto Stadium"},
    84: {"stage": "round_of_32", "date": "2026-07-02", "venue": "Los Angeles Stadium"},
    85: {"stage": "round_of_32", "date": "2026-07-02", "venue": "BC Place Vancouver"},
    86: {"stage": "round_of_32", "date": "2026-07-03", "venue": "Miami Stadium"},
    87: {"stage": "round_of_32", "date": "2026-07-03", "venue": "Kansas City Stadium"},
    88: {"stage": "round_of_32", "date": "2026-07-03", "venue": "Dallas Stadium"},
    89: {"stage": "round_of_16", "date": "2026-07-04", "venue": "Philadelphia Stadium"},
    90: {"stage": "round_of_16", "date": "2026-07-04", "venue": "Houston Stadium"},
    91: {"stage": "round_of_16", "date": "2026-07-05", "venue": "New York New Jersey Stadium"},
    92: {"stage": "round_of_16", "date": "2026-07-05", "venue": "Mexico City Stadium"},
    93: {"stage": "round_of_16", "date": "2026-07-06", "venue": "Dallas Stadium"},
    94: {"stage": "round_of_16", "date": "2026-07-06", "venue": "Seattle Stadium"},
    95: {"stage": "round_of_16", "date": "2026-07-07", "venue": "Atlanta Stadium"},
    96: {"stage": "round_of_16", "date": "2026-07-07", "venue": "BC Place Vancouver"},
    97: {"stage": "quarter_final", "date": "2026-07-09", "venue": "Boston Stadium"},
    98: {"stage": "quarter_final", "date": "2026-07-10", "venue": "Los Angeles Stadium"},
    99: {"stage": "quarter_final", "date": "2026-07-11", "venue": "Miami Stadium"},
    100: {"stage": "quarter_final", "date": "2026-07-11", "venue": "Kansas City Stadium"},
    101: {"stage": "semi_final", "date": "2026-07-14", "venue": "Dallas Stadium"},
    102: {"stage": "semi_final", "date": "2026-07-15", "venue": "Atlanta Stadium"},
    103: {"stage": "third_place", "date": "2026-07-18", "venue": "Miami Stadium"},
    104: {"stage": "final", "date": "2026-07-19", "venue": "New York New Jersey Stadium"},
}


VENUE_COUNTRIES = {
    "Mexico": {"Mexico City Stadium", "Estadio Monterrey", "Estadio Guadalajara"},
    "Canada": {"Toronto Stadium", "BC Place Vancouver"},
    "United States": {city + " Stadium" for city in (
        "Atlanta", "Boston", "Dallas", "Houston", "Kansas City", "Los Angeles", "Miami",
        "New York New Jersey", "Philadelphia", "San Francisco Bay Area", "Seattle",
    )},
}


def venue_country(venue: str) -> str | None:
    """Resolve the 16 host grounds. Unknown grounds have no assumed home side."""
    ground = str(venue).split(",")[0].strip().replace("New York/New Jersey", "New York New Jersey")
    return next((country for country, grounds in VENUE_COUNTRIES.items() if ground in grounds), None)


def venue_context(a: str, b: str, venue: str) -> dict:
    """The country of play determines home advantage, independent of listing order."""
    country = venue_country(venue)
    sign = int(a == country) - int(b == country)
    return dict(host_team_a=sign == 1, host_team_b=sign == -1, neutral_site=sign == 0,
                venue_sign=sign, host_diff=sign)


def group_labels() -> list[str]:
    """Return canonical group labels A-L."""
    return [chr(ord("A") + i) for i in range(NUM_GROUPS)]


def validate_full_group_structure(groups: Mapping[str, list[str]]) -> None:
    """Validate full 2026 group configuration (12 groups of 4, 48 unique teams)."""
    if len(groups) != NUM_GROUPS:
        raise ValueError(f"Expected {NUM_GROUPS} groups, got {len(groups)}")

    all_teams = []
    for label, teams in groups.items():
        if len(teams) != TEAMS_PER_GROUP:
            raise ValueError(f"Group {label} has {len(teams)} teams, expected {TEAMS_PER_GROUP}")
        all_teams.extend(teams)

    if len(set(all_teams)) != NUM_TEAMS:
        raise ValueError("Group definitions must contain 48 unique teams")


def create_round_robin_group_fixtures(groups: Mapping[str, list[str]]) -> pd.DataFrame:
    """Create group-stage round-robin fixtures from group definitions."""
    rows: list[dict[str, str]] = []
    for group, teams in groups.items():
        for team_a, team_b in combinations(teams, 2):
            rows.append({"group": group, "team_a": team_a, "team_b": team_b})
    return pd.DataFrame(rows)


@lru_cache(maxsize=1)
def _load_third_place_combination_map() -> dict[str, dict[str, str]]:
    data_path = Path(__file__).resolve().with_name("third_place_combinations.json")
    with data_path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    return {str(key): {str(seed): str(value) for seed, value in value_map.items()} for key, value_map in raw.items()}


def empty_group_table(teams: Iterable[str]) -> pd.DataFrame:
    """Create an empty standings table for a group."""
    return pd.DataFrame(
        {
            "team": list(teams),
            "played": 0,
            "won": 0,
            "drawn": 0,
            "lost": 0,
            "goals_for": 0,
            "goals_against": 0,
            "goal_difference": 0,
            "points": 0,
        }
    )


def apply_match_result(
    table: pd.DataFrame,
    team_a: str,
    team_b: str,
    goals_a: int,
    goals_b: int,
) -> pd.DataFrame:
    """Apply one match result to a group table and return updated table."""
    out = table.copy()
    for team, goals_for, goals_against in ((team_a, goals_a, goals_b), (team_b, goals_b, goals_a)):
        idx = out.index[out["team"] == team]
        if len(idx) != 1:
            raise ValueError(f"Team '{team}' not found exactly once in standings table")
        row_idx = idx[0]
        out.at[row_idx, "played"] += 1
        out.at[row_idx, "goals_for"] += goals_for
        out.at[row_idx, "goals_against"] += goals_against

    if goals_a > goals_b:
        out.loc[out["team"] == team_a, ["won", "points"]] += [1, 3]
        out.loc[out["team"] == team_b, "lost"] += 1
    elif goals_b > goals_a:
        out.loc[out["team"] == team_b, ["won", "points"]] += [1, 3]
        out.loc[out["team"] == team_a, "lost"] += 1
    else:
        out.loc[out["team"].isin([team_a, team_b]), "drawn"] += 1
        out.loc[out["team"].isin([team_a, team_b]), "points"] += 1

    out["goal_difference"] = out["goals_for"] - out["goals_against"]
    return out


def _empty_tiebreak_metrics(teams: Iterable[str]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "team": list(teams),
            "head_to_head_points": 0,
            "head_to_head_goal_difference": 0,
            "head_to_head_goals_for": 0,
        }
    )


def _head_to_head_metrics(group_results: pd.DataFrame, teams: list[str]) -> pd.DataFrame:
    if group_results.empty or len(teams) <= 1:
        return _empty_tiebreak_metrics(teams)

    subset = group_results[
        group_results["team_a"].isin(teams) & group_results["team_b"].isin(teams)
    ]
    if subset.empty:
        return _empty_tiebreak_metrics(teams)

    stats = {
        team: {
            "points": 0,
            "goal_difference": 0,
            "goals_for": 0,
            "goals_against": 0,
        }
        for team in teams
    }
    for row in subset.itertuples(index=False):
        team_a = str(row.team_a)
        team_b = str(row.team_b)
        goals_a = int(row.goals_a)
        goals_b = int(row.goals_b)
        stats[team_a]["goals_for"] += goals_a
        stats[team_a]["goals_against"] += goals_b
        stats[team_b]["goals_for"] += goals_b
        stats[team_b]["goals_against"] += goals_a
        if goals_a > goals_b:
            stats[team_a]["points"] += 3
        elif goals_b > goals_a:
            stats[team_b]["points"] += 3
        else:
            stats[team_a]["points"] += 1
            stats[team_b]["points"] += 1

    rows = []
    for team, values in stats.items():
        rows.append(
            {
                "team": team,
                "points": values["points"],
                "goal_difference": values["goals_for"] - values["goals_against"],
                "goals_for": values["goals_for"],
            }
        )
    table = pd.DataFrame(rows)
    return table[["team", "points", "goal_difference", "goals_for"]].rename(
        columns={
            "points": "head_to_head_points",
            "goal_difference": "head_to_head_goal_difference",
            "goals_for": "head_to_head_goals_for",
        }
    )


def reapply_head_to_head(rows: list[dict], games: list[dict]) -> list[dict]:
    """Reorder a still-tied subset before considering overall goal difference."""
    if not games:
        return rows
    points = defaultdict(list)
    tied = defaultdict(list)
    for i, row in enumerate(rows):
        points[row["points"]].append(i)
        tied[(row["points"], row["head_to_head_points"], row["head_to_head_goal_difference"],
              row["head_to_head_goals_for"])].append(i)

    def resolve(indices):
        stats = {rows[i]["team"]: [0, 0, 0] for i in indices}
        for game in games:
            a, b = game["team_a"], game["team_b"]
            if a not in stats or b not in stats:
                continue
            ga, gb = int(game["goals_a"]), int(game["goals_b"])
            for team, x, y in ((a, ga, gb), (b, gb, ga)):
                stats[team][0] += 3 if x > y else int(x == y)
                stats[team][1] += x - y
                stats[team][2] += x
        ordered = sorted((rows[i] for i in indices), key=lambda r: stats[r["team"]], reverse=True)
        remaining = defaultdict(list)
        for i, row in zip(indices, ordered):
            rows[i] = row
            remaining[tuple(stats[row["team"]])].append(i)
        for subset in remaining.values():
            if 1 < len(subset) < len(indices):
                resolve(subset)

    for key, indices in tied.items():
        if 1 < len(indices) < len(points[key[0]]):
            resolve(indices)
    return rows


def rank_group_table(
    table: pd.DataFrame,
    group_results: pd.DataFrame | None = None,
    conduct_scores: Mapping[str, float] | None = None,
    fifa_rankings: Mapping[str, float] | None = None,
    rng: np.random.Generator | None = None,
) -> pd.DataFrame:
    """Rank a group table using FIFA 2026 tie-break ordering."""
    ranked = table.copy()
    ranked["conduct_score"] = ranked["team"].map(dict(conduct_scores or {})).fillna(0.0)
    ranked["fifa_ranking_score"] = ranked["team"].map(dict(fifa_rankings or {})).fillna(0.0)
    ranked["random_lot"] = rng.random(len(ranked)) if rng is not None else 0.0
    ranked["head_to_head_points"] = 0
    ranked["head_to_head_goal_difference"] = 0
    ranked["head_to_head_goals_for"] = 0

    if group_results is not None and not group_results.empty:
        results = group_results.copy()
        for _, tied_group in ranked.groupby("points"):
            teams = tied_group["team"].tolist()
            if len(teams) <= 1:
                continue
            metrics = _head_to_head_metrics(results, teams)
            for metric_row in metrics.itertuples(index=False):
                mask = ranked["team"] == metric_row.team
                ranked.loc[mask, "head_to_head_points"] = int(metric_row.head_to_head_points)
                ranked.loc[mask, "head_to_head_goal_difference"] = int(metric_row.head_to_head_goal_difference)
                ranked.loc[mask, "head_to_head_goals_for"] = int(metric_row.head_to_head_goals_for)

    ranking_cols = [
        "points",
        "head_to_head_points",
        "head_to_head_goal_difference",
        "head_to_head_goals_for",
        "goal_difference",
        "goals_for",
        "conduct_score",
        "fifa_ranking_score",
        "random_lot",
        "team",
    ]
    ascending = [False, False, False, False, False, False, False, False, True, True]
    ranked = ranked.sort_values(ranking_cols, ascending=ascending).reset_index(drop=True)
    if group_results is None or group_results.empty:
        return ranked
    return pd.DataFrame(reapply_head_to_head(ranked.to_dict("records"), group_results.to_dict("records")))


def select_best_third(
    ranked_groups: Mapping[str, pd.DataFrame],
    best_third_slots: int = BEST_THIRD_SLOTS,
    rng: np.random.Generator | None = None,
) -> pd.DataFrame:
    """Select best third-placed teams across groups."""
    third_rows = []
    for group, ranking in ranked_groups.items():
        if len(ranking) < 3:
            continue
        row = ranking.iloc[2].to_dict()
        row["group"] = group
        third_rows.append(row)

    if not third_rows:
        return pd.DataFrame(
            columns=[
                "group",
                "team",
                "points",
                "goal_difference",
                "goals_for",
                "conduct_score",
                "fifa_ranking_score",
            ]
        )

    third_df = pd.DataFrame(third_rows)
    if "conduct_score" not in third_df.columns:
        third_df["conduct_score"] = 0.0
    if "fifa_ranking_score" not in third_df.columns:
        third_df["fifa_ranking_score"] = 0.0
    if "random_lot" not in third_df.columns:
        third_df["random_lot"] = rng.random(len(third_df)) if rng is not None else 0.0
    ranked = third_df.sort_values(
        ["points", "goal_difference", "goals_for", "conduct_score", "fifa_ranking_score", "random_lot", "team"],
        ascending=[False, False, False, False, False, True, True],
    ).reset_index(drop=True)
    return ranked.head(min(best_third_slots, len(ranked)))


def advance_from_groups(
    ranked_groups: Mapping[str, pd.DataFrame],
    best_third_slots: int = BEST_THIRD_SLOTS,
    rng: np.random.Generator | None = None,
) -> dict[str, pd.DataFrame]:
    """Return top-two qualifiers and best-third qualifiers."""
    top_two_rows = []
    for group, ranking in ranked_groups.items():
        for place in range(min(2, len(ranking))):
            row = ranking.iloc[place].to_dict()
            row["group"] = group
            row["group_place"] = place + 1
            top_two_rows.append(row)

    top_two = pd.DataFrame(top_two_rows)
    best_third = select_best_third(ranked_groups, best_third_slots=best_third_slots, rng=rng)
    return {"top_two": top_two, "best_third": best_third}


def _seed_lookup(advancers: dict[str, pd.DataFrame]) -> dict[str, dict[str, object]]:
    lookup: dict[str, dict[str, object]] = {}
    for row in advancers["top_two"].itertuples(index=False):
        lookup[f"{row.group}{int(row.group_place)}"] = row._asdict()
    return lookup


def _assign_third_place_match_groups(best_third: pd.DataFrame) -> dict[str, str]:
    combination_key = "".join(sorted(best_third["group"].astype(str).tolist()))
    combination_map = _load_third_place_combination_map()
    if combination_key not in combination_map:
        raise ValueError(f"Unsupported third-place combination for bracket mapping: {combination_key}")
    return combination_map[combination_key]


def build_round_of_32_bracket(advancers: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build the round-of-32 bracket from group advancers."""
    seeds = _seed_lookup(advancers)
    best_third = advancers["best_third"].copy().reset_index(drop=True)
    if len(best_third) != BEST_THIRD_SLOTS:
        raise ValueError(f"Expected {BEST_THIRD_SLOTS} best third-placed teams, got {len(best_third)}")

    third_assignment = _assign_third_place_match_groups(best_third)
    third_lookup = {
        str(row.group): {
            "slot": f"{row.group}3",
            "team": row.team,
            "group": row.group,
            "group_place": 3,
            "third_place_rank": idx + 1,
        }
        for idx, row in enumerate(best_third.itertuples(index=False))
    }

    rows: list[dict[str, object]] = []
    for match_no, (home_seed, away_seed) in ROUND_OF_32_FIXED_MATCHES.items():
        rows.append(
            {
                "match_no": match_no,
                "stage": KNOCKOUT_MATCH_INFO[match_no]["stage"],
                "date": KNOCKOUT_MATCH_INFO[match_no]["date"],
                "venue": KNOCKOUT_MATCH_INFO[match_no]["venue"],
                "team_a_slot": home_seed,
                "team_a": seeds[home_seed]["team"],
                "team_b_slot": away_seed,
                "team_b": seeds[away_seed]["team"],
            }
        )

    for match_no, host_seed in ROUND_OF_32_THIRD_PLACE_HOSTS.items():
        group = third_assignment[host_seed]
        host_seed = ROUND_OF_32_THIRD_PLACE_HOSTS[match_no]
        rows.append(
            {
                "match_no": match_no,
                "stage": KNOCKOUT_MATCH_INFO[match_no]["stage"],
                "date": KNOCKOUT_MATCH_INFO[match_no]["date"],
                "venue": KNOCKOUT_MATCH_INFO[match_no]["venue"],
                "team_a_slot": host_seed,
                "team_a": seeds[host_seed]["team"],
                "team_b_slot": third_lookup[group]["slot"],
                "team_b": third_lookup[group]["team"],
                "third_place_combination": "".join(sorted(best_third["group"].astype(str).tolist())),
            }
        )

    return pd.DataFrame(rows).sort_values("match_no").reset_index(drop=True)


def build_full_knockout_bracket(advancers: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build a full knockout bracket template from the round of 32 to the final."""
    round_of_32 = build_round_of_32_bracket(advancers)
    rows = round_of_32.to_dict(orient="records")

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

    return pd.DataFrame(rows).sort_values("match_no").reset_index(drop=True)


def knockout_bracket_placeholder(advancers: dict[str, pd.DataFrame]) -> dict[str, object]:
    """Return round-of-32 bracket data for Sprint 1."""
    round_of_32 = None
    full_bracket = None
    note = "The official 2026 knockout path is available for full-tournament simulations."
    if len(advancers["top_two"]) >= 24 and len(advancers["best_third"]) == BEST_THIRD_SLOTS:
        round_of_32 = build_round_of_32_bracket(advancers)
        full_bracket = build_full_knockout_bracket(advancers)
    else:
        note = "Knockout-bracket construction requires a full 12-group tournament; smaller simulations return advancement only."
    return {
        "round_of_32": round_of_32,
        "full_bracket": full_bracket,
        "note": note,
        "advancers": advancers,
    }
