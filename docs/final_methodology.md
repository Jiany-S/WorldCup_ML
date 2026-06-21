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

If fixture inputs are missing and `allow_placeholder_fixtures: true`, the final pipeline uses deterministic placeholder group fixtures for smoke testing. Credible final predictions require a real `data/processed/fixture_prediction_input.csv` with teams or seed slots, groups, fixture IDs or enough fields to generate them, and neutral-site context. `configs/final_pipeline_report.yaml` disables placeholder fixtures and fails clearly when fixture inputs are missing.

The real-data match workflow is:

```bash
python scripts/ingest_international_results.py --input data/raw/international_results.csv --output data/interim/matches_canonical.csv
python scripts/build_features.py --input data/interim/matches_canonical.csv --output data/processed/match_features.csv
python scripts/summarize_match_features.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
```

The raw historical CSV should contain free international results columns such as `date`, `home_team`, `away_team`, `home_score`, `away_score`, `tournament`, `city`, `country`, and `neutral`. The fixture CSV is curated static project data. Real prediction quality depends on whether every 2026 fixture team has enough historical coverage; missing teams reported by the summary script should be reviewed before final runs.

Input templates live under `data/templates/`:

- `fixture_prediction_input_template.csv`
- `match_features_minimum_template.csv`

These templates are examples only. Do not use template/example fixture rows for report predictions.

## Feature Pipeline

Historical match features include:

- canonical team names
- scored outcomes
- neutral-site context
- rolling goals for/against
- optional xG columns
- optional rating/ranking and opponent-adjusted features when available

The model layer treats missing advanced features as optional. This keeps smoke workflows runnable on the current sample data while preserving interfaces for richer data. Final/report claims should use real historical match features, not the six-row sample artifact.

## Models

The final comparison supports:

- `BaselinePoissonModel`: team attack/defense rate baseline.
- `FeatureAwareBaselineModel`: baseline plus available feature adjustments.
- `BayesianStaticPoissonModel`: optional static Bayesian attack/defense model.
- `DynamicBayesianTeamModel`: optional monthly time-indexed attack/defense random-walk model.

Bayesian dependencies remain optional for smoke mode and are installed with `requirements-bayes.txt`. Report mode enables the dynamic Bayesian model with `require_bayesian: true`, so missing PyMC/ArviZ is a hard error.

## Evaluation

Model quality is compared with chronological backtests using:

- multiclass log loss
- multiclass Brier score
- prediction counts
- cutoff/split labels

`configs/final_pipeline_smoke.yaml` uses smoke-safe cutoffs and runtime settings. `configs/final_pipeline_report.yaml` uses report-oriented settings and should be paired with a larger historical dataset and more deliberate cutoff dates.

## Simulation

Tournament simulation uses score-rate predictions and the 2026 tournament rules implemented under `src/wc26/simulation/`.

Posterior-draw simulations use this contract:

- `fixture_id`
- `draw_id`
- `lambda_a`
- `lambda_b`

For generated knockout matchups, posterior simulations use pair-specific posterior means when available and team/global posterior-mean fallbacks otherwise. This is a pragmatic Sprint 5 integration choice, not a full posterior path model.

## Reporting Dependencies

Smoke configs set `reporting.generate_plots: false`, so smoke runs require only the default dependencies. Report tables require only the default dependencies. Report figures require `matplotlib` from `requirements-report.txt`. Set `reporting.generate_plots: false` to skip figure generation while still writing tables.

Before report runs, validate inputs:

```bash
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
```
