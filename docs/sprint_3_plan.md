# Sprint 3 Plan

## 1. Sprint 3 Objective

Sprint 3 moves the project from Sprint 2 interfaces to a first working Bayesian prediction MVP. The target is a small static Bayesian Poisson score model that fits historical match data, predicts score rates through the existing model protocol, and emits posterior score-rate draws for Monte Carlo simulation.

## 2. Non-Goals

- No dynamic state-space attack/defense evolution.
- No simulator rewrite.
- No notebook-first implementation.
- No paid APIs, market odds integration, player/squad features, injuries, or production data warehouse.
- No mandatory Bayesian dependency in the default install.

## 3. Static Bayesian Model Design

The Sprint 3 model is `BayesianStaticPoissonModel` in `src/wc26/models/bayesian_static.py`.

Design:

- Poisson goals for ordered teams A and B.
- Log link for expected goals.
- Global intercept.
- Static team attack effects.
- Static team defense effects.
- Team effects are centered for identifiability.
- Optional team-A advantage covariates enter symmetrically: positive edge increases `lambda_a` and decreases `lambda_b`.
- Neutral-site flag is preserved; non-neutral fixtures can receive a home/team-A advantage term.

The model is intentionally simple and testable. It is not the final World Cup model.

## 4. Input Feature Requirements

Required historical fit columns:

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

Missing optional columns should not crash fitting or prediction. Missing teams at prediction time fall back to global posterior rates.

## 5. Posterior Draw Output Contract

Posterior score-rate draws use the Sprint 2 contract:

- `fixture_id`
- `draw_id`
- `lambda_a`
- `lambda_b`

If fixture rows do not provide `fixture_id`, the model should generate stable fallback IDs using team/date/stage context.

## 6. Simulation Integration Plan

Sprint 3 adds a small posterior-draw adapter:

- Validate posterior draw tables.
- Select one posterior draw per simulation run, cycling when there are fewer draws than simulations.
- Feed selected `lambda_a`/`lambda_b` columns into the existing `simulate_tournament`.
- Preserve existing `simulate_tournament` behavior.

Sprint 3 also includes thin scripts for fitting, posterior prediction, chronological backtesting, and posterior-draw simulation. These scripts use `configs/bayesian_static.yaml` defaults and remain optional because they require Bayesian dependencies.

## 7. Testing Strategy

Default tests remain lightweight and must pass without PyMC installed.

Bayesian-specific tests:

- Skip gracefully if PyMC is unavailable.
- Fit on tiny synthetic data.
- Confirm positive lambdas.
- Confirm valid outcome probabilities.
- Confirm posterior draw schema.

Posterior simulation tests:

- Validate good and bad draw tables.
- Exercise the posterior-draw simulation helper with synthetic draws.

## 8. Two-Person Work Split

Person A: Data and feature readiness

- Ensure fixture prediction inputs include stable IDs and optional Bayesian covariates.
- Validate feature leakage assumptions remain intact.
- Maintain data contracts.

Person B: Bayesian model and simulation integration

- Implement `BayesianStaticPoissonModel`.
- Add optional Bayesian dependency path.
- Add posterior-draw simulation helper.
- Add scripts and optional Bayesian tests.

## 9. Definition of Done

- Default install and default test suite remain lightweight.
- Bayesian dependencies are optional.
- Static Bayesian model fits tiny synthetic data.
- Model implements the existing prediction protocol.
- Posterior score-rate draws validate against the existing contract.
- Posterior draws can feed Monte Carlo through a small adapter.
- Bayesian static scripts can fit, predict posterior draws, run chronological backtests, and simulate from posterior draws.
- Notebook remains a thin wrapper.
- Dynamic Bayesian model remains explicitly deferred.

## 10. Sprint 4 Handoff

Sprint 4 should upgrade from static team effects to dynamic team attack/defense states.

Likely Sprint 4 work:

- Time-indexed team state process.
- Posterior-aware recency weighting.
- More explicit tournament priors.
- Better missing-team priors for newly qualified teams.
- Larger posterior draw integration with simulation diagnostics.
- Framework decision hardening after Sprint 3 PyMC smoke results.
