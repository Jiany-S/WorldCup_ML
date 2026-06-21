from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import build_player_feature_aggregates as aggregate_script
from wc26.features.player_data import build_player_feature_aggregates


def test_player_aggregate_builder_summarizes_team_features() -> None:
    squads = pd.DataFrame(
        [
            {
                "as_of_date": "2026-06-01",
                "team": "United States",
                "player_name": "Real Player A",
                "position": "Forward",
                "club": "Club A",
                "league": "Premier League",
                "source": "test",
                "age": 25,
            },
            {
                "as_of_date": "2026-06-01",
                "team": "United States",
                "player_name": "Real Player B",
                "position": "Midfielder",
                "club": "Club B",
                "league": "MLS",
                "source": "test",
                "age": 27,
            },
        ]
    )
    season_stats = pd.DataFrame(
        [
            {
                "player_name": "Real Player A",
                "season": 2025,
                "club": "Club A",
                "league": "Premier League",
                "competition": "League",
                "minutes": 1000,
                "goals": 8,
                "assists": 4,
                "source": "test",
                "xg": 7.1,
                "np_xg": 6.5,
                "xa": 3.2,
                "ucl_minutes": 300,
                "uel_minutes": 0,
            }
        ]
    )

    out = build_player_feature_aggregates(squads, season_stats, as_of_date="2026-06-01")

    assert len(out) == 1
    assert out.loc[0, "team"] == "United States"
    assert out.loc[0, "squad_size"] == 2
    assert out.loc[0, "total_goals_last_5_seasons"] == 8
    assert out.loc[0, "total_xg_last_5_seasons"] == 7.1
    assert out.loc[0, "missing_player_stats_rate"] == 0.5
    assert out.loc[0, "top5_league_minutes_last_5_seasons"] == 1000
    assert out.loc[0, "avg_player_age"] == 26


def test_player_aggregate_script_missing_inputs_writes_coverage(tmp_path: Path) -> None:
    coverage = tmp_path / "coverage.csv"
    aggregate_script.main(
        [
            "--squads",
            str(tmp_path / "missing_squads.csv"),
            "--season-stats",
            str(tmp_path / "missing_stats.csv"),
            "--coverage-output",
            str(coverage),
        ]
    )

    report = pd.read_csv(coverage)
    assert not report.empty
    assert report["blocking_for_report"].astype(bool).any()
