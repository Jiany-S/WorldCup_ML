# Sportmonks Provider

Sportmonks is an optional provider layer for accessible Football API v3 data. It is not required for the rated World Cup pipeline, and it is not plugged into `dynamic_v1` yet.

## Token Setup

Set the API token locally. Do not commit `.env` or tokens.

```powershell
$env:SPORTMONKS_API_TOKEN="your-token"
```

The ingest CLI also reads `SPORTMONKS_API_TOKEN` from the repo-local `.env` file when the shell variable is not already set. A shell environment variable takes precedence over `.env`.

The CLI defaults to `SPORTMONKS_API_TOKEN` and also supports:

```powershell
--api-token-env SPORTMONKS_API_TOKEN
```

The token is never printed and is not written to metadata or CSV artifacts.

## Dry Run

Use dry-run first. It prints planned redacted endpoints and makes no API calls.

```powershell
python scripts/ingest_sportmonks.py --config configs/providers/sportmonks.yaml --dry-run
```

Dry-run does not require `SPORTMONKS_API_TOKEN`.

## Trial Or Accessible Data

Do not assume World Cup 2026 is available in a trial account. Use whichever leagues, seasons, fixtures, or date ranges your account can access.

Examples:

```powershell
python scripts/ingest_sportmonks.py --config configs/providers/sportmonks.yaml --mode trial --season-id 12345
```

```powershell
python scripts/ingest_sportmonks.py --config configs/providers/sportmonks.yaml --league-id 8 --season-id 21646
```

```powershell
python scripts/ingest_sportmonks.py --config configs/providers/sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-31
```

```powershell
python scripts/ingest_sportmonks.py --config configs/providers/sportmonks.yaml --fixture-ids 123,456
```

Real ingestion refuses a broad unscoped `/fixtures` call. Provide at least one scoped selector such as `--fixture-ids`, `--season-id`, `--date-from/--date-to`, or `--team-ids`.

## Controlled Feature Workflow

The current goal is to build audited, feature-ready Sportmonks tables. Do not plug Sportmonks directly into model weights yet.

Step 1: safe test pull without includes:

```powershell
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-07 --no-includes --no-raw
```

Step 2: small include-enabled pull:

```powershell
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-02 --no-raw
```

Step 3: validate normalized provider tables:

```powershell
python scripts\validate_sportmonks_data.py --input-dir data\interim --coverage-output data\processed\sportmonks_provider_coverage.csv
```

Step 4: audit accessible data and feature readiness:

```powershell
python scripts\audit_sportmonks_data.py --input-dir data\interim --output data\processed\sportmonks_data_inventory.csv --coverage-output data\processed\sportmonks_feature_readiness.csv
```

Step 5: build fixture-team features:

```powershell
python scripts\build_sportmonks_team_match_features.py --input-dir data\interim --output data\processed\sportmonks_team_match_features.csv --coverage-output data\processed\sportmonks_team_match_feature_coverage.csv
```

Step 6: build leakage-safe rolling features:

```powershell
python scripts\build_sportmonks_rolling_features.py --team-match-features data\processed\sportmonks_team_match_features.csv --output data\processed\sportmonks_team_rolling_features.csv --window-matches 5 --as-of-date 2026-06-10
```

Step 7: optionally create an enriched fixture input:

```powershell
python scripts\merge_sportmonks_features.py --rolling-features data\processed\sportmonks_team_rolling_features.csv --fixture-input data\processed\fixture_prediction_input_rated.csv --output data\processed\fixture_prediction_input_sportmonks_enriched.csv --as-of-date 2026-06-10 --allow-exact-name-fallback
```

This last step writes a separate file and does not overwrite `data/processed/fixture_prediction_input.csv`.

## Raw, Interim, And Processed Outputs

Normalized provider outputs are written to `data/interim`:

- `sportmonks_fixtures.csv`
- `sportmonks_fixture_statistics.csv`
- `sportmonks_lineups.csv`
- `sportmonks_xg_team.csv`
- `sportmonks_xg_player.csv`
- `sportmonks_pressure.csv`

Coverage is written to:

