# Repo Architecture Cleanup Audit

## Main Pipeline Entrypoints

- `scripts/run_final_pipeline.py`: canonical orchestrator for model comparison, fixture predictions, tournament simulation, report tables, model card, champion decomposition, and suspicion flags.
- `scripts/tune_regularized_poisson.py`: regularized Poisson hyperparameter tuning.
- `scripts/build_pairwise_top_team_matrix.py`: neutral-site pairwise diagnostic matrix for top teams.
- `scripts/audit_regularized_poisson_realism.py`: final-model realism audit after pipeline outputs exist.

## Active Final-Report Path

- Full final model: `python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml`
- Fast smoke/report check: `python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml`
- Selected final variant: `regularized_poisson_v1`
- Final model class: `wc26.models.regularized_poisson.RegularizedPoissonStrengthModel`
- Final training-data layer: `wc26.data.training_universe`

## Active Model Variants

- `regularized_poisson_v1`: default final model.
- `baseline_v1`: simple Poisson comparison baseline.
- `baseline_v2`: feature-aware comparison baseline.

## Experimental or Legacy Model Variants

- `dynamic_v1`: diagnostic/scenario model unless validation wins.
- Bayesian static/dynamic scripts: optional smoke/research workflows requiring extra dependencies.
- Sportmonks/enriched/provider paths: diagnostic experiments unless explicitly selected in config.
- `regularized_worldcup_poisson`: historical replay/research model, not the final 2026 path.

## Scripts Still Needed

- Final: `run_final_pipeline.py`
- Tuning: `tune_regularized_poisson.py`
- Diagnostics: `build_pairwise_top_team_matrix.py`, `audit_regularized_poisson_realism.py`, `diagnose_simulated_paths.py`, `analyze_simulated_path_traces.py`
- Data prep: `ingest_international_results.py`, `build_features.py`, `build_team_elo_ratings.py`, `ingest_team_ratings.py`, `merge_team_ratings.py`, `validate_final_inputs.py`

## Stale, Duplicated, or Diagnostic-Only Scripts

- `audit_model_realism.py` and `audit_regularized_poisson_realism.py` overlap; keep the former as broad legacy diagnostic and the latter as final-model diagnostic.
- `analyze_current_results.py`, `analyze_tournament_path_effects.py`, and `analyze_simulated_path_traces.py` are diagnostic-only.
- Provider scripts under Sportmonks are optional provider diagnostics/builders, not canonical final-path steps.
- Fair-odds and odds-calibration reports are post-prediction display/reporting utilities only; odds data is not allowed as model input.

## Canonical Configs

- `configs/final_pipeline_report_regularized_poisson.yaml`
- `configs/final_pipeline_report_regularized_poisson_fast.yaml`

## Smoke, Diagnostic, or Legacy Configs

- `configs/final_pipeline.yaml` and `configs/final_pipeline_smoke.yaml`: smoke-safe.
- `configs/final_pipeline_report_dynamic_*`: dynamic diagnostic.
- `configs/final_pipeline_report_sportmonks_*`: provider diagnostics.
- `configs/final_pipeline_report_team_strength_*`, `rated`, `event`, `squad_quality`, and ensemble configs: comparison/research paths.

## Canonical Final Outputs

- `data/processed/regularized_poisson/report/final_model_comparison_metrics.csv`
- `data/processed/regularized_poisson/report/final_fixture_predictions.csv`
- `data/processed/regularized_poisson/report/final_stage_rates.csv`
- `data/processed/regularized_poisson/report/final_champion_rates.csv`
- `reports/tables/regularized_poisson/report/final_model_card.md`

## Derived Reports and Diagnostics

- `reports/tables/training_universe_audit.md`
- `reports/tables/training_universe_model_comparison.md`
- `reports/tables/regularized_poisson/realism_audit.md`
- `reports/tables/pairwise_top_team_matrix.md`
- `reports/tables/regularized_poisson/report/suspicion_flags_table.csv`
- `reports/tables/regularized_poisson/report/champion_decomposition_table.csv`

## Cleanup Notes

- Reusable champion decomposition, pairwise strength ranking, model-card rendering, and suspicion-flag helpers now live under `src/wc26/reporting/`.
- Training-universe filtering and weighting lives under `src/wc26/data/training_universe.py`.
- `run_final_pipeline.py` remains the orchestrator, but reusable report/data-quality logic is no longer script-private.
- No circular imports were found in the active final path. The prior confusing dependency was diagnostic scripts importing private helpers from `run_final_pipeline.py`; final realism code now imports pairwise-strength logic from `wc26.reporting.champion_decomposition`.
