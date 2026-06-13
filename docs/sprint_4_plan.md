# Sprint 4 Plan

## 1. Sprint 4 Objective

Sprint 4 upgrades the optional static Bayesian MVP into a first dynamic Bayesian team-strength model. The target is a smoke-safe model with time-indexed attack and defense states that still conforms to the existing match prediction and posterior draw interfaces.

## 2. Non-Goals

- No player, squad, injury, market odds, paid API, frontend, or dashboard work.
- No rewrite of the simulator or repository architecture.
- No notebook-first implementation.
- No mandatory Bayesian dependency in the default install.
- No production-scale inference settings by default.

## 3. Dynamic Model Design

`DynamicBayesianTeamModel` uses:

- Poisson goals for team A and team B.
- Log-link expected goals.
- Global intercept.
- Time-indexed attack state per team.
- Time-indexed defense state per team.
- Gaussian random-walk evolution over time periods.
- Centered attack/defense effects by period for identifiability.
- Optional home/team-A advantage for non-neutral fixtures.
- Optional covariate edge effects matching the static Bayesian model.

## 4. Time-Indexing Strategy

Sprint 4 starts with monthly periods. Historical matches receive deterministic chronological `time_period` and `time_period_index` columns. Future fixtures use the latest fitted period by default unless `time_period`, `time_period_index`, or `as_of_date` is supplied.

## 5. Input Feature Requirements

Required fit columns:

- `date`
- `team_a`
- `team_b`
- `goals_a`
- `goals_b`

Optional columns:

- `neutral_site`
- `rating_diff`
- `rolling_goals_for_a`
- `rolling_goals_for_b`
- `rolling_goals_against_a`
- `rolling_goals_against_b`
- `opp_adjusted_attack_a`
- `opp_adjusted_attack_b`
- `opp_adjusted_defense_a`
- `opp_adjusted_defense_b`

## 6. Posterior Prediction And Draw Contract

The model must keep protocol-compatible methods:

- `fit()`
- `predict_score_rates()`
- `predict_match_outcome_probs()`
- `sample_score_rates()`

Posterior score-rate draws keep the existing table contract:

- `fixture_id`
- `draw_id`
- `lambda_a`
- `lambda_b`

## 7. Monte Carlo Integration Plan

Dynamic posterior draws should feed the existing `simulate_tournament_from_posterior_draws` adapter. The simulator itself should remain stable.

## 8. Evaluation / Backtesting Plan

Use existing chronological backtesting utilities to compare:

- `BaselinePoissonModel`
- `FeatureAwareBaselineModel`
- `BayesianStaticPoissonModel`
- `DynamicBayesianTeamModel`

Sprint 4 adds dynamic scripts, not a large benchmark suite.

## 9. Testing Strategy

- Default tests must pass without PyMC/ArviZ.
- Optional dynamic Bayesian tests skip when PyMC/ArviZ are unavailable.
- Synthetic dynamic tests should use tiny dated data and tiny draw/tune settings.
- Tests must cover unfitted prediction errors, positive lambdas, valid probabilities, and posterior draw validation.

## 10. Two-Person Work Split

Person A: Time/data readiness

- Maintain time-period indexing and fixture input assumptions.
- Keep data contracts current.
- Validate no future-period leakage.

Person B: Dynamic Bayesian model and scripts

- Implement dynamic model.
- Add optional scripts.
- Add dynamic Bayesian smoke tests.
- Ensure posterior draws feed simulation.

## 11. Definition Of Done

- Default lightweight repo still works.
- Optional Bayesian dependencies remain optional.
- Dynamic model fits tiny dated synthetic data.
- Time-indexed attack and defense states exist.
- Posterior draw table validates.
- Posterior draws can feed Monte Carlo.
- Static Bayesian model remains available.
- Notebooks remain thin wrappers.

## 12. Sprint 5 Handoff

Sprint 5 should focus on final project/report readiness:

- Model comparison tables.
- Better priors and diagnostics.
- More realistic data sources.
- Calibration review.
- Report-ready simulation outputs and assumptions.
