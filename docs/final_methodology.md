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
- `DynamicStrengthModel`: fast deterministic `dynamic_v1` model that combines internal ratings, recent results, optional xG/event indicators, uncertainty shrinkage, and tournament-local state updates.
- `BayesianStaticPoissonModel`: optional static Bayesian attack/defense model.
- `DynamicBayesianTeamModel`: optional monthly time-indexed attack/defense random-walk model.

Bayesian dependencies remain optional for smoke mode and are installed with `requirements-bayes.txt`. Report mode enables the dynamic Bayesian model with `require_bayesian: true`, so missing PyMC/ArviZ is a hard error.

`dynamic_v1` is an explicit model variant and does not replace `baseline_v2`. Its pre-tournament team state is built from leakage-safe historical results, internal ratings, and optional local event/xG features when those files or columns are present. Missing xG/event coverage falls back to goals, ratings, form, and high uncertainty rather than failing. Tournament simulation can opt into a dynamic match engine with `simulation.dynamic_in_tournament: true` and `simulation.dynamic_match_engine: true`; simulated xG, shots, goals, and dominance update only the current Monte Carlo path and never mutate the fitted global model state.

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