- `data/processed/sportmonks_provider_coverage.csv`
- `data/processed/sportmonks_data_inventory.csv`
- `data/processed/sportmonks_feature_readiness.csv`
- `data/processed/sportmonks_team_match_feature_coverage.csv`

Feature-ready optional outputs are written to:

- `data/processed/sportmonks_team_match_features.csv`
- `data/processed/sportmonks_team_rolling_features.csv`
- `data/processed/fixture_prediction_input_sportmonks_enriched.csv`

API usage is logged locally to:

- `data/processed/sportmonks_api_usage_log.csv`

Raw JSON is off by default for safety. `configs/providers/sportmonks.yaml` keeps `raw_output_dir: null`; raw JSON responses are only persisted when `--raw-output-dir` is provided:

```powershell
python scripts/ingest_sportmonks.py --config configs/providers/sportmonks.yaml --season-id 12345 --raw-output-dir data/raw/sportmonks
```

Use `--no-raw` to force no raw persistence.

Raw payloads are defensively scrubbed for token-like fields before local persistence. The token is still sent to the Sportmonks API request as required, but it is not printed, logged, or written to artifact metadata.

## Validation

Validate normalized tables with:

```powershell
python scripts/validate_sportmonks_data.py --input-dir data/interim --coverage-output data/processed/sportmonks_provider_coverage.csv
```

Validation checks required columns, impossible duplicates, xG source/coverage fields, and forbids odds or betting columns. Missing xG or pressure is allowed and reported as zero coverage.

## When Include Tables Are Empty

Empty include-derived tables can mean trial/subscription limits, wrong include names, date ranges without completed data, endpoint-specific access limits, or an unrecognized response shape. Use the probe before changing model code.

A. Probe base fixtures:

```powershell
python scripts\probe_sportmonks_api.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-07 --sample-size 5 --max-calls 20 --no-raw
```

B. Probe one known fixture with all non-betting includes:

```powershell
python scripts\probe_sportmonks_api.py --config configs\providers\sportmonks.yaml --fixture-ids YOUR_FIXTURE_ID --sample-size 1 --max-calls 10 --no-raw
```

C. Try include-enabled ingest:

```powershell
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-02 --include-set all_non_betting --no-raw
```

D. Validate:

```powershell
python scripts\validate_sportmonks_data.py --input-dir data\interim --coverage-output data\processed\sportmonks_provider_coverage.csv
```

Probe outputs are local/generated:

- `data/processed/sportmonks_api_probe_report.csv`
- `data/processed/sportmonks_api_probe_summary.json`
- `data/processed/sportmonks_response_shape_report.csv`

The ingest CLI supports named include sets:

```powershell
--include-set base
--include-set participants_scores_state
--include-set statistics
--include-set lineups
--include-set events
--include-set formations
--include-set xg
--include-set pressure
--include-set all_non_betting
```

Custom non-betting includes are supported with:

```powershell
--include "participants;scores;state"
```

`--no-includes` remains supported and is equivalent to `--include-set base`. Betting/odds includes are rejected.

## Sportmonks-Enriched Prediction Experiment

Sportmonks can be used in predictions only through the explicit `sportmonks_enriched_v1` experiment. It is not part of the default rated pipeline, and it does not replace `baseline_v2`.

Build or refresh the local Sportmonks feature inputs first:

```powershell
python scripts\audit_sportmonks_data.py --input-dir data\interim --output data\processed\sportmonks_data_inventory.csv --coverage-output data\processed\sportmonks_feature_readiness.csv
python scripts\build_sportmonks_team_match_features.py --input-dir data\interim --output data\processed\sportmonks_team_match_features.csv --coverage-output data\processed\sportmonks_team_match_feature_coverage.csv
python scripts\build_sportmonks_rolling_features.py --team-match-features data\processed\sportmonks_team_match_features.csv --output data\processed\sportmonks_team_rolling_features.csv --window-matches 5 --as-of-date 2026-06-10
python scripts\merge_sportmonks_features.py --rolling-features data\processed\sportmonks_team_rolling_features.csv --fixture-input data\processed\fixture_prediction_input_rated.csv --output data\processed\fixture_prediction_input_sportmonks_enriched.csv --as-of-date 2026-06-10 --allow-exact-name-fallback
python scripts\check_sportmonks_feature_readiness.py --readiness data\processed\sportmonks_feature_readiness.csv --team-match-coverage data\processed\sportmonks_team_match_feature_coverage.csv --rolling-features data\processed\sportmonks_team_rolling_features.csv --allow-fixtures-only --output reports\tables\sportmonks_feature_readiness.md
```

