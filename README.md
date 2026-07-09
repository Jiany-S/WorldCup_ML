# FIFA World Cup 2026 Prediction

This repository provides a package-first foundation for a production-minded 2026 FIFA World Cup prediction project.

For the current local data/artifact state, including large files that are intentionally not committed, see `docs/current_data_state.md`.

Long-term direction:
- dynamic Bayesian match model
- Monte Carlo tournament simulation
- modern football feature set (xG, form, context, squad strength)

Sprint 5 adds final integration and report-readiness on top of Sprint 4's optional dynamic Bayesian team-strength MVP, Sprint 3's static Bayesian Poisson scoring model, Sprint 2's modeling-ready data contracts, feature-ready fixture inputs, evaluation/backtesting helpers, and simulation diagnostics.

## Current Includes
- Package-first repo layout under `src/wc26/`
- Canonical schemas and config files
- Ingestion stubs plus one working CSV-based ingestion path
- Team-match long, team-state, rating/ranking, fixture-input, optional xG, context, and validation contracts
- Replaceable baseline match model plus a feature-aware Sprint 2 baseline v2
- Fitted `RegularizedPoissonStrengthModel` for opponent-adjusted attack/defense and learned covariate effects without odds data
- Optional static Bayesian Poisson model for Sprint 3 smoke workflows
- Optional dynamic Bayesian team-strength model for Sprint 4 smoke workflows
- Final Sprint 5 pipeline for model comparison, simulation outputs, diagnostics, report tables, and figures
- Common match model protocol for baseline, Bayesian, evaluation, and simulation integrations
- Chronological and leave-one-tournament-out backtesting helpers
- Reusable log loss, Brier score, and calibration-bin helpers
- 2026 tournament rules helpers, tie-break logic, official third-place bracket allocation, knockout simulation, and simulation diagnostics
- Lightweight tests for core logic and smoke pipeline
- Thin notebooks that call Python modules (no core business logic in notebooks)

## Current Excludes
- Fully calibrated production-grade dynamic Bayesian model; current dynamic model remains an MVP
- Rich data orchestration and production pipelines
- Rich UI/frontend work beyond the simple Streamlit scenario app
- Heavy probabilistic dependencies

## Repo Layout
```text
configs/
data/{raw,interim,processed}/
notebooks/
scripts/
src/wc26/
tests/
```

