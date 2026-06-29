"""Model interfaces and baseline implementations."""

from wc26.models.baseline import BaselinePoissonModel
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel
from wc26.models.bayesian_static import BayesianStaticPoissonModel
from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.models.interface import MatchPredictionModel, ScoreRateSampler

__all__ = [
    "BaselinePoissonModel",
    "FeatureAwareBaselineModel",
    "BayesianStaticPoissonModel",
    "DynamicStrengthModel",
    "DynamicBayesianTeamModel",
    "MatchPredictionModel",
    "ScoreRateSampler",
]