Run the smoke experiment with:

```powershell
python scripts\run_final_pipeline.py --config configs\final_pipeline_report_sportmonks_enriched_smoke.yaml
```

Run the larger explicit experiment with:

```powershell
python scripts\run_final_pipeline.py --config configs\final_pipeline_report_sportmonks_enriched_fast.yaml
```

The experiment writes separate local outputs under `data/processed/sportmonks_enriched*` and `reports/tables/sportmonks_enriched*`. It also writes root diagnostic aliases:

- `reports/tables/sportmonks_enriched_feature_usage.md`
- `reports/tables/sportmonks_enriched_model_comparison.md`

The enriched model uses Sportmonks columns only when both teams in a fixture have usable rolling coverage. If coverage is missing for a World Cup fixture team, the adjustment is zero and the model falls back to the calibrated `baseline_v2` behavior for that row. This is expected while local Sportmonks pulls cover only a small sample of fixtures or leagues.

No model-quality improvement claim should be made from this experiment until the diagnostics show meaningful team coverage for the actual prediction fixtures and the comparison metrics improve in leakage-safe backtests.

## National-Team Mapping Workflow

The generic Sportmonks-enriched fixture input can have zero useful World Cup coverage when provider team names or IDs are not mapped to the canonical WC fixture teams. Use the national-team workflow to discover candidates, resolve mappings, ingest bounded history, and merge by Sportmonks team ID.

Discovery is bounded and candidate-only:

```powershell
python scripts\discover_sportmonks_national_teams.py --fixture-input data\processed\fixture_prediction_input.csv --config configs\providers\sportmonks.yaml --as-of-date 2026-06-10 --output data\processed\sportmonks_national_team_mapping_candidates.csv --coverage-output data\processed\sportmonks_national_team_coverage.csv --no-raw
```

The discovery endpoint pattern is config-driven. The default is `teams/search/{query}`; if Sportmonks changes the accessible team-search endpoint for the local account, set `national_team_discovery.endpoint_patterns` in `configs/providers/sportmonks.yaml`.

Resolve mappings with manual override support:

```powershell
python scripts\resolve_sportmonks_team_mapping.py --candidates data\processed\sportmonks_national_team_mapping_candidates.csv --manual-mapping data\raw\sportmonks\sportmonks_national_team_mapping.csv --output data\processed\sportmonks_national_team_mapping_resolved.csv --unmapped-output data\processed\sportmonks_unmapped_wc_teams.csv
```

Use `data/templates/sportmonks_national_team_mapping_template.csv` as the committed template. The local manual mapping file under `data/raw/sportmonks/` is ignored and must not be committed. The resolver auto-accepts only one high-confidence exact national-team match; ambiguous teams stay in manual review.

Ingest bounded national-team fixture history:

```powershell
python scripts\ingest_sportmonks_national_team_history.py --mapping data\processed\sportmonks_national_team_mapping_resolved.csv --config configs\providers\sportmonks.yaml --date-from 2022-01-01 --date-to 2026-06-10 --include-set all_non_betting --output-prefix sportmonks_national --no-raw
```

The default team-history endpoint pattern is `fixtures/between/{date_from}/{date_to}/{team_id}`. If that endpoint is not accessible for the local account, configure `national_team_history.endpoint_patterns`. The script never broad-downloads and deduplicates fixtures returned for both teams.

Validate and build national-team features:

