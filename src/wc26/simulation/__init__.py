"""Tournament rules and simulation utilities."""

from wc26.simulation.monte_carlo import simulate_group_stage, simulate_tournament
from wc26.simulation.outputs import simulation_diagnostics, validate_champion_rates, validate_stage_rates
from wc26.simulation.posterior import (
    PosteriorMeanRateModel,
    ensure_fixture_ids,
    simulate_tournament_from_posterior_draws,
    validate_posterior_score_rate_draws,
)
from wc26.simulation.rules_2026 import (
    BEST_THIRD_SLOTS,
    NUM_GROUPS,
    NUM_TEAMS,
    TEAMS_PER_GROUP,
    advance_from_groups,
    rank_group_table,
    select_best_third,
)

__all__ = [
    "NUM_TEAMS",
    "NUM_GROUPS",
    "TEAMS_PER_GROUP",
    "BEST_THIRD_SLOTS",
    "rank_group_table",
    "select_best_third",
    "advance_from_groups",
    "simulate_group_stage",
    "simulate_tournament",
    "simulation_diagnostics",
    "validate_champion_rates",
    "validate_stage_rates",
    "validate_posterior_score_rate_draws",
    "PosteriorMeanRateModel",
    "ensure_fixture_ids",
    "simulate_tournament_from_posterior_draws",
]