## Quickstart
1. Create and activate a Python 3.11 environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```
3. Run the minimal pipeline:
   ```bash
   python scripts/ingest_sample.py
   python scripts/build_features.py
   python scripts/run_simulation.py
   python scripts/evaluate_baseline.py
   python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
   ```
4. Run tests:
   ```bash
   pytest -q
   ```

## Sprint 2 Modeling Flow
The package-first Sprint 2 flow is:

1. Ingest canonical historical matches and optional ratings/fixtures.
2. Build `team_match_long` and `team_state_features`.
3. Build `fixture_prediction_input` for future fixtures with an explicit `as_of_date`.
4. Fit either `BaselinePoissonModel` or `FeatureAwareBaselineModel`.
5. Produce `model_predictions` with `lambda_a`, `lambda_b`, and outcome probabilities.
6. Feed predictions or a protocol-compatible model into Monte Carlo simulation.
7. Evaluate historical predictions with chronological or tournament holdout backtests.

Core implementation remains in `src/wc26/`. Notebooks should import package modules or call scripts only.

## Sprint 3 Optional Bayesian Flow
The default install stays lightweight. To run the optional static Bayesian MVP:

```bash
pip install -r requirements-bayes.txt
python scripts/fit_bayesian_static.py --draws 20 --tune 20 --chains 1
python scripts/predict_bayesian_static.py --fixtures data/processed/fixture_prediction_input.csv --posterior-draws 20
python scripts/simulate_bayesian_static.py --n-sims 100
```

Bayesian tests skip automatically when PyMC/ArviZ are not installed. When optional dependencies are installed, run:

```bash
pytest -q tests/test_bayesian_static_optional.py tests/test_posterior_simulation.py
```

The static Bayesian model emits posterior score-rate draws with `fixture_id`, `draw_id`, `lambda_a`, and `lambda_b`. Full dynamic Bayesian team-strength evolution remains Sprint 4 scope.

## Sprint 4 Optional Dynamic Bayesian Flow
Dynamic Bayesian workflows also require optional Bayesian dependencies:

```bash
pip install -r requirements-bayes.txt
python scripts/fit_bayesian_dynamic.py --draws 20 --tune 20 --chains 1
python scripts/predict_bayesian_dynamic.py --fixtures data/processed/fixture_prediction_input.csv --posterior-draws 20
python scripts/evaluate_bayesian_dynamic.py --cutoff-date 2025-06-01 --draws 20 --tune 20 --chains 1
python scripts/simulate_bayesian_dynamic.py --n-sims 100
```

The dynamic model uses monthly time-indexed attack/defense random walks. Defaults in `configs/bayesian_dynamic.yaml` are smoke-safe; final/report runs need larger inference settings.

## Sprint 5 Final Workflow
The final smoke-safe workflow keeps the default install lightweight:

```bash
pip install -r requirements.txt
pip install -e .
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
```

`configs/final_pipeline.yaml` is an alias/copy of the smoke-safe config. Smoke mode runs lightweight baseline variants, writes final comparison/simulation artifacts, and may use deterministic placeholder fixtures if `data/processed/fixture_prediction_input.csv` is missing.

Report mode requires real fixture inputs, report plotting dependencies, and Bayesian dependencies:

```bash
pip install -r requirements.txt
pip install -r requirements-report.txt
pip install -r requirements-bayes.txt
pip install -e .
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report.yaml
```

Credible final predictions require `data/processed/fixture_prediction_input.csv` and a real historical `data/processed/match_features.csv`. Placeholder fixtures and the tiny sample match data are only for smoke testing and are disabled or inappropriate for final claims.

The preferred lightweight non-Bayesian report model is `regularized_poisson_v1`, implemented by `RegularizedPoissonStrengthModel`. It fits a Poisson goal-scoring likelihood with shrunk team attack/defense effects and learned leakage-safe covariate effects instead of relying on hand-tuned feature weights. It explicitly excludes bookmaker odds, betting odds, market odds, implied odds, and odds-derived fields from prediction, training, calibration, and simulation.

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
```

