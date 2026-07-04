from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from scripts.build_2026_squad_quality_features import build_2026_squad_quality_features
from scripts.merge_squad_quality_into_fixture_input import merge_squad_quality_into_fixture_input
from wc26.models.regularized_worldcup_poisson import RegularizedWorldCupPoissonModel


def test_2026_squad_builder_loads_teams_players_and_scores(tmp_path: Path) -> None:
    teams, players, fixtures, tiers = _write_synthetic_inputs(tmp_path)
    output = tmp_path / "features.csv"
    report = tmp_path / "report.md"

    out = build_2026_squad_quality_features(teams, players, fixtures, output, report, club_tiers_path=tiers)

    assert output.exists()
    assert report.exists()
    assert len(out) == 48
    assert out["squad_size"].between(24, 28).all()
    best_value = out.sort_values("squad_value_total", ascending=False).iloc[0]
    worst_value = out.sort_values("squad_value_total").iloc[0]
    assert best_value["squad_quality_score"] > worst_value["squad_quality_score"]


def test_2026_squad_builder_rank_and_elo_direction(tmp_path: Path) -> None:
    teams, players, fixtures, tiers = _write_synthetic_inputs(tmp_path)
    out = build_2026_squad_quality_features(teams, players, fixtures, tmp_path / "features.csv", tmp_path / "report.md", club_tiers_path=tiers)
    top_rank = out.sort_values("fifa_ranking_pre_tournament").iloc[0]
    low_rank = out.sort_values("fifa_ranking_pre_tournament", ascending=False).iloc[0]
    top_elo = out.sort_values("elo_rating", ascending=False).iloc[0]
    low_elo = out.sort_values("elo_rating").iloc[0]

    assert top_rank["fifa_rank_score"] > low_rank["fifa_rank_score"]
    assert top_elo["elo_rating_score"] > low_elo["elo_rating_score"]


def test_fixture_merge_creates_side_and_difference_columns(tmp_path: Path) -> None:
    features = tmp_path / "features.csv"
    fixtures = tmp_path / "fixtures.csv"
    output = tmp_path / "merged.csv"
    pd.DataFrame(
        [
            {"team": "A", "squad_quality_score": 1.0, "squad_value_total": 100, "average_age": 26, "total_caps": 100, "fifa_ranking_pre_tournament": 1, "elo_rating": 1800, "overall_squad_prior_score": 0.8},
            {"team": "B", "squad_quality_score": -1.0, "squad_value_total": 50, "average_age": 29, "total_caps": 40, "fifa_ranking_pre_tournament": 20, "elo_rating": 1600, "overall_squad_prior_score": -0.5},
        ]
    ).to_csv(features, index=False)
    pd.DataFrame([{"fixture_id": "f1", "team_a": "A", "team_b": "B", "stage": "group"}]).to_csv(fixtures, index=False)

    out = merge_squad_quality_into_fixture_input(fixtures, features, output)

    assert output.exists()
    assert out.loc[0, "team_a_squad_quality_score"] == 1.0
    assert out.loc[0, "team_b_squad_quality_score"] == -1.0
    assert out.loc[0, "squad_quality_diff"] == 2.0
    assert out.loc[0, "squad_prior_diff"] == 1.3


def test_regularized_model_missing_squad_features_falls_back_cleanly() -> None:
    matches = pd.DataFrame(
        [
            {"team_a": "A", "team_b": "B", "goals_a": 1, "goals_b": 0},
            {"team_a": "B", "team_b": "C", "goals_a": 1, "goals_b": 1},
            {"team_a": "A", "team_b": "C", "goals_a": 2, "goals_b": 1},
            {"team_a": "C", "team_b": "A", "goals_a": 0, "goals_b": 2},
        ]
        * 3
    )
    model = RegularizedWorldCupPoissonModel(use_squad_quality_features=True).fit(matches)

    lambda_a, lambda_b = model.predict_score_rates("A", "B", neutral_site=True, context={})

    assert lambda_a > 0
    assert lambda_b > 0


def test_2026_squad_builder_rejects_completed_match_files(tmp_path: Path) -> None:
    bad = tmp_path / "matches.csv"
    bad.write_text("x\n1\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Forbidden completed-match"):
        build_2026_squad_quality_features(bad, bad, bad, tmp_path / "out.csv", tmp_path / "report.md")


def _write_synthetic_inputs(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    teams = tmp_path / "teams.csv"
    players = tmp_path / "squads_and_players.csv"
    fixtures = tmp_path / "fixtures.csv"
    tiers = tmp_path / "tiers.yaml"
    team_rows = []
    player_rows = []
    fixture_rows = []
    positions = ["GK", "DEF", "DEF", "MID", "MID", "FWD"]
    for idx in range(1, 49):
        team = f"Team {idx:02d}"
        team_rows.append(
            {
                "team_id": idx,
                "team_name": team,
                "fifa_code": f"T{idx:02d}",
                "group_letter": "A",
                "confederation": "TEST",
                "fifa_ranking_pre_tournament": idx,
                "elo_rating": 1900 - idx,
                "manager_name": f"Manager {idx}",
            }
        )
        if idx < 48:
            fixture_rows.append({"fixture_id": f"f{idx}", "stage": "group", "team_a": team, "team_b": f"Team {idx + 1:02d}"})
        for player_idx in range(26):
            value = idx * 100000 + player_idx * 1000
            player_rows.append(
                {
                    "player_id": idx * 100 + player_idx,
                    "team_id": idx,
                    "player_name": f"P{idx}_{player_idx}",
                    "position": positions[player_idx % len(positions)],
                    "club_team": "Arsenal" if player_idx < 4 else "Unknown FC",
                    "market_value_eur": value,
                    "caps": idx + player_idx,
                    "date_of_birth": f"{1994 + (player_idx % 8)}-01-01",
                    "height_cm": 180 + (player_idx % 10),
                    "goals": player_idx % 5,
                }
            )
    pd.DataFrame(team_rows).to_csv(teams, index=False)
    pd.DataFrame(player_rows).to_csv(players, index=False)
    pd.DataFrame(fixture_rows).to_csv(fixtures, index=False)
    tiers.write_text("top5_league:\n  clubs:\n    - Arsenal\nelite_club:\n  clubs: []\ndomestic_league:\n  clubs: []\nother:\n  clubs: []\n", encoding="utf-8")
    return teams, players, fixtures, tiers
