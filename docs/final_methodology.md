# Final Methodology

## Overview

The project predicts FIFA World Cup 2026 outcomes through a package-first workflow:

1. Normalize historical match data into canonical match rows.
2. Build leakage-safe match features.
3. Fit comparable match-outcome models.
4. Evaluate models on chronological backtests.
5. Produce fixture-level score-rate predictions.
6. Run Monte Carlo tournament simulation.
7. Export report-ready tables and figures.

Core implementation lives in `src/wc26/`. Notebooks call scripts or load saved outputs only.

## Data

The final pipeline expects:

- `data/processed/match_features.csv`
- `data/processed/fixture_prediction_input.csv`

If fixture inputs are missing and `allow_placeholder_fixtures: true`, the final pipeline uses deterministic placeholder group fixtures for smoke testing. Real final results should use a proper 2026 fixture table with teams or seed slots, groups, fixture IDs, and neutral-site context.

## Feature Pipeline

Historical match features include:

- canonical team names
- scored outcomes
- neutral-site context
- rolling goals for/against
- optional xG columns
- optional rating/ranking and opponent-adjusted features when available

The model layer treats missing advanced features as optional. This keeps the final workflow runnable on the current sample data while preserving interfaces for richer data.

## Models

The final comparison supports:

- `BaselinePoissonModel`: team attack/defense rate baseline.
- `FeatureAwareBaselineModel`: baseline plus available feature adjustments.
- `BayesianStaticPoissonModel`: optional static Bayesian attack/defense model.
- `DynamicBayesianTeamModel`: optional monthly time-indexed attack/defense random-walk model.

Bayesian dependencies remain optional and are installed with `requirements-bayes.txt`.

## Evaluation

Model quality is compared with chronological backtests using:

- multiclass log loss
- multiclass Brier score
- prediction counts
- cutoff/split labels

The default Sprint 5 config uses smoke-safe cutoffs and runtime settings. Final report runs should use a larger historical dataset and more deliberate cutoff dates.

## Simulation

Tournament simulation uses score-rate predictions and the 2026 tournament rules implemented under `src/wc26/simulation/`.

Posterior-draw simulations use this contract:

- `fixture_id`
- `draw_id`
- `lambda_a`
- `lambda_b`

For generated knockout matchups, posterior simulations use pair-specific posterior means when available and team/global posterior-mean fallbacks otherwise. This is a pragmatic Sprint 5 integration choice, not a full posterior path model.
