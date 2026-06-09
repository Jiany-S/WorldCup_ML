from __future__ import annotations

import pandas as pd
import pytest

from wc26.simulation.outputs import simulation_diagnostics, validate_champion_rates, validate_stage_rates


def test_stage_rate_schema_and_diagnostics_pass_for_valid_output() -> None:
    stage_rates = pd.DataFrame(
        [
            {
                "team": "A",
                "qualify_rate": 1.0,
                "reach_round_of_16_rate": 0.8,
                "reach_quarter_final_rate": 0.5,
                "reach_semi_final_rate": 0.3,
                "reach_final_rate": 0.2,
                "champion_rate": 0.1,
            },
            {
                "team": "B",
                "qualify_rate": 1.0,
                "reach_round_of_16_rate": 0.2,
                "reach_quarter_final_rate": 0.1,
                "reach_semi_final_rate": 0.1,
                "reach_final_rate": 0.0,
                "champion_rate": 0.0,
            },
        ]
    )
    champion_rates = pd.DataFrame([{"team": "A", "champion_rate": 1.0}, {"team": "B", "champion_rate": 0.0}])

    validate_stage_rates(stage_rates)
    validate_champion_rates(champion_rates)
    diagnostics = simulation_diagnostics(stage_rates, champion_rates, full_tournament=True)

    assert diagnostics["champion_rate_sum"] == 1.0


def test_stage_rate_validation_rejects_non_monotonic_rates() -> None:
    stage_rates = pd.DataFrame(
        [
            {
                "team": "A",
                "qualify_rate": 0.4,
                "reach_round_of_16_rate": 0.5,
                "reach_quarter_final_rate": 0.0,
                "reach_semi_final_rate": 0.0,
                "reach_final_rate": 0.0,
                "champion_rate": 0.0,
            }
        ]
    )

    with pytest.raises(ValueError, match="monotonic"):
        validate_stage_rates(stage_rates)
