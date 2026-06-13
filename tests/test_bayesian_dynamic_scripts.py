from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import (
    evaluate_bayesian_dynamic,
    fit_bayesian_dynamic,
    predict_bayesian_dynamic,
    simulate_bayesian_dynamic,
)
from wc26.simulation.posterior import ensure_fixture_ids
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures


def test_dynamic_script_parsers_accept_smoke_overrides() -> None:
    fit_args = fit_bayesian_dynamic.build_parser().parse_args(["--draws", "4", "--tune", "3"])
    predict_args = predict_bayesian_dynamic.build_parser().parse_args(["--posterior-draws", "5"])
    eval_args = evaluate_bayesian_dynamic.build_parser().parse_args(["--cutoff-date", "2025-06-01"])
    sim_args = simulate_bayesian_dynamic.build_parser().parse_args(["--n-sims", "2", "--seed", "9"])

    assert fit_args.draws == 4
    assert predict_args.posterior_draws == 5
    assert eval_args.cutoff_date == ["2025-06-01"]
    assert sim_args.n_sims == 2
    assert sim_args.seed == 9


def test_simulate_bayesian_dynamic_script_writes_outputs(tmp_path: Path) -> None:
    fixtures = ensure_fixture_ids(create_round_robin_group_fixtures({"A": ["A1", "A2", "A3", "A4"]}))
    fixtures_path = tmp_path / "fixtures.csv"
    draws_path = tmp_path / "draws.csv"
    stage_path = tmp_path / "stage.csv"
    champion_path = tmp_path / "champion.csv"
    diagnostics_path = tmp_path / "diagnostics.csv"
    fixtures.to_csv(fixtures_path, index=False)
    draw_rows = []
    for draw_id in [0, 1]:
        for fixture_id in fixtures["fixture_id"]:
            draw_rows.append({"fixture_id": fixture_id, "draw_id": draw_id, "lambda_a": 1.1, "lambda_b": 1.0})
    pd.DataFrame(draw_rows).to_csv(draws_path, index=False)

    simulate_bayesian_dynamic.main(
        [
            "--fixtures",
            str(fixtures_path),
            "--posterior-draws",
            str(draws_path),
            "--stage-output",
            str(stage_path),
            "--champion-output",
            str(champion_path),
            "--diagnostics-output",
            str(diagnostics_path),
            "--n-sims",
            "2",
            "--seed",
            "8",
        ]
    )

    assert stage_path.exists()
    assert champion_path.exists()
    assert diagnostics_path.exists()