Canonical final commands:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
python scripts/tune_regularized_poisson.py --matches data/processed/match_features_rated.csv --cutoffs 2023-06-01,2024-06-01,2025-06-01 --team-regularization 4,8,12 --covariate-regularization 6,12,24 --covariate-sets ratings,ratings_form,all_safe
python scripts/build_pairwise_top_team_matrix.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --top-n 16
python scripts/audit_regularized_poisson_realism.py --config configs/final_pipeline_report_regularized_poisson.yaml
```

The first command is the canonical full final model. The second is fast smoke mode with the same final model path and fewer simulations. Tuning, pairwise diagnostics, and realism audit are diagnostic commands; they should not be confused with final artifact generation.

Final outputs:

- `data/processed/regularized_poisson/report/final_model_comparison_metrics.csv`
- `data/processed/regularized_poisson/report/final_fixture_predictions.csv`
- `data/processed/regularized_poisson/report/final_stage_rates.csv`
- `data/processed/regularized_poisson/report/final_champion_rates.csv`
- `reports/tables/regularized_poisson/report/final_model_card.md`

Diagnostics:

- `reports/tables/repo_architecture_cleanup_audit.md`
- `reports/tables/training_universe_audit.md`
- `reports/tables/training_universe_model_comparison.md`
- `reports/tables/regularized_poisson/realism_audit.md`
- `reports/tables/pairwise_top_team_matrix.md`
- `reports/tables/regularized_poisson/report/suspicion_flags_table.csv`
- `reports/tables/regularized_poisson/report/champion_decomposition_table.csv`

The final model uses a filtered and weighted FIFA-relevant senior men's training universe. The old broad historical universe can still be run for comparison by setting `training_universe.enabled: false`, but that is not the default final path.

Use the modes separately:

- Smoke mode checks interfaces quickly with small simulations.
- Tuning mode runs rolling-origin validation and selects parameters by out-of-sample log loss, Brier score, and RPS.
- Report mode uses multiple cutoff dates, larger simulations, and real fixture inputs.
- Diagnostic mode writes calibration bins, per-model simulation disagreement, and pairwise elite-team probability matrices.

```bash
python scripts/tune_regularized_poisson.py --matches data/processed/match_features_rated.csv --cutoffs 2023-06-01,2024-06-01,2025-06-01 --team-regularization 4,8,12 --covariate-regularization 6,12,24 --covariate-sets ratings,ratings_form,all_safe
python scripts/build_pairwise_top_team_matrix.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --top-n 16
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml
python scripts/audit_regularized_poisson_realism.py --config configs/final_pipeline_report_regularized_poisson.yaml
```

Final claims should be made only after out-of-sample validation and diagnostic review. Odds and odds-derived signals are intentionally excluded.

## Scenario Prediction Mode
The reusable product layer lives under `src/wc26/app/`. `PredictionService` loads the canonical `regularized_poisson_v1` final model config, fits once through the training-universe wrapper, and exposes fixture prediction plus full or known-results tournament simulation without importing `scripts/run_final_pipeline.py`.

```python
from wc26.app import PredictionService, TournamentScenario

service = PredictionService.load_from_config("configs/final_pipeline_report_regularized_poisson_fast.yaml")
fixture = service.predict_fixture("Brazil", "Germany")
result = service.simulate_tournament(TournamentScenario(n_sims=1000, score_rate_temperature=1.25))
```

Scenario YAML/JSON files can point to the model config, simulation controls, optional known-results file, and output directories. Examples are in `configs/scenarios/`.

```bash
python scripts/run_scenario_prediction.py --scenario configs/scenarios/quarterfinals_live.yaml
```

Known-results CSV/JSON files support these columns:

- `fixture_id` or `match_no`
- `stage`
- `team_a`, `team_b`
- `goals_a`, `goals_b`
- optional `winner`, `loser`, `decided_by`

Use `winner` for tied knockout matches decided by penalties. Known results are validated for duplicate matches, negative goals, fixture-team mismatches, invalid winners, and inconsistent future-round teams. Locked matches are not resimulated; remaining group or knockout matches are sampled from the current model with the configured score-rate temperature and penalty settings.

Scenario runs write champion rates, stage rates, fixture predictions, locked results, remaining fixtures, diagnostics, and a compact JSON artifact. The simple UI uses the same service layer:

```bash
pip install streamlit
streamlit run app.py
```

The UI lets you load the final/fast config, upload a known-results CSV, change simulation count, score-rate temperature, penalty settings, and seed, then export CSV/JSON outputs. It is intentionally lightweight; the canonical report pipeline remains the source for full research/report artifacts.

Temperature calibration is diagnostic/reporting for score-rate simulation unless `calibration.apply_to_simulation_outcomes` is explicitly enabled. By default the tournament simulation uses model score rates, while calibrated 1X2 probabilities are written for review.

Simulation hardening/report commands:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml
python scripts/diagnose_simulated_paths.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --num-sims 200 --seed 42 --model-variant regularized_poisson_v1
python scripts/analyze_simulated_path_traces.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --model-variant regularized_poisson_v1 --generate-if-missing --num-sims 200 --seed 42
```

