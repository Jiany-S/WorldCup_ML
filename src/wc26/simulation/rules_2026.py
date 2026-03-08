"""Rules helpers for the FIFA World Cup 2026 format."""

from __future__ import annotations

from itertools import combinations
from typing import Iterable, Mapping

import pandas as pd

NUM_TEAMS = 48
NUM_GROUPS = 12
TEAMS_PER_GROUP = 4
BEST_THIRD_SLOTS = 8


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


def rank_group_table(table: pd.DataFrame) -> pd.DataFrame:
    """Rank a group table by points, goal difference, goals scored, then team name."""
    ranking_cols = ["points", "goal_difference", "goals_for", "team"]
    ascending = [False, False, False, True]
    return table.sort_values(ranking_cols, ascending=ascending).reset_index(drop=True)


def select_best_third(
    ranked_groups: Mapping[str, pd.DataFrame],
    best_third_slots: int = BEST_THIRD_SLOTS,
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
        return pd.DataFrame(columns=["group", "team", "points", "goal_difference", "goals_for"])

    third_df = pd.DataFrame(third_rows)
    ranked = third_df.sort_values(
        ["points", "goal_difference", "goals_for", "team"], ascending=[False, False, False, True]
    ).reset_index(drop=True)
    return ranked.head(min(best_third_slots, len(ranked)))


def advance_from_groups(
    ranked_groups: Mapping[str, pd.DataFrame],
    best_third_slots: int = BEST_THIRD_SLOTS,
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
    best_third = select_best_third(ranked_groups, best_third_slots=best_third_slots)
    return {"top_two": top_two, "best_third": best_third}


def knockout_bracket_placeholder(advancers: dict[str, pd.DataFrame]) -> dict[str, object]:
    """Placeholder for knockout bracket mapping.

    TODO(Sprint 2):
    - finalize official best-third group-combination mapping into round-of-32 bracket.
    - implement full knockout progression from round of 32 to final.
    """
    return {
        "round_of_32": None,
        "note": "Bracket mapping placeholder; group advancement output is ready for integration.",
        "advancers": advancers,
    }
