from __future__ import annotations

import pandas as pd

from wc26.simulation.rules_2026 import (
    advance_from_groups,
    apply_match_result,
    build_full_knockout_bracket,
    build_round_of_32_bracket,
    empty_group_table,
    rank_group_table,
    select_best_third,
)


def test_group_ranking_helper_orders_by_points_then_goal_diff() -> None:
    table = empty_group_table(["A", "B", "C", "D"])
    results = [
        ("A", "B", 1, 0),
        ("A", "C", 2, 0),
        ("A", "D", 1, 0),
        ("B", "C", 1, 0),
        ("B", "D", 1, 0),
        ("C", "D", 1, 0),
    ]
    for team_a, team_b, goals_a, goals_b in results:
        table = apply_match_result(table, team_a, team_b, goals_a, goals_b)

    ranked = rank_group_table(table)
    assert ranked["team"].tolist() == ["A", "B", "C", "D"]
    assert ranked["points"].tolist() == [9, 6, 3, 0]


def test_best_third_selection_sorts_and_limits() -> None:
    ranked_groups = {
        "A": pd.DataFrame(
            [
                {"team": "A1", "points": 7, "goal_difference": 3, "goals_for": 5},
                {"team": "A2", "points": 5, "goal_difference": 1, "goals_for": 4},
                {"team": "A3", "points": 4, "goal_difference": 0, "goals_for": 3},
                {"team": "A4", "points": 0, "goal_difference": -4, "goals_for": 1},
            ]
        ),
        "B": pd.DataFrame(
            [
                {"team": "B1", "points": 7, "goal_difference": 2, "goals_for": 4},
                {"team": "B2", "points": 5, "goal_difference": 1, "goals_for": 3},
                {"team": "B3", "points": 4, "goal_difference": 1, "goals_for": 4},
                {"team": "B4", "points": 0, "goal_difference": -4, "goals_for": 1},
            ]
        ),
        "C": pd.DataFrame(
            [
                {"team": "C1", "points": 7, "goal_difference": 2, "goals_for": 4},
                {"team": "C2", "points": 4, "goal_difference": 0, "goals_for": 2},
                {"team": "C3", "points": 3, "goal_difference": -1, "goals_for": 2},
                {"team": "C4", "points": 1, "goal_difference": -1, "goals_for": 1},
            ]
        ),
    }

    best_two = select_best_third(ranked_groups, best_third_slots=2)
    assert len(best_two) == 2
    assert best_two.iloc[0]["team"] == "B3"
    assert best_two.iloc[1]["team"] == "A3"


def test_group_ranking_uses_head_to_head_before_overall_goal_difference() -> None:
    table = empty_group_table(["A", "B", "C", "D"])
    results = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"team_a": "A", "team_b": "C", "goals_a": 0, "goals_b": 1},
            {"team_a": "A", "team_b": "D", "goals_a": 2, "goals_b": 0},
            {"team_a": "B", "team_b": "C", "goals_a": 2, "goals_b": 0},
            {"team_a": "B", "team_b": "D", "goals_a": 1, "goals_b": 0},
            {"team_a": "C", "team_b": "D", "goals_a": 3, "goals_b": 0},
        ]
    )

    for row in results.itertuples(index=False):
        table = apply_match_result(table, row.team_a, row.team_b, row.goals_a, row.goals_b)

    ranked = rank_group_table(table, group_results=results)
    assert ranked["team"].tolist()[:3] == ["B", "A", "C"]


def test_advance_from_groups_and_bracket_construction() -> None:
    ranked_groups = {
        label: pd.DataFrame(
            [
                {"team": f"{label}1", "points": 7, "goal_difference": 4, "goals_for": 5},
                {"team": f"{label}2", "points": 5, "goal_difference": 2, "goals_for": 4},
                {
                    "team": f"{label}3",
                    "points": 4 if label in {"A", "C", "E", "F", "H", "I", "J", "L"} else 2,
                    "goal_difference": 1,
                    "goals_for": 3,
                },
                {"team": f"{label}4", "points": 0, "goal_difference": -7, "goals_for": 0},
            ]
        )
        for label in "ABCDEFGHIJKL"
    }

    advancers = advance_from_groups(ranked_groups)
    bracket = build_round_of_32_bracket(advancers)

    assert len(advancers["top_two"]) == 24
    assert len(advancers["best_third"]) == 8
    assert len(bracket) == 16
    assert set(bracket["match_no"]) == set(range(73, 89))
    assert bracket.loc[bracket["match_no"] == 74, "team_a_slot"].iloc[0] == "E1"
    assert bracket.loc[bracket["match_no"] == 73, "team_b_slot"].iloc[0] == "B2"
    assert bracket.loc[bracket["match_no"] == 79, "team_b_slot"].iloc[0] == "H3"
    assert bracket.loc[bracket["match_no"] == 85, "team_b_slot"].iloc[0] == "J3"

    full_bracket = build_full_knockout_bracket(advancers)
    assert len(full_bracket) == 32
    assert full_bracket.loc[full_bracket["match_no"] == 104, "stage"].iloc[0] == "final"