Report runs write `final_model_card.md`, champion decomposition, suspicion flags, per-model champion comparison, calibration bins, and optional path-trace opponent frequencies. The pairwise matrix is rebuilt from latest team-level features for clean neutral-site contexts rather than stale fixture rows. Temperature calibration can add calibrated fixture probability columns, but score-rate Monte Carlo simulation remains lambda-based unless explicitly documented otherwise. Penalty shootouts use a mild configurable strength edge clipped by default to 40%-60%. Pre-tournament mode does not update fitted team state unless dynamic tournament updates are explicitly enabled and labeled. Live/in-tournament mode should use a separate input file and cutoff.

To build report-mode match features from the free `martj42/international_results` CSV, place `results.csv` at `data/raw/international_results/results.csv` with columns such as `date`, `home_team`, `away_team`, `home_score`, `away_score`, `tournament`, `city`, `country`, and `neutral`, then run:

```bash
python scripts/ingest_international_results.py --input data/raw/international_results/results.csv --output data/interim/matches_canonical.csv --start-date 2016-01-01 --end-date 2026-06-10
python scripts/ingest_openfootball_worldcups.py --raw-dir data/raw/openfootball_worldcup --output data/interim/world_cup_matches.csv --allow-missing
python scripts/build_features.py --input data/interim/matches_canonical.csv --output data/processed/match_features.csv
python scripts/summarize_data_coverage.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv --pre-tournament-cutoff 2026-06-10
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
```

The fixture CSV is already curated static data. Prediction quality depends on historical match coverage; review any fixture teams reported as missing before running final report mode.

Optional team ratings can be generated locally from the same free `international_results` CSV or supplied as local `elo`, `fifa`, or `manual` snapshots. The internal Elo builder is an approximation for team-strength covariates; it is not a replica of any external Elo provider.

```bash
python scripts/build_team_elo_ratings.py --matches data/raw/international_results/results.csv --output data/raw/team_ratings.csv --end-date 2026-06-10 --output-start-date 2016-01-01
python scripts/ingest_team_ratings.py --input data/raw/team_ratings.csv --output data/interim/team_ratings_canonical.csv
python scripts/merge_team_ratings.py --matches data/processed/match_features.csv --ratings data/interim/team_ratings_canonical.csv --output data/processed/match_features_rated.csv --fixture-output data/processed/fixture_prediction_input_rated.csv --fixture-as-of-date 2026-06-10
python scripts/summarize_data_coverage.py --matches data/processed/match_features_rated.csv --fixtures data/processed/fixture_prediction_input_rated.csv --ratings data/interim/team_ratings_canonical.csv --pre-tournament-cutoff 2026-06-10
```

Optional event/xG features are local-file only and coverage-gated. Provide provider-neutral `data/interim/events_canonical.csv`, then build transparent shot xG and rolling team-event covariates:

```bash
python scripts/ingest_statsbomb_open_data.py --input data/raw/statsbomb_open/events --output data/interim/events_canonical.csv --match-metadata data/raw/statsbomb_matches.csv
python scripts/validate_event_data.py --events data/interim/events_canonical.csv --coverage-output data/processed/event_coverage_report.csv
python scripts/build_xg_features.py --events data/interim/events_canonical.csv --shots-output data/interim/shots_with_xg.csv --team-output data/processed/team_event_features.csv --window-matches 5 --end-date 2026-06-10
python scripts/merge_event_features.py --matches data/processed/match_features_rated.csv --team-event-features data/processed/team_event_features.csv --output data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_rated.csv --fixture-output data/processed/fixture_prediction_input_event_enriched.csv --fixture-as-of-date 2026-06-10
python scripts/summarize_data_coverage.py --matches data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_event_enriched.csv --ratings data/interim/team_ratings_canonical.csv --pre-tournament-cutoff 2026-06-10
python scripts/validate_final_inputs.py --config configs/final_pipeline_report_event.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_event.yaml
```

