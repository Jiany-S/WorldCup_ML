from __future__ import annotations

import pandas as pd
import pytest

from wc26.simulation.posterior import (
    ensure_fixture_ids,
    simulate_tournament_from_posterior_draws,
    validate_posterior_score_rate_draws,
)
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures
from wc26.simulation.rules_2026 import NUM_TEAMS, group_labels


def test_posterior_draw_validation_rejects_missing_columns() -> None:
    with pytest.raises(ValueError, match="Missing posterior draw columns"):
        validate_posterior_score_rate_draws(pd.DataFrame([{"fixture_id": "f1", "lambda_a": 1.0}]))


def test_posterior_draw_validation_rejects_empty_tables() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        validate_posterior_score_rate_draws(
            pd.DataFrame(columns=["fixture_id", "draw_id", "lambda_a", "lambda_b"])
        )


def test_posterior_draw_validation_rejects_duplicate_fixture_draw_pairs() -> None:
    draws = pd.DataFrame(
        [
            {"fixture_id": "f1", "draw_id": 0, "lambda_a": 1.2, "lambda_b": 1.0},
            {"fixture_id": "f1", "draw_id": 0, "lambda_a": 1.1, "lambda_b": 1.0},
        ]
    )

    with pytest.raises(ValueError, match="Duplicate posterior draws"):
        validate_posterior_score_rate_draws(draws)


def test_ensure_fixture_ids_generates_stable_ids() -> None:
    fixtures = pd.DataFrame([{"stage": "group", "group": "A", "team_a": "A1", "team_b": "A2"}])

    first = ensure_fixture_ids(fixtures)
    second = ensure_fixture_ids(fixtures)

    assert first.loc[0, "fixture_id"] == second.loc[0, "fixture_id"]


def test_simulate_tournament_from_posterior_draws_with_synthetic_group() -> None:
    fixtures = ensure_fixture_ids(create_round_robin_group_fixtures({"A": ["A1", "A2", "A3", "A4"]}))
    draw_rows = []
    for draw_id in [0, 1]:
        for fixture_id in fixtures["fixture_id"]:
            draw_rows.append({"fixture_id": fixture_id, "draw_id": draw_id, "lambda_a": 1.2, "lambda_b": 1.0})
    draws = pd.DataFrame(draw_rows)

    result = simulate_tournament_from_posterior_draws(fixtures, draws, n_sims=3, rng_seed=5)

    assert "stage_rates" in result
    assert "champion_rates" in result
    assert result["diagnostics"]["full_tournament"] is False
    assert result["posterior_draw_ids_used"] == [0, 1, 0]


def test_simulate_tournament_from_posterior_draws_requires_fixture_coverage() -> None:
    fixtures = ensure_fixture_ids(create_round_robin_group_fixtures({"A": ["A1", "A2", "A3", "A4"]}))
    draws = pd.DataFrame(
        [{"fixture_id": fixtures.loc[0, "fixture_id"], "draw_id": 0, "lambda_a": 1.2, "lambda_b": 1.0}]
    )

    with pytest.raises(ValueError, match="does not cover every fixture_id"):
        simulate_tournament_from_posterior_draws(fixtures, draws, n_sims=1)


def test_posterior_draws_drive_full_tournament_champion_rates() -> None:
    teams = [f"T{i:02d}" for i in range(1, NUM_TEAMS + 1)]
    groups = {label: teams[i * 4 : (i + 1) * 4] for i, label in enumerate(group_labels())}
    fixtures = ensure_fixture_ids(create_round_robin_group_fixtures(groups))
    draw_rows = []
    for fixture_id in fixtures["fixture_id"]:
        draw_rows.append({"fixture_id": fixture_id, "draw_id": 0, "lambda_a": 1.2, "lambda_b": 1.0})
    draws = pd.DataFrame(draw_rows)

    result = simulate_tournament_from_posterior_draws(fixtures, draws, n_sims=2, rng_seed=4)

    assert result["diagnostics"]["full_tournament"] is True
    assert abs(result["champion_rates"]["champion_rate"].sum() - 1.0) < 1e-9