```powershell
python scripts\validate_sportmonks_data.py --input-dir data\interim --coverage-output data\processed\sportmonks_national_provider_coverage.csv --output-prefix sportmonks_national
python scripts\audit_sportmonks_data.py --input-dir data\interim --output data\processed\sportmonks_national_data_inventory.csv --coverage-output data\processed\sportmonks_national_feature_readiness.csv --prefix sportmonks_national
python scripts\build_sportmonks_team_match_features.py --input-dir data\interim --output data\processed\sportmonks_national_team_match_features.csv --coverage-output data\processed\sportmonks_national_team_match_feature_coverage.csv --prefix sportmonks_national
python scripts\build_sportmonks_rolling_features.py --team-match-features data\processed\sportmonks_national_team_match_features.csv --output data\processed\sportmonks_national_team_rolling_features.csv --window-matches 5 --as-of-date 2026-06-10
```

Merge by resolved Sportmonks team ID:

```powershell
python scripts\merge_sportmonks_features.py --rolling-features data\processed\sportmonks_national_team_rolling_features.csv --fixture-input data\processed\fixture_prediction_input.csv --team-mapping data\processed\sportmonks_national_team_mapping_resolved.csv --output data\processed\fixture_prediction_input_sportmonks_national_enriched.csv --as-of-date 2026-06-10
```

Exact-name fallback is disabled by default. Use `--allow-exact-name-fallback` only for diagnostics or controlled tests.

Report WC team coverage:

```powershell
python scripts\report_sportmonks_wc_team_coverage.py --fixture-input data\processed\fixture_prediction_input.csv --mapping data\processed\sportmonks_national_team_mapping_resolved.csv --rolling-features data\processed\sportmonks_national_team_rolling_features.csv --output reports\tables\sportmonks_wc_team_coverage.md
```

Run the national enriched smoke experiment only after the enriched fixture file exists:

```powershell
python scripts\run_final_pipeline.py --config configs\final_pipeline_report_sportmonks_national_enriched_smoke.yaml
```

## Team Strength v1 Experiment

`team_strength_v1` is a separate experiment that consumes the national Sportmonks rolling features through team-strength indexes instead of directly summing raw goals, xG, shots, shots on target, pressure, and ratings.

Build the indexes and audits with:

```powershell
python scripts\build_team_strength_indexes.py --as-of-date 2026-06-10 --output data\processed\team_strength_indexes.csv --report reports\tables\team_strength_indexes.md
python scripts\build_sportmonks_rolling_features.py --team-match-features data\processed\sportmonks_national_team_match_features.csv --output data\processed\sportmonks_national_team_rolling_features_time_decay.csv --window-matches 12 --as-of-date 2026-06-10 --weighting-mode exponential --form-half-life-days 180 --strength-half-life-days 365 --profile-half-life-days 365 --lineup-half-life-days 180 --form-max-age-days 730 --strength-max-age-days 1095 --profile-max-age-days 1095 --lineup-max-age-days 540 --include-time-decay-diagnostics
python scripts\build_team_strength_indexes.py --rolling-features data\processed\sportmonks_national_team_rolling_features_time_decay.csv --as-of-date 2026-06-10 --output data\processed\team_strength_indexes_time_decay.csv --report reports\tables\team_strength_indexes_time_decay.md
python scripts\build_head_to_head_features.py --team-match-features data\processed\sportmonks_national_team_match_features.csv --fixture-input data\processed\fixture_prediction_input_sportmonks_national_enriched.csv --as-of-date 2026-06-10 --half-life-days 730 --max-age-days 1095 --output data\processed\head_to_head_features.csv --report reports\tables\head_to_head_features.md
python scripts\compare_simple_vs_time_decay_features.py --simple-rolling data\processed\sportmonks_national_team_rolling_features.csv --time-decay-rolling data\processed\sportmonks_national_team_rolling_features_time_decay.csv --indexes data\processed\team_strength_indexes_time_decay.csv --output reports\tables\simple_vs_time_decay_comparison.md --delta-output data\processed\simple_vs_time_decay_feature_delta.csv
python scripts\audit_feature_redundancy.py --rolling-features data\processed\sportmonks_national_team_rolling_features.csv --indexes data\processed\team_strength_indexes.csv --output reports\tables\feature_redundancy_audit.md --corr-output data\processed\feature_correlation_matrix.csv
python scripts\backtest_team_strength_model.py --date-splits 2024-01-01,2025-01-01,2026-01-01 --output reports\tables\team_strength_backtest.md --metrics-output data\processed\team_strength_backtest_metrics.csv
python scripts\run_final_pipeline.py --config configs\final_pipeline_report_team_strength_smoke.yaml
python scripts\build_model_fair_odds.py --predictions data\processed\team_strength_smoke\fixture_predictions.csv --output data\processed\team_strength_smoke\fair_odds.csv --margin-pct 6
python scripts\report_odds_calibration.py --backtest data\processed\team_strength_backtest_metrics.csv --output reports\tables\team_strength_odds_calibration.md --fair-odds data\processed\team_strength_smoke\fair_odds.csv
python scripts\explain_team_strength_predictions.py --output reports\tables\team_strength_fixture_explanations.md
```

