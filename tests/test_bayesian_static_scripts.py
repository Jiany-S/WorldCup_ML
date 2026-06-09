from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts import simulate_bayesian_static
from wc26.simulation.posterior import ensure_fixture_ids
from wc26.simulation.rules_2026 import NUM_TEAMS, create_round_robin_group_fixtures, group_labels


def test_simulate_bayesian_static_script_writes_outputs(tmp_path: Path) -> None:
    teams = [f"T{i:02d}" for i in range(1, NUM_TEAMS + 1)]
    groups = {label: teams[i * 4 : (i + 1) * 4] for i, label in enumerate(group_labels())}
    fixtures = ensure_fixture_ids(create_round_robin_group_fixtures(groups))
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

    simulate_bayesian_static.main(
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
    assert (tmp_path / "stage.csv.metadata.json").exists()
    champion_rates = pd.read_csv(champion_path)
    diagnostics = pd.read_csv(diagnostics_path)
    assert abs(champion_rates["champion_rate"].sum() - 1.0) < 1e-9
    assert bool(diagnostics.loc[0, "full_tournament"]) is True
