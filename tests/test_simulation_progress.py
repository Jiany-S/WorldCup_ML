from __future__ import annotations

import sys

import pandas as pd

from wc26.simulation.monte_carlo import simulate_tournament
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures, group_labels
from wc26.utils.script_runner import load_yaml_config


class ConstantModel:
    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        neutral_site: bool = False,
        context: pd.Series | None = None,
    ) -> tuple[float, float]:
        return (1.4, 1.1) if team_a < team_b else (1.1, 1.4)


def _full_fixtures() -> pd.DataFrame:
    groups = {label: [f"{label}{idx}" for idx in range(1, 5)] for label in group_labels()}
    fixtures = create_round_robin_group_fixtures(groups)
    fixtures["lambda_a"] = 1.2
    fixtures["lambda_b"] = 0.9
    return fixtures


def test_progress_disabled_preserves_simulation_results() -> None:
    fixtures = _full_fixtures()
    base = simulate_tournament(fixtures, n_sims=4, rng_seed=99, model=ConstantModel(), show_progress=False)
    explicit_disabled = simulate_tournament(fixtures, n_sims=4, rng_seed=99, model=ConstantModel(), show_progress=False)

    pd.testing.assert_frame_equal(base["stage_rates"], explicit_disabled["stage_rates"])
    pd.testing.assert_frame_equal(base["champion_rates"], explicit_disabled["champion_rates"])


def test_progress_enabled_keeps_result_shape_and_respects_n_sims() -> None:
    fixtures = _full_fixtures()
    result = simulate_tournament(
        fixtures,
        n_sims=3,
        rng_seed=12,
        model=ConstantModel(),
        show_progress=True,
        progress_label="test-progress",
        progress_update_every=1,
    )

    assert len(result["stage_rates"]) == 48
    assert len(result["champion_rates"]) == 48
    assert abs(result["champion_rates"]["champion_rate"].sum() - 1.0) < 1e-9
    assert (result["stage_rates"]["champion_rate"] * 3).round(8).mod(1).eq(0).all()


def test_tqdm_missing_progress_fallback_does_not_crash(monkeypatch, capsys) -> None:
    monkeypatch.setitem(sys.modules, "tqdm", None)
    fixtures = create_round_robin_group_fixtures({"A": ["A1", "A2", "A3", "A4"]})
    fixtures["lambda_a"] = 1.0
    fixtures["lambda_b"] = 1.0

    result = simulate_tournament(
        fixtures,
        n_sims=2,
        rng_seed=7,
        show_progress=True,
        progress_label="fallback-progress",
        progress_update_every=1,
    )

    captured = capsys.readouterr()
    assert "fallback-progress: 2/2 simulations (100.0%)" in captured.out
    assert len(result["qualification_rates"]) == 4


def test_full_team_strength_config_accepts_progress_fields() -> None:
    config = load_yaml_config("configs/final_pipeline_report_team_strength_full.yaml")
    simulation = config["simulation"]

    assert simulation["n_sims"] == 100000
    assert simulation["show_progress"] is True
    assert simulation["progress_update_every"] == 1000
    assert simulation["model_variant"] == "team_strength_v1"

