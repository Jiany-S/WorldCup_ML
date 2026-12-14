# Methodology for the archived workflow

> **Archive · 14 December 2026.** This workflow used post-match Elo, overlapping periods and different evaluation samples. See the [repaired benchmark](https://jiany-s.github.io/WorldCup_ML/) for the six-model comparison and the [reproduction commands](https://github.com/Jiany-S/WorldCup_ML#rebuild-the-research-tables) for the new results.

## Overview

The project predicts FIFA World Cup 2026 outcomes through a package-first workflow:

1. Normalize historical match data into canonical match rows.
2. Build match features.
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
python scripts/ingest_international_results.py --input data/raw/international_results/results.csv --output data/interim/matches_canonical.csv --start-date 2016-01-01 --end-date 2026-06-10
python scripts/ingest_openfootball_worldcups.py --raw-dir data/raw/openfootball_worldcup --output data/interim/world_cup_matches.csv --allow-missing
python scripts/build_features.py --input data/interim/matches_canonical.csv --output data/processed/match_features.csv
python scripts/summarize_data_coverage.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv --pre-tournament-cutoff 2026-06-10
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
```

The raw historical CSV should contain free international results columns such as `date`, `home_team`, `away_team`, `home_score`, `away_score`, `tournament`, `city`, `country`, and `neutral`. The fixture CSV is curated static project data. Real prediction quality depends on whether every 2026 fixture team has enough historical coverage; missing teams reported by the coverage script should be reviewed before final runs.

For clean pre-tournament predictions, use `2026-06-10` as the cutoff. If `match_features.csv` includes 2026 World Cup rows, the run is leaky for pre-tournament claims. Live or in-tournament mode should use a separate fixture file with only remaining fixtures.

Optional team ratings can be added before player enrichment:

```bash
python scripts/build_team_elo_ratings.py --matches data/raw/international_results/results.csv --output data/raw/team_ratings.csv --end-date 2026-06-10 --output-start-date 2016-01-01
python scripts/ingest_team_ratings.py --input data/raw/team_ratings.csv --output data/interim/team_ratings_canonical.csv
python scripts/merge_team_ratings.py --matches data/processed/match_features.csv --ratings data/interim/team_ratings_canonical.csv --output data/processed/match_features_rated.csv --fixture-output data/processed/fixture_prediction_input_rated.csv --fixture-as-of-date 2026-06-10
python scripts/summarize_data_coverage.py --matches data/processed/match_features_rated.csv --fixtures data/processed/fixture_prediction_input.csv --ratings data/interim/team_ratings_canonical.csv --pre-tournament-cutoff 2026-06-10
```

Ratings must come from the local internal Elo builder or local `elo`, `fifa`, or `manual` snapshots. They are not odds or prediction-market data. The internal Elo builder is reproducible from local match results and is intended as a team-strength feature, not as an exact external Elo provider.

Optional event/xG enrichment can be added after rated features when local canonical event data is available:

```bash
python scripts/ingest_statsbomb_open_data.py --input data/raw/statsbomb_open/events --output data/interim/events_canonical.csv --match-metadata data/raw/statsbomb_matches.csv
python scripts/validate_event_data.py --events data/interim/events_canonical.csv --coverage-output data/processed/event_coverage_report.csv
python scripts/build_xg_features.py --events data/interim/events_canonical.csv --shots-output data/interim/shots_with_xg.csv --team-output data/processed/team_event_features.csv --window-matches 5 --end-date 2026-06-10
python scripts/merge_event_features.py --matches data/processed/match_features_rated.csv --team-event-features data/processed/team_event_features.csv --output data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_rated.csv --fixture-output data/processed/fixture_prediction_input_event_enriched.csv --fixture-as-of-date 2026-06-10
python scripts/summarize_data_coverage.py --matches data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_event_enriched.csv --ratings data/interim/team_ratings_canonical.csv --pre-tournament-cutoff 2026-06-10
python scripts/validate_final_inputs.py --config configs/final_pipeline_report_event.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_event.yaml
```

Event/xG features enter the dynamic Bayesian model as optional standardized covariates. They do not change the goal likelihood or make event data mandatory.
Event coverage must be reviewed before making event-enriched claims. StatsBomb Open Data is useful for tests/examples but may not cover all 2026 teams or qualifiers; paid providers should only enter as legally exported local files.

Optional Sportmonks enrichment is a separate explicit experiment. It uses normalized local Sportmonks exports, rolling team features, and a separate enriched fixture input:

```bash
python scripts/audit_sportmonks_data.py --input-dir data/interim --output data/processed/sportmonks_data_inventory.csv --coverage-output data/processed/sportmonks_feature_readiness.csv
python scripts/build_sportmonks_team_match_features.py --input-dir data/interim --output data/processed/sportmonks_team_match_features.csv --coverage-output data/processed/sportmonks_team_match_feature_coverage.csv
python scripts/build_sportmonks_rolling_features.py --team-match-features data/processed/sportmonks_team_match_features.csv --output data/processed/sportmonks_team_rolling_features.csv --window-matches 5 --as-of-date 2026-06-10
python scripts/merge_sportmonks_features.py --rolling-features data/processed/sportmonks_team_rolling_features.csv --fixture-input data/processed/fixture_prediction_input_rated.csv --output data/processed/fixture_prediction_input_sportmonks_enriched.csv --as-of-date 2026-06-10 --allow-exact-name-fallback
python scripts/check_sportmonks_feature_readiness.py --readiness data/processed/sportmonks_feature_readiness.csv --team-match-coverage data/processed/sportmonks_team_match_feature_coverage.csv --rolling-features data/processed/sportmonks_team_rolling_features.csv --allow-fixtures-only --output reports/tables/sportmonks_feature_readiness.md
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_sportmonks_enriched_smoke.yaml
```

Sportmonks is coverage-gated and optional. The experiment model applies zero Sportmonks adjustment when either fixture team lacks usable provider coverage, so missing provider coverage falls back to the calibrated rated baseline instead of inventing values. Do not use Sportmonks odds or betting fields.

If generic provider pulls do not map to World Cup team names, use the national-team mapping workflow before making Sportmonks-enriched prediction claims:

```bash
python scripts/discover_sportmonks_national_teams.py --fixture-input data/processed/fixture_prediction_input.csv --config configs/providers/sportmonks.yaml --as-of-date 2026-06-10 --output data/processed/sportmonks_national_team_mapping_candidates.csv --coverage-output data/processed/sportmonks_national_team_coverage.csv --no-raw
python scripts/resolve_sportmonks_team_mapping.py --candidates data/processed/sportmonks_national_team_mapping_candidates.csv --manual-mapping data/raw/sportmonks/sportmonks_national_team_mapping.csv --output data/processed/sportmonks_national_team_mapping_resolved.csv --unmapped-output data/processed/sportmonks_unmapped_wc_teams.csv
python scripts/ingest_sportmonks_national_team_history.py --mapping data/processed/sportmonks_national_team_mapping_resolved.csv --config configs/providers/sportmonks.yaml --date-from 2022-01-01 --date-to 2026-06-10 --include-set all_non_betting --output-prefix sportmonks_national --no-raw
python scripts/validate_sportmonks_data.py --input-dir data/interim --coverage-output data/processed/sportmonks_national_provider_coverage.csv --output-prefix sportmonks_national
python scripts/audit_sportmonks_data.py --input-dir data/interim --output data/processed/sportmonks_national_data_inventory.csv --coverage-output data/processed/sportmonks_national_feature_readiness.csv --prefix sportmonks_national
python scripts/build_sportmonks_team_match_features.py --input-dir data/interim --output data/processed/sportmonks_national_team_match_features.csv --coverage-output data/processed/sportmonks_national_team_match_feature_coverage.csv --prefix sportmonks_national
python scripts/build_sportmonks_rolling_features.py --team-match-features data/processed/sportmonks_national_team_match_features.csv --output data/processed/sportmonks_national_team_rolling_features.csv --window-matches 5 --as-of-date 2026-06-10
python scripts/merge_sportmonks_features.py --rolling-features data/processed/sportmonks_national_team_rolling_features.csv --fixture-input data/processed/fixture_prediction_input.csv --team-mapping data/processed/sportmonks_national_team_mapping_resolved.csv --output data/processed/fixture_prediction_input_sportmonks_national_enriched.csv --as-of-date 2026-06-10
python scripts/report_sportmonks_wc_team_coverage.py --fixture-input data/processed/fixture_prediction_input.csv --mapping data/processed/sportmonks_national_team_mapping_resolved.csv --rolling-features data/processed/sportmonks_national_team_rolling_features.csv --output reports/tables/sportmonks_wc_team_coverage.md
```

The national workflow never auto-accepts ambiguous team search results, never treats club teams as national teams, and uses exact-name fallback only when explicitly requested.

## Team Strength v1 Methodology

`team_strength_v1` is an explicit experimental model. It does not replace `baseline_v2`, `dynamic_v1`, or `sportmonks_enriched_v1`.

The purpose is to avoid hand-coded overlapping feature sums by building team indexes first:

- attack creation: xG, shots, and shots on target where xG coverage exists
- attack finishing: goals above/below xG, shrunk when xG is unavailable
- defense prevention: opponent xG, shots, and shots on target allowed
- defense outcome: goals conceded
- pressure: pressure edge kept separate from shot and xG creation
- form: recent goal differential signal
- rating prior: Elo/rating signal as a separate prior, not copied into attack or defense

Indexes are built from rolling Sportmonks national-team rows before `as_of_date`. Raw values are winsorized and robust-standardized before scoring. Low-match teams and low-coverage teams are shrunk toward neutral. xG remains optional because coverage is incomplete.

Build and audit the indexes with:

```bash
python scripts/build_team_strength_indexes.py --as-of-date 2026-06-10 --output data/processed/team_strength_indexes.csv --report reports/tables/team_strength_indexes.md
python scripts/build_sportmonks_rolling_features.py --team-match-features data/processed/sportmonks_national_team_match_features.csv --output data/processed/sportmonks_national_team_rolling_features_time_decay.csv --window-matches 12 --as-of-date 2026-06-10 --weighting-mode exponential --form-half-life-days 180 --strength-half-life-days 365 --profile-half-life-days 365 --lineup-half-life-days 180 --form-max-age-days 730 --strength-max-age-days 1095 --profile-max-age-days 1095 --lineup-max-age-days 540 --include-time-decay-diagnostics
python scripts/build_team_strength_indexes.py --rolling-features data/processed/sportmonks_national_team_rolling_features_time_decay.csv --as-of-date 2026-06-10 --output data/processed/team_strength_indexes_time_decay.csv --report reports/tables/team_strength_indexes_time_decay.md
python scripts/build_head_to_head_features.py --team-match-features data/processed/sportmonks_national_team_match_features.csv --fixture-input data/processed/fixture_prediction_input_sportmonks_national_enriched.csv --as-of-date 2026-06-10 --half-life-days 730 --max-age-days 1095 --output data/processed/head_to_head_features.csv --report reports/tables/head_to_head_features.md
python scripts/compare_simple_vs_time_decay_features.py --simple-rolling data/processed/sportmonks_national_team_rolling_features.csv --time-decay-rolling data/processed/sportmonks_national_team_rolling_features_time_decay.csv --indexes data/processed/team_strength_indexes_time_decay.csv --output reports/tables/simple_vs_time_decay_comparison.md --delta-output data/processed/simple_vs_time_decay_feature_delta.csv
python scripts/audit_feature_redundancy.py --rolling-features data/processed/sportmonks_national_team_rolling_features.csv --indexes data/processed/team_strength_indexes.csv --output reports/tables/feature_redundancy_audit.md --corr-output data/processed/feature_correlation_matrix.csv
python scripts/backtest_team_strength_model.py --date-splits 2024-01-01,2025-01-01,2026-01-01 --output reports/tables/team_strength_backtest.md --metrics-output data/processed/team_strength_backtest_metrics.csv
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_team_strength_smoke.yaml
python scripts/build_model_fair_odds.py --predictions data/processed/team_strength_smoke/fixture_predictions.csv --output data/processed/team_strength_smoke/fair_odds.csv --margin-pct 6
python scripts/report_odds_calibration.py --backtest data/processed/team_strength_backtest_metrics.csv --output reports/tables/team_strength_odds_calibration.md --fair-odds data/processed/team_strength_smoke/fair_odds.csv
python scripts/explain_team_strength_predictions.py --output reports/tables/team_strength_fixture_explanations.md
```

Backtesting is time-split only. Sportmonks fixture scores are extracted from the fixture `scores` payload or direct score fields, then propagated into one row per fixture-team. Statistics goals are used only as a fallback when fixture scores are missing. For each split, team-strength indexes are rebuilt from rows dated strictly before the split date, so validation matches do not influence split indexes. If scored Sportmonks targets are unavailable, the backtest reports that metrics cannot be computed rather than inventing results.

`team_strength_v1` supports fixed coefficients and an experimental regularized coefficient-fit path. Learned coefficients are trained only on historical scored matches before each split date and are capped to avoid extreme score-rate adjustments. `baseline_v2` remains the default until evaluation supports replacement.

The optional time-decay run keeps the original simple rolling features available and writes separate recency-weighted artifacts. Exponential weights use soft half-lives rather than a universal hard cutoff: 180 days for form, 365 days for strength/profile, 180 days for lineup continuity, and 730 days for H2H context. Matches older than their max-age windows receive zero weight. H2H is a low-impact fixture-level modifier only and is capped at `0.035` log adjustment.

## Regularized Poisson Strength Methodology

`regularized_poisson_v1` is the preferred lightweight non-Bayesian report model. It replaces manually weighted score-rate adjustments with a fitted Poisson goal likelihood:

```text
log(lambda_team_vs_opp) = intercept + attack_team - defense_opponent + context + learned covariate effects
```

Each historical match is converted into two team-perspective scoring observations. Team attack and defense parameters are estimated jointly and L2-regularized, so low-data teams shrink toward the global scoring average and unseen teams use neutral attack/defense effects. Continuous covariates are standardized on the training split and the same means/scales are reused at prediction time.

The model uses columns only when present, such as rating edges, ranking edges, rolling goals for/against, optional xG/event edges, event coverage, and neutral/home/host context. Optional columns are ignored cleanly when missing. Covariate coefficients are learned from historical prediction data rather than hard-coded country or feature weights.

Bookmaker odds, betting odds, market odds, implied odds, and odds-derived fields are explicitly excluded. Odds-like columns are filtered even if they appear in input data or a config allowlist.

Run the fast fitted-Poisson report config with:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
```

## Odds-style Model Calibration

The project can convert fixture probabilities into model-derived fair odds:

```bash
python scripts/build_model_fair_odds.py --predictions data/processed/team_strength_smoke/fixture_predictions.csv --output data/processed/team_strength_smoke/fair_odds.csv --margin-pct 6
python scripts/report_odds_calibration.py --backtest data/processed/team_strength_backtest_metrics.csv --output reports/tables/team_strength_odds_calibration.md --fair-odds data/processed/team_strength_smoke/fair_odds.csv
```

Fair odds are `1 / probability`. Margin-adjusted odds apply a synthetic configurable overround for comparison only. These are not bookmaker odds and use no betting-market data. Bookmaker prices also include margin, market/liability movement, injury and news adjustments, and trader risk. The current goal is calibrated true probability, not market pricing.

Optional player enrichment is separate and coverage-gated:

```bash
python scripts/validate_player_data.py --squads data/raw/squads/worldcup_2026_squads.csv --season-stats data/interim/player_season_stats.csv --international-stats data/interim/player_international_stats.csv --coverage-output data/processed/data_coverage_report.csv
python scripts/build_player_feature_aggregates.py --squads data/raw/squads/worldcup_2026_squads.csv --season-stats data/interim/player_season_stats.csv --international-stats data/interim/player_international_stats.csv --output data/processed/player_feature_aggregates.csv --coverage-output data/processed/data_coverage_report.csv
python scripts/merge_player_features.py --matches data/processed/match_features.csv --player-aggregates data/processed/player_feature_aggregates.csv --output data/processed/match_features_player_enriched.csv
```

Player features must not be used for final claims unless `data_coverage_report.csv` shows acceptable squad/stat coverage. Missing xG/xA, UCL, or UEL data should remain explicit and optional.

Input templates live under `data/templates/`:

- `fixture_prediction_input_template.csv`
- `match_features_minimum_template.csv`
- `team_rating_snapshot_dates_template.csv`

These templates are examples only. Do not use template/example fixture rows for report predictions.

## Feature Pipeline

Historical match features include:

- canonical team names
- scored outcomes
- neutral-site context
- rolling goals for/against
- optional xG columns
- optional rating/ranking and opponent-adjusted features when available
- optional event/xG covariates such as `xg_diff_a_minus_b`, shot-volume edge, tempo edge, and event-coverage edge

The model layer treats missing advanced features as optional. This keeps smoke workflows runnable on the current sample data while preserving interfaces for richer data. Final/report claims should use real historical match features, not the six-row sample artifact.

## Models

The final comparison supports:

- `BaselinePoissonModel`: team attack/defense rate baseline.
- `FeatureAwareBaselineModel`: baseline plus available feature adjustments.
- `RegularizedPoissonStrengthModel`: fitted opponent-adjusted Poisson GLM with shrunk team attack/defense effects and learned covariate effects; preferred lightweight non-Bayesian report model.
- `DynamicStrengthModel`: fast deterministic `dynamic_v1` model that combines internal ratings, recent results, optional xG/event indicators, uncertainty shrinkage, and tournament-local state updates.
- `SportmonksEnrichedBaselineModel`: explicit optional experiment that starts from the calibrated feature-aware baseline and adds small coverage-gated local Sportmonks rolling-feature adjustments.
- `BayesianStaticPoissonModel`: optional static Bayesian attack/defense model.
- `DynamicBayesianTeamModel`: optional monthly time-indexed attack/defense random-walk model.

Bayesian dependencies remain optional for smoke mode and are installed with `requirements-bayes.txt`. Report mode enables the dynamic Bayesian model with `require_bayesian: true`, so missing PyMC/ArviZ is a hard error.

`dynamic_v1` is an explicit model variant and does not replace `baseline_v2`. Its pre-tournament team state is built from historical results, internal ratings, and optional local event/xG features when those files or columns are present. Missing xG/event coverage falls back to goals, ratings, form, and high uncertainty rather than failing. Tournament simulation can opt into a dynamic match engine with `simulation.dynamic_in_tournament: true` and `simulation.dynamic_match_engine: true`; simulated xG, shots, goals, and dominance update only the current Monte Carlo path and never mutate the fitted global model state.

## Evaluation

Model quality is compared with chronological backtests using:

- multiclass log loss
- multiclass Brier score
- ranked probability score (RPS)
- prediction counts
- cutoff/split labels

Rolling-origin validation uses multiple cutoff dates. Each split trains strictly before the cutoff and tests on rows on or after that cutoff, and the metric output includes both per-cutoff rows and a combined out-of-sample row. Tournament holdout validation trains outside a selected tournament and tests only on that tournament when tournament labels are available.

`configs/final_pipeline_smoke.yaml` uses smoke-safe cutoffs and runtime settings. Tuning mode uses scripts such as `scripts/tune_regularized_poisson.py` to choose model parameters by out-of-sample log loss, Brier score, and RPS. Report mode uses configs such as `configs/final_pipeline_report_regularized_poisson.yaml` with multiple cutoffs and larger simulations. Diagnostic mode writes extra artifacts such as calibration bins, per-model simulation disagreement, and pairwise top-team matrices.

Final model claims require out-of-sample validation, not only plausible champion tables. Bookmaker odds, betting odds, market odds, implied odds, and odds-derived fields are intentionally excluded from prediction, training, tuning, calibration, and simulation.

Regularized Poisson tuning:

```bash
python scripts/tune_regularized_poisson.py --matches data/processed/match_features_rated.csv --cutoffs 2023-06-01,2024-06-01,2025-06-01 --team-regularization 4,8,12 --covariate-regularization 6,12,24 --covariate-sets ratings,ratings_form,all_safe --output data/processed/regularized_poisson_tuning_results.csv --report-output reports/tables/regularized_poisson_tuning.md
python scripts/build_pairwise_top_team_matrix.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --top-n 16 --output data/processed/pairwise_top_team_matrix.csv --report-output reports/tables/pairwise_top_team_matrix.md
python scripts/audit_regularized_poisson_realism.py --config configs/final_pipeline_report_regularized_poisson.yaml --output data/processed/regularized_poisson/realism_audit.csv --report-output reports/tables/regularized_poisson/realism_audit.md
```

Simulation/report hardening outputs are generated by the regularized Poisson report config:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml
python scripts/diagnose_simulated_paths.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --num-sims 200 --seed 42 --model-variant regularized_poisson_v1
python scripts/analyze_simulated_path_traces.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --model-variant regularized_poisson_v1 --generate-if-missing --num-sims 200 --seed 42
```

The final pipeline writes `final_model_card.md`, `champion_decomposition_table.csv`, `suspicion_flags_table.csv`, per-model champion comparison tables, and calibration tables. If `simulation.collect_path_traces: true`, it also writes simulated path traces and opponent frequencies by model variant. The neutral-site pairwise matrix is generated from latest team-level feature snapshots, not copied arbitrary fixture rows, so ordered matchups should mirror. Champion decomposition uses that corrected pairwise rank when available.

Penalty shootouts use a near-coin-flip sigmoid adjustment with configurable `simulation.penalty_strength_alpha`, `simulation.penalty_min_probability`, and `simulation.penalty_max_probability`; the default is deliberately mild and clipped to 40%-60% so penalties are not dominated by regular-time lambda ratios.

Temperature calibration is fitted and summarized on the same prediction rows and writes pre/post metrics plus calibrated fixture probability columns when enabled. Unless `calibration.apply_to_simulation_outcomes: true` is explicitly set and implemented for a score-rate simulation mode, calibrated 1X2 probabilities are report diagnostics only; Monte Carlo still samples from the model lambdas.

Pre-tournament mode keeps fitted team state fixed. Dynamic in-tournament updates are simulation-local scenario mechanics and should be labeled as such. Live/in-tournament mode should use a separate fixture/input file and cutoff that includes only confirmed completed matches available at that time.

## Historical World Cup Replay Validation

Match-level backtests are necessary but not sufficient for judging a tournament simulator. A model can have acceptable individual-match log loss while producing unrealistic finalist or champion distributions after group-stage variance, bracket paths, and knockout compounding. Historical World Cup replay validation treats older tournaments as out-of-sample tournament tests and compares the full probability distribution to what happened.

The replay workflow expects local, non-committed historical inputs under:

```bash
data/historical/world_cups/{year}/fixtures.csv
data/historical/world_cups/{year}/teams.csv
data/historical/world_cups/{year}/actual_results.csv
data/historical/world_cups/{year}/pre_tournament_features.csv
```

Schema templates live under `data/templates/`. The runner filters training data strictly before each tournament start date, then evaluates fixture predictions and tournament-stage probabilities:

```bash
python scripts/replay_historical_world_cups.py --years 2010,2014,2018,2022 --n-sims 100000 --models baseline_v2,team_strength_v1,calibrated_ensemble_v1,regularized_wc_poisson_v1 --output-dir data/processed/historical_replays --report-dir reports/tables/historical_replays
python scripts/compare_historical_replay_models.py --metrics data/processed/historical_replays/replay_metrics.csv --output reports/tables/historical_replays/model_comparison.md
```

The replay metrics include match log loss, Brier score, goal MAE, exact-score accuracy, favorite/draw calibration, the actual champion's pre-tournament probability, runner-up reach-final probability, semi-finalist and quarter-finalist reach probabilities, stage rank correlation, average probability assigned to actual stage achieved, overconfidence, and upset capture.

For 32-team World Cups with eight groups, the historical replay simulator uses simulated group standings, advances the top two from each group, and applies the historical 32-team knockout bracket path. This keeps historical replay logic separate from the 2026 48-team simulator.

`regularized_wc_poisson_v1` is a Groll/Schauberger/Tutz-inspired model variant for this validation layer. It uses shrunk team attack/defense effects plus regularized covariate differences such as ratings, recent goals/xG, squad quality, host context, and data confidence. The purpose is to test whether a structured World Cup Poisson model improves tournament realism without hardcoding country corrections.

Historical champion prediction is evaluated probabilistically, not as a single winner pick. A model can be well calibrated while assigning the eventual champion less than the highest pre-tournament probability, especially in a short knockout tournament.

For 2026, current covariates, ratings, Sportmonks-derived national-team features, xG, pressure, squad-quality features, and H2H context are used only when generated before the `2026-06-10` pre-tournament cutoff. Historical team effects alone are not enough for a current tournament because squads, coaches, player depth, and recent form change materially over time.

## Simulation

Tournament simulation uses score-rate predictions and the 2026 tournament rules implemented under `src/wc26/simulation/`.

Posterior-draw simulations use this contract:

- `fixture_id`
- `draw_id`
- `lambda_a`
- `lambda_b`

For generated knockout matchups, posterior simulations use pair-specific posterior means when available and team/global posterior-mean fallbacks otherwise. This is a pragmatic Sprint 5 integration choice, not a full posterior path model.

Dynamic tournament simulations reuse the same official 2026 group advancement and knockout bracket helpers. The dynamic layer changes only the match engine and simulation-local team state between matches; it does not change qualification rules, third-place mapping, or bracket construction. Path diagnostics can be generated for `dynamic_v1` with:

```bash
python scripts/diagnose_simulated_paths.py --config configs/final_pipeline_report_dynamic_fast.yaml --num-sims 50 --seed 42 --model-variant dynamic_v1
python scripts/analyze_simulated_path_traces.py --config configs/final_pipeline_report_dynamic_fast.yaml --model-variant dynamic_v1 --generate-if-missing --num-sims 50 --seed 42
```

## Reporting Dependencies

Smoke configs set `reporting.generate_plots: false`, so smoke runs require only the default dependencies. Report tables require only the default dependencies. Report figures require `matplotlib` from `requirements-report.txt`. Set `reporting.generate_plots: false` to skip figure generation while still writing tables.

Before report runs, validate inputs:

```bash
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
```
