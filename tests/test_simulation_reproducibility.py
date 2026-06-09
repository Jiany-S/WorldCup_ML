from __future__ import annotations

import pandas as pd

from wc26.simulation.monte_carlo import simulate_tournament
from wc26.simulation.rules_2026 import create_round_robin_group_fixtures


def test_simulation_is_reproducible_for_same_seed() -> None:
    fixtures = create_round_robin_group_fixtures({"A": ["A1", "A2", "A3", "A4"]})
    fixtures[["lambda_a", "lambda_b"]] = pd.DataFrame([[1.2, 1.1]] * len(fixtures), index=fixtures.index)

    first = simulate_tournament(fixtures, n_sims=5, rng_seed=123)
    second = simulate_tournament(fixtures, n_sims=5, rng_seed=123)

    pd.testing.assert_frame_equal(first["stage_rates"], second["stage_rates"])
    pd.testing.assert_frame_equal(first["champion_rates"], second["champion_rates"])