The index builder uses winsorized robust z-scores, low-match shrinkage, coverage shrinkage, and optional xG contribution. Pressure remains its own index. Rating/Elo remains a prior.

The time-decay workflow is explicit and experimental. It keeps simple rolling outputs available while adding exponential half-lives for recency-aware features. H2H features are fixture-level context only, require at least two effective prior meetings, and are capped at a tiny log-rate adjustment.

The backtest writes aggregate metrics, split diagnostics, prediction-level scored rows, and learned coefficient snapshots:

- `data/processed/team_strength_backtest_metrics.csv`
- `data/processed/team_strength_backtest_diagnostics.csv`
- `data/processed/team_strength_backtest_predictions.csv`
- `data/processed/team_strength_coefficients_by_split.csv`
- `reports/tables/team_strength_backtest_diagnostics.md`

This model is experimental. `baseline_v2` remains the default until time-based backtests have scored targets and show better performance.

## Odds-style Model Calibration

`scripts/build_model_fair_odds.py` converts predicted fixture probabilities into model-derived fair odds and optional synthetic margin-adjusted odds. `scripts/report_odds_calibration.py` summarizes log loss, Brier score, favorite/draw/upset calibration, 0.10-width probability buckets, and fair-odds examples when prediction-level backtest rows are available.

These outputs are not bookmaker odds and do not use betting-market data. Bookmaker odds include margin, market/liability movement, injuries, news, and trader risk. The project target is calibrated true probability, not market pricing.

## Feature-Building Rules

`scripts/build_sportmonks_team_match_features.py` builds one row per fixture-team from normalized Sportmonks CSVs. Goals are populated primarily from normalized fixture-level scores extracted from Sportmonks `scores` payloads or direct score fields. Safe mapped statistic names in `sportmonks_fixture_statistics.csv` are used only as a fallback when fixture scores are missing. The script does not infer scores from other statistics and does not invent xG.

`scripts/build_sportmonks_rolling_features.py` uses only strictly earlier matches for each team row. The `--as-of-date` cutoff filters the source rows before output is written, so future fixtures are not included in pre-match features.

`scripts/merge_sportmonks_features.py` merges by resolved Sportmonks team ID when `--team-mapping` is provided. Exact team-name matching is disabled by default and is available only with `--allow-exact-name-fallback`. Missing Sportmonks coverage is filled with `0`. The script writes a separate enriched fixture file for later experiments.

## xG And Pressure Caveat

Sportmonks xG and pressure can depend on subscription level or add-ons. The provider layer never makes xG mandatory. If xG is unavailable, the tables stay empty with stable columns and coverage reports zero.

## Future Integration

The current layer creates normalized provider outputs only. Later work can merge:

- `sportmonks_xg_team.csv` into `team_event_features.csv`
- `sportmonks_xg_player.csv` into a future `player_event_features.csv`
- `sportmonks_lineups.csv` into availability or player-minutes features
- `sportmonks_pressure.csv` into tempo/pressure features

Any future merge should keep source fields such as `provider=sportmonks`, `xg_source=sportmonks`, and `event_source_coverage_score` so models can distinguish real provider coverage from fallback features.

## Constraints

- Do not use betting or odds data.
- Do not scrape web pages.
- Do not commit raw Sportmonks exports.
- Do not commit API tokens.
- Keep Sportmonks optional.
- Keep the normal rated pipeline working without Sportmonks.
