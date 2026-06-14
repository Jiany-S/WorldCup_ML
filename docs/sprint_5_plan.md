# Sprint 5 Plan

## 1. Sprint 5 Objective

Sprint 5 turns the Sprint 1-4 package into a reproducible final workflow for FIFA World Cup 2026 prediction. The focus is report-readiness: model comparison artifacts, final simulation outputs, diagnostics, figures, methodology documentation, and a thin notebook wrapper.

## 2. Non-Goals

- No repository architecture rewrite.
- No notebook-first implementation.
- No paid APIs, odds scraping, player injury modeling, frontend, or dashboard.
- No mandatory PyMC/ArviZ dependency in the default install.
- No removal or breaking changes for baseline, static Bayesian, or dynamic Bayesian models.
- No claim that the Sprint 4 dynamic model is fully calibrated or production-grade.

## 3. Final Workflow Design

The final workflow is script-driven and package-first:

1. Load processed historical match features.
2. Load fixture prediction inputs.
3. Fit enabled model variants.
4. Run chronological evaluation for comparable historical metrics.
5. Predict fixture-level outcome probabilities and score rates where available.
6. Run tournament Monte Carlo simulation.
7. Write final comparison, simulation, diagnostic, table, and figure artifacts.
8. Use notebooks only to display saved outputs.

The default final pipeline remains smoke-safe and lightweight. Bayesian variants are enabled only through config and skipped gracefully when optional dependencies are missing, unless `require_bayesian: true` is set.

## 4. Final Data / Input Assumptions

Required processed inputs:

- `data/processed/match_features.csv`
- `data/processed/fixture_prediction_input.csv`

Required match columns:

- `date`
- `team_a`
- `team_b`
- `goals_a`
- `goals_b`

Required fixture columns:

- `team_a`
- `team_b`
- `group` for group-stage tournament simulation

Recommended fixture columns:

- `fixture_id`
- `date`
- `stage`
- `group`
- `neutral_site`
- `venue`

## 5. Model Comparison Plan

Compare enabled models on chronological backtests using:

- log loss
- multiclass Brier score
- number of predictions
- split/cutoff date

Final comparison tables should include:

- `model_name`
- `model_variant`
- `split`
- `n_predictions`
- `log_loss`
- `brier_score`

The report should discuss baseline v1, feature-aware baseline v2, optional static Bayesian, and optional dynamic Bayesian results only when artifacts are available.

## 6. Dynamic Bayesian Final-Run Guidance

Use `configs/bayesian_dynamic.yaml` for smoke checks and `configs/bayesian_dynamic_report.yaml` for local/report runs. Report settings are still modest by default so they do not accidentally create very long runs. Users may increase draws, tune, chains, and posterior draw counts for final experiments.

## 7. Monte Carlo Final-Output Plan

Final simulation outputs are:

- `data/processed/final_stage_rates.csv`
- `data/processed/final_champion_rates.csv`
- `data/processed/final_simulation_diagnostics.csv`

Posterior-draw simulations use the existing `fixture_id`, `draw_id`, `lambda_a`, `lambda_b` contract. Knockout matchups that are not present in the fixture posterior draw table use a posterior-mean/team fallback adapter and should be disclosed in diagnostics/docs.

## 8. Reporting / Figure Plan

Report tables:

- top champion probabilities
- top stage probabilities
- model comparison metrics
- simulation diagnostics

Report figures:

- champion probability bar plot
- calibration plot
- stage probability bar plot

Saved outputs live under:

- `reports/tables/`
- `reports/figures/`

## 9. Testing Strategy

- Keep default pytest lightweight.
- Bayesian-specific tests skip when PyMC/ArviZ are unavailable.
- Reporting tests use synthetic DataFrames.
- Plotting tests skip if matplotlib is unavailable.
- Final pipeline tests cover parser/config behavior without expensive inference.
- A smoke final-pipeline run should work with baseline variants only.

## 10. Two-Person Work Split

Person A: Reporting and documentation

- Final methodology docs.
- Final results guide.
- Model assumptions doc.
- Reproducibility checklist.
- Notebook wrapper.
- Reporting tables/plots tests.

Person B: Integration and diagnostics

- Final pipeline config/script.
- Model comparison helpers.
- Diagnostics helpers.
- Posterior simulation consistency notes.
- Final pipeline tests and smoke verification.

## 11. Definition Of Done

- Default lightweight workflow still passes tests.
- Optional Bayesian workflow remains available and optional.
- Final pipeline runs in smoke mode.
- Final comparison metrics and predictions are written.
- Final stage/champion probabilities are written.
- Report-ready tables and figures are written when inputs exist.
- Methodology, assumptions, results guide, and reproducibility docs exist.
- Notebooks remain thin wrappers.

## 12. Remaining Post-Sprint-5 Optional Extensions

- Better external historical data coverage.
- More carefully calibrated dynamic priors.
- Posterior predictive checks.
- xG/event-derived model variants.
- Player/squad/injury features.
- Odds benchmark model.
- Frontend/report dashboard.