`DynamicBayesianTeamModel` can use event covariates such as `xg_diff_a_minus_b`, `shot_volume_diff_a_minus_b`, `tempo_diff_a_minus_b`, and `event_coverage_diff_a_minus_b` when those columns exist. Missing event columns preserve the match-only/Elo-rated behavior.
Review `data/processed/event_coverage_report.csv` before making event-enriched claims. StatsBomb Open Data is useful for tests and examples but may not cover every 2026 team or qualifier; SportRadar or other providers should only be used from legally exported local files.

`2026-06-10` is the recommended pre-tournament cutoff. If historical match features include 2026 World Cup rows, pre-tournament predictions are leaky.

Optional player enrichment is local-file and coverage-gated. Install `requirements-player.txt` only if using optional FBref/Understat/API adapters, configure tokens locally via `.env` if needed, then validate/aggregate local files before merging:

```bash
python scripts/validate_player_data.py --squads data/raw/squads/worldcup_2026_squads.csv --season-stats data/interim/player_season_stats.csv --international-stats data/interim/player_international_stats.csv --coverage-output data/processed/data_coverage_report.csv
python scripts/build_player_feature_aggregates.py --squads data/raw/squads/worldcup_2026_squads.csv --season-stats data/interim/player_season_stats.csv --international-stats data/interim/player_international_stats.csv --output data/processed/player_feature_aggregates.csv --coverage-output data/processed/data_coverage_report.csv
python scripts/merge_player_features.py --matches data/processed/match_features.csv --player-aggregates data/processed/player_feature_aggregates.csv --output data/processed/match_features_player_enriched.csv
```

See `docs/open_data_ingestion_plan.md`, `docs/api_setup.md`, and `docs/sportmonks_provider.md` for source limits, token rules, provider-specific ingestion, and coverage reporting.

Core outputs:

- `data/processed/final_model_comparison_metrics.csv`
- `data/processed/final_model_comparison_predictions.csv`
- `data/processed/final_stage_rates.csv`
- `data/processed/final_champion_rates.csv`
- `data/processed/final_simulation_diagnostics.csv`
- `reports/tables/`
- `reports/figures/`

Smoke configs set `reporting.generate_plots: false`, so they run with only `requirements.txt`. Final report figures require `matplotlib` from `requirements-report.txt`. Set `reporting.generate_plots: false` in a final pipeline config to write tables without figures.

Input templates are provided as starting points only:

- `data/templates/fixture_prediction_input_template.csv`
- `data/templates/match_features_minimum_template.csv`
- `data/templates/team_rating_snapshot_dates_template.csv`

Do not use template/example fixture rows for report predictions.

Optional Bayesian variants remain disabled by default in smoke configs. `configs/final_pipeline_report.yaml` enables the dynamic Bayesian model with `require_bayesian: true`, so missing PyMC/ArviZ fails clearly with instructions to install `requirements-bayes.txt`. `configs/bayesian_dynamic_report.yaml` contains report-oriented settings that should be increased further if runtime allows.

## Dynamic V1 Engine
`dynamic_v1` is a fast deterministic model variant behind explicit configs. It keeps `baseline_v1` and `baseline_v2` behavior intact, uses internal ratings/results/form by default, and consumes local xG/event features only when available. Missing event data is handled as lower coverage and higher uncertainty, not as a runtime error.

Run the smoke and medium dynamic workflows with:

```bash
python scripts/build_xg_features.py
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_dynamic_smoke.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_dynamic_fast.yaml
python scripts/diagnose_dynamic_model.py --config configs/final_pipeline_report_dynamic_fast.yaml
python scripts/diagnose_simulated_paths.py --config configs/final_pipeline_report_dynamic_fast.yaml --num-sims 50 --seed 42 --model-variant dynamic_v1
python scripts/analyze_simulated_path_traces.py --config configs/final_pipeline_report_dynamic_fast.yaml --model-variant dynamic_v1 --generate-if-missing --num-sims 50 --seed 42
python scripts/evaluate_dynamic_v1.py --config configs/final_pipeline_report_dynamic_fast.yaml
```

