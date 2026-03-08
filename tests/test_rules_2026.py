from __future__ import annotations

import pandas as pd

from wc26.simulation.rules_2026 import apply_match_result, empty_group_table, rank_group_table, select_best_third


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
