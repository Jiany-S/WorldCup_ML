from __future__ import annotations

from argparse import Namespace
from pathlib import Path

import pandas as pd

from scripts.build_pairwise_top_team_matrix import build_pairwise_matrix
from scripts.tune_regularized_poisson import tune
from wc26.evaluation.backtesting import leave_one_tournament_out_backtest, run_rolling_origin_backtest
from wc26.models.regularized_poisson import RegularizedPoissonStrengthModel


def _matches() -> pd.DataFrame:
    rows = []
    for idx in range(12):
        year = 2021 + idx // 3
        rows.extend(
            [
                {
                    "date": f"{year}-01-01",
                    "competition": "World Cup" if idx % 4 == 0 else "Friendly",
                    "team_a": "A",
                    "team_b": "B",
                    "goals_a": 2,
                    "goals_b": 0,
                    "neutral_site": True,
                    "team_a_rating": 1800,
                    "team_b_rating": 1700,
                    "rating_diff": 100,
                },
                {
                    "date": f"{year}-02-01",
                    "competition": "World Cup" if idx % 4 == 1 else "Qualifier",
                    "team_a": "C",
                    "team_b": "D",
                    "goals_a": 1,
                    "goals_b": 1,
                    "neutral_site": True,
                    "team_a_rating": 1600,
                    "team_b_rating": 1500,
                    "rating_diff": 100,
                },
            ]
        )
    return pd.DataFrame(rows)


def test_rolling_origin_backtest_outputs_per_cutoff_and_combined_metrics() -> None:
    result = run_rolling_origin_backtest(
        _matches(),
        lambda: RegularizedPoissonStrengthModel(max_iter=40),
        ["2023-01-01", "2024-01-01"],
    )

    assert {"2023-01-01", "2024-01-01", "combined"} <= set(result["metrics"]["split"])
    assert "rps" in result["metrics"].columns
    assert not result["predictions"].empty


def test_leave_one_tournament_holdout_scores_selected_tournament() -> None:
    result = leave_one_tournament_out_backtest(
        _matches(),
        lambda: RegularizedPoissonStrengthModel(max_iter=40),
        "World Cup",
        tournament_col="competition",
    )

    assert result["metrics"].loc[0, "split"] == "World Cup"
    assert result["metrics"].loc[0, "test_rows"] > 0
    assert set(result["predictions"]["competition"]) == {"World Cup"}


def test_tuning_script_runs_on_available_match_features(tmp_path: Path) -> None:
    matches = tmp_path / "matches.csv"
    _matches().to_csv(matches, index=False)
    args = Namespace(
        matches=str(matches),
        cutoffs="2023-01-01,2024-01-01",
        team_regularization="4",
        covariate_regularization="6",
        covariate_sets="ratings",
        max_iter=40,
        tournament_column="competition",
        holdout_tournaments="World Cup",
        output=str(tmp_path / "summary.csv"),
        report_output=str(tmp_path / "report.md"),
    )

    summary, details = tune(args)

    assert len(summary) == 1
    assert {"log_loss", "brier_score", "rps"} <= set(summary.columns)
    assert "tournament_holdout" in set(details.get("validation_type", pd.Series(dtype=str)).dropna())


def test_pairwise_top_team_matrix_writes_model_probabilities(tmp_path: Path) -> None:
    matches = tmp_path / "matches.csv"
    fixtures = tmp_path / "fixtures.csv"
    _matches().to_csv(matches, index=False)
    pd.DataFrame(
        [
            {"fixture_id": "f1", "stage": "group", "group": "A", "team_a": "A", "team_b": "B", "neutral_site": True, "team_a_rating": 1800, "team_b_rating": 1700},
            {"fixture_id": "f2", "stage": "group", "group": "A", "team_a": "C", "team_b": "D", "neutral_site": True, "team_a_rating": 1600, "team_b_rating": 1500},
        ]
    ).to_csv(fixtures, index=False)
    args = Namespace(
        config=str(tmp_path / "missing.yaml"),
        match_features=str(matches),
        fixture_input=str(fixtures),
        model_variant="regularized_poisson_v1",
        top_n=3,
        watched_teams="",
        output=str(tmp_path / "pairwise.csv"),
        report_output=str(tmp_path / "pairwise.md"),
    )

    out = build_pairwise_matrix(args)

    assert {"team_a", "team_b", "lambda_a", "lambda_b", "p_team_a_win", "p_draw", "p_team_b_win"} <= set(out.columns)
    assert len(out) == 6


def test_pairwise_matrix_uses_clean_symmetric_team_context(tmp_path: Path) -> None:
    matches = tmp_path / "matches.csv"
    fixtures = tmp_path / "fixtures.csv"
    _matches().to_csv(matches, index=False)
    pd.DataFrame(
        [
            {
                "fixture_id": "stale",
                "stage": "group",
                "group": "A",
                "team_a": "A",
                "team_b": "B",
                "neutral_site": True,
                "team_a_rating": 2000,
                "team_b_rating": 1000,
                "rolling_goals_for_a": 9,
                "rolling_goals_for_b": 1,
            },
            {
                "fixture_id": "other",
                "stage": "group",
                "group": "A",
                "team_a": "C",
                "team_b": "D",
                "neutral_site": True,
                "team_a_rating": 1800,
                "team_b_rating": 1700,
                "rolling_goals_for_a": 2,
                "rolling_goals_for_b": 2,
            },
        ]
    ).to_csv(fixtures, index=False)
    args = Namespace(
        config=str(tmp_path / "missing.yaml"),
        match_features=str(matches),
        fixture_input=str(fixtures),
        model_variant="regularized_poisson_v1",
        top_n=4,
        watched_teams="",
        output=str(tmp_path / "pairwise.csv"),
        report_output=str(tmp_path / "pairwise.md"),
    )

    out = build_pairwise_matrix(args)
    ab = out[(out["team_a"] == "A") & (out["team_b"] == "B")].iloc[0]
    ba = out[(out["team_a"] == "B") & (out["team_b"] == "A")].iloc[0]

    assert abs(ab["lambda_a"] - ba["lambda_b"]) < 1e-9
    assert abs(ab["lambda_b"] - ba["lambda_a"]) < 1e-9
    assert abs(ab["p_team_a_win"] - ba["p_team_b_win"]) < 1e-9