The dynamic tournament engine reuses the existing 2026 rules helpers. It updates team state only within each Monte Carlo simulation path and does not alter raw data, qualification logic, bracket rules, or baseline final-pipeline defaults.

## Script Usage
- `python scripts/ingest_sample.py --config <path> --input <csv> --output <csv>`
- `python scripts/ingest_international_results.py --input data/raw/international_results/results.csv --output data/interim/matches_canonical.csv --start-date 2016-01-01 --end-date 2026-06-10`
- `python scripts/ingest_openfootball_worldcups.py --raw-dir data/raw/openfootball_worldcup --output data/interim/world_cup_matches.csv --allow-missing`
- `python scripts/build_team_elo_ratings.py --matches data/raw/international_results/results.csv --output data/raw/team_ratings.csv --end-date 2026-06-10 --output-start-date 2016-01-01`
- `python scripts/ingest_team_ratings.py --input data/raw/team_ratings.csv --output data/interim/team_ratings_canonical.csv`
- `python scripts/build_features.py --config <path> --input <csv> --output <csv>`
- `python scripts/merge_team_ratings.py --matches data/processed/match_features.csv --ratings data/interim/team_ratings_canonical.csv --output data/processed/match_features_rated.csv --fixture-output data/processed/fixture_prediction_input_rated.csv --fixture-as-of-date 2026-06-10`
- `python scripts/ingest_statsbomb_open_data.py --input data/raw/statsbomb_open/events --output data/interim/events_canonical.csv --match-metadata data/raw/statsbomb_matches.csv`
- `python scripts/validate_event_data.py --events data/interim/events_canonical.csv --coverage-output data/processed/event_coverage_report.csv`
- `python scripts/build_xg_features.py --events data/interim/events_canonical.csv --shots-output data/interim/shots_with_xg.csv --team-output data/processed/team_event_features.csv --window-matches 5 --end-date 2026-06-10`
- `python scripts/merge_event_features.py --matches data/processed/match_features_rated.csv --team-event-features data/processed/team_event_features.csv --output data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_rated.csv --fixture-output data/processed/fixture_prediction_input_event_enriched.csv --fixture-as-of-date 2026-06-10`
- `python scripts/summarize_match_features.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv`
- `python scripts/summarize_data_coverage.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv --pre-tournament-cutoff 2026-06-10`
- `python scripts/validate_player_data.py --coverage-output data/processed/data_coverage_report.csv`
- `python scripts/build_player_feature_aggregates.py --coverage-output data/processed/data_coverage_report.csv`
- `python scripts/merge_player_features.py --matches data/processed/match_features.csv --player-aggregates data/processed/player_feature_aggregates.csv --output data/processed/match_features_player_enriched.csv`
- `python scripts/run_simulation.py --config <path> --input <csv> --output <csv> --n-sims 500 --seed 7`
- `python scripts/evaluate_baseline.py --input data/processed/match_features.csv --holdout-rows 5`
- `python scripts/fit_bayesian_static.py --input data/processed/match_features.csv --draws 20 --tune 20 --chains 1`
- `python scripts/predict_bayesian_static.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv --posterior-draws 20`
- `python scripts/evaluate_bayesian_static.py --cutoff-date 2025-06-01 --draws 20 --tune 20 --chains 1`
- `python scripts/simulate_bayesian_static.py --fixtures data/processed/fixture_prediction_input.csv --posterior-draws data/processed/bayesian_static_posterior_draws.csv --n-sims 100`
- `python scripts/fit_bayesian_dynamic.py --input data/processed/match_features.csv --draws 20 --tune 20 --chains 1`
- `python scripts/predict_bayesian_dynamic.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv --posterior-draws 20`
- `python scripts/evaluate_bayesian_dynamic.py --cutoff-date 2025-06-01 --draws 20 --tune 20 --chains 1`
- `python scripts/simulate_bayesian_dynamic.py --fixtures data/processed/fixture_prediction_input.csv --posterior-draws data/processed/bayesian_dynamic_posterior_draws.csv --n-sims 100`
- `python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml`
- `python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml`
- `python scripts/run_final_pipeline.py --config configs/final_pipeline_report.yaml`

