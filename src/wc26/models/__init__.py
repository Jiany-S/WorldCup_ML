"""Model interfaces and baseline implementations."""

from wc26.models.baseline import BaselinePoissonModel
from wc26.models.baseline_v2 import FeatureAwareBaselineModel
from wc26.models.bayesian_dynamic import DynamicBayesianTeamModel
from wc26.models.bayesian_static import BayesianStaticPoissonModel
from wc26.models.calibrated_ensemble import CalibratedEnsembleModel, CalibratedEnsembleV2Model
from wc26.models.dynamic_strength import DynamicStrengthModel
from wc26.models.interface import MatchPredictionModel, ScoreRateSampler
from wc26.models.regularized_poisson import RegularizedPoissonStrengthModel

__all__ = [
    "BaselinePoissonModel",
    "FeatureAwareBaselineModel",
    "BayesianStaticPoissonModel",
    "CalibratedEnsembleModel",
    "CalibratedEnsembleV2Model",
    "DynamicStrengthModel",
    "RegularizedPoissonStrengthModel",
    "DynamicBayesianTeamModel",
    "MatchPredictionModel",
    "ScoreRateSampler",
]
