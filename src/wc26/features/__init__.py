"""Feature generation modules."""

from wc26.features.dynamic_fixture_inputs import build_dynamic_fixture_input, hydrate_dynamic_context
from wc26.features.dynamic_team_state import build_dynamic_team_state
from wc26.features.match_features import build_match_features
from wc26.features.rolling_form import add_rolling_goal_form
from wc26.features.team_state import add_team_state_features, latest_team_state
from wc26.features.team_match_long import build_team_match_long
from wc26.features.time_index import add_time_period_index, latest_period_at_or_before, normalize_time_frequency
from wc26.features.weights import add_match_importance_weights, add_recency_weights

__all__ = [
    "add_match_importance_weights",
    "add_recency_weights",
    "add_rolling_goal_form",
    "add_team_state_features",
    "add_time_period_index",
    "build_dynamic_fixture_input",
    "build_dynamic_team_state",
    "build_match_features",
    "build_team_match_long",
    "hydrate_dynamic_context",
    "latest_period_at_or_before",
    "latest_team_state",
    "normalize_time_frequency",
]