All scripts preserve the current repo defaults when flags are omitted and now share consistent startup/error logging.
CSV-writing scripts also write JSON metadata sidecars using the conventions in `docs/artifact_conventions.md`.
`run_simulation.py` writes stage-level advancement rates to the requested output path and companion champion rates to a sibling `*_champion_rates.csv` file.

## Data Contracts And Storage
- Supported raw input contracts are documented in `docs/data_contracts.md`.
- Sprint 1 remains file-based; the decision and expected directories/formats are documented in `docs/storage_strategy.md`.
- Processed/interim artifact naming, overwrite behavior, and sidecar metadata are documented in `docs/artifact_conventions.md`.

## Current Modeling Notes
- `BaselinePoissonModel` now handles unseen teams through explicit fallback strengths instead of implicit dictionary defaults.
- `FeatureAwareBaselineModel` consumes engineered fixture rows when rolling-form or rating features are present, and falls back to the old baseline behavior when optional features are missing.
- `wc26.models.interface.MatchPredictionModel` is the shared protocol for future Bayesian models, evaluation, and simulation.
- Match prediction can distinguish neutral-site vs home-advantage assumptions. Tournament simulation currently treats fixtures as neutral-site.
- Evaluation helpers now include chronological splits, leave-one-tournament-out backtests, `log_loss`, `brier_score`, and calibration bins. The script remains a smoke-level entrypoint.
- Full-tournament simulation now advances from Match 73 through Match 104, including extra time and penalties for drawn knockout matches.
- Simulation can consume prediction tables with score rates/probabilities or protocol-compatible model objects, and returns stage-rate diagnostics.
- `BayesianStaticPoissonModel` is optional and requires PyMC/ArviZ from `requirements-bayes.txt`.
- `configs/bayesian_static.yaml` centralizes smoke-safe Bayesian, posterior-draw, backtest, and simulation defaults.
- `DynamicBayesianTeamModel` is optional and uses monthly time-indexed attack/defense states.
- `configs/bayesian_dynamic.yaml` centralizes smoke-safe dynamic Bayesian defaults.
- `configs/final_pipeline.yaml` and `configs/final_pipeline_smoke.yaml` centralize smoke-safe final integration inputs, enabled model variants, simulation settings, and artifact behavior.
- `configs/final_pipeline_report.yaml` disables placeholder fixtures and requires optional Bayesian dependencies for report-mode dynamic Bayesian runs.
- `configs/bayesian_dynamic_report.yaml` provides report-oriented dynamic Bayesian settings.
- Final methodology, assumptions, result interpretation, and reproducibility docs live in `docs/final_methodology.md`, `docs/model_assumptions.md`, `docs/final_results_guide.md`, and `docs/reproducibility_checklist.md`.

## Sprint 1 Limits And Sprint 2 Handoff
- The knockout path follows the published 2026 match schedule and an exact third-place combination table, but the underlying match model is still a lightweight baseline rather than a calibrated tournament-grade predictor.
- Group ranking now uses head-to-head metrics before overall goal difference/goals scored, with optional conduct-score and FIFA-ranking fallbacks when metadata is available.
- Conduct-score and FIFA-ranking inputs are not generated by Sprint 1 ingestion; they are accepted as optional ranking metadata rather than invented internally.
- The baseline Poisson model remains intentionally lightweight and replaceable; Sprint 3 introduced static Bayesian modeling, and Sprint 4 adds the first dynamic Bayesian MVP.

## Notes
- `src/` is the source of truth; notebooks are wrappers for setup/smoke use.
- Current model/simulation interfaces support baseline, static Bayesian, and dynamic Bayesian model variants.
