# Data inventory for the archived workflow

> **Archive · 14 December 2026.** This workflow used post-match Elo, overlapping periods and different evaluation samples. See the [repaired benchmark](https://jiany-s.github.io/WorldCup_ML/) for the six-model comparison and the [reproduction commands](https://github.com/Jiany-S/WorldCup_ML#rebuild-the-research-tables) for the new results.

Last updated: 2026-07-20

This note records the archived data collection and data digestion state for the repo. It is meant to help someone understand what exists locally, what is intentionally not committed, and how to recreate the current artifacts.

## Git And Local Data Policy

Large generated files are local-only. The repo intentionally ignores most of:

- `data/interim/*`
- `data/processed/*`

Exceptions currently kept in git are lightweight reference artifacts such as:

- `data/processed/fixture_prediction_input.csv`
- `data/processed/fixture_prediction_input_sources.md`
- `.gitkeep` files

Do not commit full StatsBomb event data, large generated event CSVs, model cache files, provider exports, or API tokens. The pipeline should be reproducible from scripts and local source files.

## Core Match Data And Current Report Model

The main rated World Cup pipeline is match-result driven and does not require event data.

Current match-data state:

- Real international results ingestion works with cutoff `2026-06-10`.
- OpenFootball World Cup context ingestion works.
- Internal Elo/rating builder works.
- Rated historical match features work.
- Rated fixture features work.
- Fast final pipeline config works:

```powershell
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_rated_fast.yaml
```

Current fast report simulation uses:

- `simulation.model_variant: baseline_v2`
- no betting or odds data
- no web scraping

The archived non-Bayesian report model is `regularized_poisson_v1`, implemented by `RegularizedPoissonStrengthModel`. It fits a regularized opponent-adjusted Poisson scoring likelihood with learned covariate effects and explicit filtering of odds-like fields.

Canonical current report commands:

```powershell
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
```

Current report outputs are local generated artifacts under:

```text
data/processed/regularized_poisson/report/
reports/tables/regularized_poisson/report/
reports/figures/regularized_poisson/report/
```

Winner probabilities for the current model are in:

```text
data/processed/regularized_poisson/report/final_champion_rates.csv
```

Diagnostics for surprising teams are in:

```text
data/processed/pairwise_top_team_matrix.csv
reports/tables/pairwise_top_team_matrix.md
data/processed/regularized_poisson/realism_audit.csv
reports/tables/regularized_poisson/realism_audit.md
```

The final model card is:

```text
reports/tables/regularized_poisson/report/final_model_card.md
```

No bookmaker, betting-market, implied-odds, or odds-derived signal should enter prediction, training, calibration, tuning, or simulation.

## Optional Event And xG Data

The event/xG layer is optional. It is not required for the normal rated pipeline.

The current local event source is StatsBomb Open Data stored outside the repo at a local path like:

```text
C:\Users\jijos\Desktop\open-data\data
```

This local source contains:

- `events/`
- `lineups/`
- `matches/`
- `three-sixty/`
- `competitions.json`

StatsBomb event files are not committed to this repo.

## StatsBomb Event Ingestion State

The canonical event file has been generated locally:

```text
data/interim/events_canonical.csv
```

Current row count:

```text
14,874,171 event rows
```

The ingestion script is chunked by source event file, memory-safe for the current full event export, progress-reporting, and resumable.

Fresh ingest command:

```powershell
python scripts/ingest_statsbomb_open_data.py --input C:\Users\jijos\Desktop\open-data\data\events --output data\interim\events_canonical.csv --match-metadata data\interim\statsbomb_match_metadata.csv --no-strict
```

Resume command if a run stops mid-ingest:

```powershell
python scripts/ingest_statsbomb_open_data.py --input C:\Users\jijos\Desktop\open-data\data\events --output data\interim\events_canonical.csv --match-metadata data\interim\statsbomb_match_metadata.csv --no-strict --resume
```

Important: only use `--resume` when continuing the same output file. If metadata or code changes affect existing rows, run without `--resume` so the script starts clean.

## StatsBomb Match Metadata

StatsBomb event JSON files do not include match dates. Dates come from match metadata.

The current local helper metadata file is:

```text
data/interim/statsbomb_match_metadata.csv
```

Build command:

```powershell
python scripts/build_statsbomb_match_metadata.py --matches-root C:\Users\jijos\Desktop\open-data\data\matches --events-root C:\Users\jijos\Desktop\open-data\data\events --output data\interim\statsbomb_match_metadata.csv --missing-output data\processed\statsbomb_missing_match_metadata_ids.txt
```

Required output columns:

```text
match_id,date,home_team,away_team,competition_id,season_id
```

Optional output columns when available:

```text
competition_name,season_name,match_status,match_week
```

It was built from the local StatsBomb `data/matches` tree. The local StatsBomb checkout currently has metadata for `3,961` of `4,235` event files. The remaining `274` event files do not have matching match metadata in the local checkout, so their event rows have missing dates.

The missing match IDs are recorded locally in:

```text
data/processed/statsbomb_missing_match_metadata_ids.txt
```

Do not fake these dates. For rolling xG/form features, incorrect dates are worse than missing dates because they can leak events into the wrong historical window.

## Event Validation State

Validation command:

```powershell
python scripts/validate_event_data.py --events data\interim\events_canonical.csv --no-strict
```

Current validation status:

- Required columns present.
- Opponent mapping is fixed:
  - `0 missing opponents`
  - `0 matches with invalid opponent mapping`
- Remaining blocking rows: `5`

Remaining validation issues:

- `962,185` rows have missing/invalid dates. These are from the `274` event files without match metadata.
- A very small number of coordinate fields are invalid:
  - `x`: `137`
  - `y`: `244`
  - `end_x`: `726`
  - `end_y`: `776`

These are handled downstream by dropping rows with missing dates or invalid coordinates before xG feature generation.

## xG Feature Digestion State

The xG build script has been patched to be memory-safe, faster, progress-reporting, and resumable.

Fresh xG build command:

```powershell
python scripts\build_xg_features.py --events data\interim\events_canonical.csv --shots-output data\interim\shots_with_xg.csv --team-output data\processed\team_event_features.csv --window-matches 5 --end-date 2026-06-10
```

Resume command:

```powershell
python scripts\build_xg_features.py --events data\interim\events_canonical.csv --shots-output data\interim\shots_with_xg.csv --team-output data\processed\team_event_features.csv --window-matches 5 --end-date 2026-06-10 --resume
```

Current generated xG outputs:

```text
data/interim/shots_with_xg.csv
data/processed/team_event_features.csv
data/processed/team_event_features.csv.progress.json
data/processed/team_event_features.csv.match_team_state.csv
```

Current xG build summary:

- Input event rows read: `14,874,171`
- Event rows used: `13,910,356`
- Shot rows written: `101,221`
- Team event feature rows written: `7,922`
- Dropped rows with missing/invalid date: `962,185`
- Dropped rows with invalid coordinates: `1,630`

The xG formula is intentionally transparent and simple. It is a project-local covariate builder, not a calibrated production xG model.

## Sportmonks Provider State

The Sportmonks provider layer is optional and should not affect the normal rated pipeline unless its generated outputs are explicitly consumed.

Current provider behavior:

- API token is loaded from `SPORTMONKS_API_TOKEN`.
- `scripts/ingest_sportmonks.py` can load `SPORTMONKS_API_TOKEN` from local `.env` when the shell environment does not already define it.
- `.env` must stay local and must not be committed.
- Raw response writing is off by default in `configs/providers/sportmonks.yaml`.
- Use `--no-raw` for test pulls unless raw payload retention is intentionally needed.
- Broad unscoped real ingestion is refused; use a date range, league, season, or explicit endpoint.
- Sportmonks odds/betting payloads are blocked.
- Provider metadata flags such as `has_odds` and `has_premium_odds` are allowed but are not written to canonical outputs.

Recent successful trial fixture pull:

```powershell
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-07 --no-includes --no-raw
```

Generated local outputs from that pull:

```text
data/interim/sportmonks_fixtures.csv
data/interim/sportmonks_fixture_statistics.csv
data/interim/sportmonks_lineups.csv
data/interim/sportmonks_xg_team.csv
data/interim/sportmonks_xg_player.csv
data/interim/sportmonks_pressure.csv
data/processed/sportmonks_provider_coverage.csv
data/processed/sportmonks_api_usage_log.csv
```

Current result for the no-include trial pull:

- `sportmonks_fixtures.csv`: `324` rows
- optional include-derived tables: `0` rows because `--no-includes` was used
- `sportmonks_provider_coverage.csv`: `6` rows

Dry-run examples:

```powershell
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-07 --no-includes --dry-run
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --season-id YOUR_ACCESSIBLE_SEASON_ID --dry-run
```

Validation command for local Sportmonks outputs:

```powershell
python scripts\validate_sportmonks_data.py --input-dir data\interim --coverage-output data\processed\sportmonks_provider_coverage.csv
```

Controlled feature workflow:

```powershell
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-07 --no-includes --no-raw
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-02 --no-raw
python scripts\validate_sportmonks_data.py --input-dir data\interim --coverage-output data\processed\sportmonks_provider_coverage.csv
python scripts\audit_sportmonks_data.py --input-dir data\interim --output data\processed\sportmonks_data_inventory.csv --coverage-output data\processed\sportmonks_feature_readiness.csv
python scripts\build_sportmonks_team_match_features.py --input-dir data\interim --output data\processed\sportmonks_team_match_features.csv --coverage-output data\processed\sportmonks_team_match_feature_coverage.csv
python scripts\build_sportmonks_rolling_features.py --team-match-features data\processed\sportmonks_team_match_features.csv --output data\processed\sportmonks_team_rolling_features.csv --window-matches 5 --as-of-date 2026-06-10
python scripts\merge_sportmonks_features.py --rolling-features data\processed\sportmonks_team_rolling_features.csv --fixture-input data\processed\fixture_prediction_input_rated.csv --output data\processed\fixture_prediction_input_sportmonks_enriched.csv --as-of-date 2026-06-10 --allow-exact-name-fallback
python scripts\check_sportmonks_feature_readiness.py --readiness data\processed\sportmonks_feature_readiness.csv --team-match-coverage data\processed\sportmonks_team_match_feature_coverage.csv --rolling-features data\processed\sportmonks_team_rolling_features.csv --allow-fixtures-only --output reports\tables\sportmonks_feature_readiness.md
```

When include-derived tables are empty or suspicious, run low-call diagnostics before changing transforms or features:

```powershell
python scripts\probe_sportmonks_api.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-07 --sample-size 5 --max-calls 20 --no-raw
python scripts\probe_sportmonks_api.py --config configs\providers\sportmonks.yaml --fixture-ids YOUR_FIXTURE_ID --sample-size 1 --max-calls 10 --no-raw
python scripts\ingest_sportmonks.py --config configs\providers\sportmonks.yaml --date-from 2025-01-01 --date-to 2025-01-02 --include-set all_non_betting --no-raw
python scripts\validate_sportmonks_data.py --input-dir data\interim --coverage-output data\processed\sportmonks_provider_coverage.csv
```

Sportmonks probe outputs are local-only:

```text
data/processed/sportmonks_api_probe_report.csv
data/processed/sportmonks_api_probe_summary.json
data/processed/sportmonks_response_shape_report.csv
```

New Sportmonks-derived processed outputs are local-only:

```text
data/processed/sportmonks_data_inventory.csv
data/processed/sportmonks_feature_readiness.csv
data/processed/sportmonks_team_match_features.csv
data/processed/sportmonks_team_match_feature_coverage.csv
data/processed/sportmonks_team_rolling_features.csv
data/processed/fixture_prediction_input_sportmonks_enriched.csv
```

Feature-building rules:

- Team-match features use only normalized Sportmonks outputs.
- Missing xG, pressure, and lineups are allowed and represented through null feature values plus coverage flags.
- Goals are populated primarily from normalized fixture scores extracted from Sportmonks `scores` payloads or direct score fields. Safe mapped goal statistics are fallback only. Scores are not inferred from unrelated statistics.
- Rolling features use strictly earlier matches only and apply `--as-of-date 2026-06-10` for pre-tournament tables.
- The optional merge writes `fixture_prediction_input_sportmonks_enriched.csv` and does not overwrite the base rated fixture input.

The provider layer must not use betting/odds data. If a payload includes actual odds, betting, bookmaker, or market fields, ingestion should fail rather than silently consume them.

## 2026 Squad Quality Source State

The Mominul World Cup 2026 GitHub dataset is supported as an optional 2026-only squad-quality input. It is not used for 2010/2014/2018/2022 historical replay.

Allowed local raw files:

```text
data/external/mominul_wc2026/teams.csv
data/external/mominul_wc2026/squads_and_players.csv
data/external/mominul_wc2026/venues.csv
```

Forbidden for pre-tournament features:

```text
matches.csv
matches_detailed.csv
match_events.csv
match_lineups.csv
match_team_stats.csv
player_stats.csv
```

Download only the allowlisted files:

```powershell
python scripts\download_mominul_wc2026_dataset.py --output-dir data\external\mominul_wc2026
```

Build and merge squad-quality features:

```powershell
python scripts\build_2026_squad_quality_features.py --teams data\external\mominul_wc2026\teams.csv --players data\external\mominul_wc2026\squads_and_players.csv --fixture-input data\processed\fixture_prediction_input_sportmonks_national_enriched_h2h.csv --output data\processed\squad_quality_features_2026.csv --report reports\tables\squad_quality_features_2026.md
python scripts\merge_squad_quality_into_fixture_input.py --fixture-input data\processed\fixture_prediction_input_sportmonks_national_enriched_h2h.csv --squad-features data\processed\squad_quality_features_2026.csv --output data\processed\fixture_prediction_input_sportmonks_national_enriched_h2h_squad.csv
```

Run the isolated squad-quality experiment:

```powershell
python scripts\run_final_pipeline.py --config configs\final_pipeline_report_squad_quality_2026_full.yaml
python scripts\report_squad_quality_model_audit_2026.py --squad-stage data\processed\squad_quality_2026\full\final_stage_rates.csv --squad-champions data\processed\squad_quality_2026\full\final_champion_rates.csv --baseline-stage data\processed\calibrated_ensemble\full\final_stage_rates.csv --baseline-champions data\processed\calibrated_ensemble\full\final_champion_rates.csv --output reports\tables\squad_quality_model_audit_2026.md
```

Raw Mominul CSVs are ignored locally; only the downloader, config, and generated lightweight reports should be committed.

Sportmonks-enriched prediction experiment:

- `sportmonks_enriched_v1` is available only through explicit Sportmonks experiment configs.
- The default rated final pipeline remains `baseline_v2` and does not require Sportmonks files.
- Sportmonks columns are coverage-gated. If either World Cup fixture team has no usable rolling provider coverage, the model applies zero Sportmonks adjustment and falls back to the calibrated `baseline_v2` behavior for that fixture row.
- Current local sample coverage is enough to test the data path, but it does not yet provide meaningful mapped Sportmonks coverage for all 2026 World Cup fixture teams.
- A national-team mapping workflow now exists to solve the zero mapped WC fixture coverage problem without guessing team IDs or using club teams as national teams.
- Experiment outputs are local-only:

```text
data/processed/sportmonks_enriched_smoke/
data/processed/sportmonks_enriched/
reports/tables/sportmonks_enriched_smoke/
reports/tables/sportmonks_enriched/
reports/tables/sportmonks_enriched_feature_usage.md
reports/tables/sportmonks_enriched_model_comparison.md
```

Smoke command:

```powershell
python scripts\run_final_pipeline.py --config configs\final_pipeline_report_sportmonks_enriched_smoke.yaml
```

Fast experiment command:

```powershell
python scripts\run_final_pipeline.py --config configs\final_pipeline_report_sportmonks_enriched_fast.yaml
```

National-team mapping and coverage workflow:

```powershell
python scripts\discover_sportmonks_national_teams.py --fixture-input data\processed\fixture_prediction_input.csv --config configs\providers\sportmonks.yaml --as-of-date 2026-06-10 --output data\processed\sportmonks_national_team_mapping_candidates.csv --coverage-output data\processed\sportmonks_national_team_coverage.csv --no-raw
python scripts\resolve_sportmonks_team_mapping.py --candidates data\processed\sportmonks_national_team_mapping_candidates.csv --manual-mapping data\raw\sportmonks\sportmonks_national_team_mapping.csv --output data\processed\sportmonks_national_team_mapping_resolved.csv --unmapped-output data\processed\sportmonks_unmapped_wc_teams.csv
python scripts\ingest_sportmonks_national_team_history.py --mapping data\processed\sportmonks_national_team_mapping_resolved.csv --config configs\providers\sportmonks.yaml --date-from 2022-01-01 --date-to 2026-06-10 --include-set all_non_betting --output-prefix sportmonks_national --no-raw
python scripts\validate_sportmonks_data.py --input-dir data\interim --coverage-output data\processed\sportmonks_national_provider_coverage.csv --output-prefix sportmonks_national
python scripts\audit_sportmonks_data.py --input-dir data\interim --output data\processed\sportmonks_national_data_inventory.csv --coverage-output data\processed\sportmonks_national_feature_readiness.csv --prefix sportmonks_national
python scripts\build_sportmonks_team_match_features.py --input-dir data\interim --output data\processed\sportmonks_national_team_match_features.csv --coverage-output data\processed\sportmonks_national_team_match_feature_coverage.csv --prefix sportmonks_national
python scripts\build_sportmonks_rolling_features.py --team-match-features data\processed\sportmonks_national_team_match_features.csv --output data\processed\sportmonks_national_team_rolling_features.csv --window-matches 5 --as-of-date 2026-06-10
python scripts\merge_sportmonks_features.py --rolling-features data\processed\sportmonks_national_team_rolling_features.csv --fixture-input data\processed\fixture_prediction_input.csv --team-mapping data\processed\sportmonks_national_team_mapping_resolved.csv --output data\processed\fixture_prediction_input_sportmonks_national_enriched.csv --as-of-date 2026-06-10
python scripts\report_sportmonks_wc_team_coverage.py --fixture-input data\processed\fixture_prediction_input.csv --mapping data\processed\sportmonks_national_team_mapping_resolved.csv --rolling-features data\processed\sportmonks_national_team_rolling_features.csv --output reports\tables\sportmonks_wc_team_coverage.md
```

National-team outputs are local-only unless they are lightweight templates or docs:

```text
data/processed/sportmonks_national_team_mapping_candidates.csv
data/processed/sportmonks_national_team_coverage.csv
data/processed/sportmonks_national_team_mapping_resolved.csv
data/processed/sportmonks_unmapped_wc_teams.csv
data/interim/sportmonks_national_*.csv
data/processed/sportmonks_national_*.csv
data/processed/fixture_prediction_input_sportmonks_national_enriched.csv
reports/tables/sportmonks_wc_team_coverage.md
```

The committed manual mapping template is:

```text
data/templates/sportmonks_national_team_mapping_template.csv
```

The local manual mapping file is ignored:

```text
data/raw/sportmonks/sportmonks_national_team_mapping.csv
```

## Simulation And Diagnostics State

## Historical World Cup Replay Validation

Historical replay backtesting is now an optional, separate validation layer. It does not affect the normal 2026 rated pipeline or any 2026 outputs.

Expected local input schema:

```text
data/historical/world_cups/{year}/fixtures.csv
data/historical/world_cups/{year}/teams.csv
data/historical/world_cups/{year}/actual_results.csv
data/historical/world_cups/{year}/pre_tournament_features.csv
```

Small schema templates are committed under `data/templates/`:

```text
data/templates/historical_world_cup_fixtures_template.csv
data/templates/historical_world_cup_teams_template.csv
data/templates/historical_world_cup_actual_results_template.csv
data/templates/historical_world_cup_pre_tournament_features_template.csv
```

Replay command:

```powershell
python scripts\replay_historical_world_cups.py --years 2010,2014,2018,2022 --n-sims 100000 --models baseline_v2,team_strength_v1,calibrated_ensemble_v1,regularized_wc_poisson_v1 --rating-prior-sources internal_rating,fifa_rank,fifa_points,fifa_rank_and_points,none --output-dir data\processed\historical_replays --report-dir reports\tables\historical_replays
```

Comparison command:

```powershell
python scripts\compare_historical_replay_models.py --metrics data\processed\historical_replays\replay_metrics.csv --output reports\tables\historical_replays\model_comparison.md
```

Rating-prior source audit command:

```powershell
python scripts\audit_rating_prior_sources.py --metrics data\processed\historical_replays\replay_metrics.csv --output reports\tables\historical_replays\rating_prior_source_audit.md --csv-output data\processed\historical_replays\rating_prior_source_audit.csv
```

Squad-quality feature command for manually supplied local CSVs:

```powershell
python scripts\build_squad_quality_features.py --year 2018 --input data\external\squad_quality\2018_squad_quality.csv --output data\processed\squad_quality_features_2018.csv
```

FIFA ranking feature command for manually supplied local CSVs:

```powershell
python scripts\build_fifa_ranking_features.py --year 2018 --input data\external\fifa_rankings\fifa_rankings_2018_pre_wc.csv --output data\processed\historical_replays\fifa_ranking_features_2018.csv --report reports\tables\historical_replays\fifa_ranking_coverage_2018.md
```

Replay outputs are local-only:

```text
data/processed/historical_replays/
reports/tables/historical_replays/
```

The replay runner filters training matches strictly before each tournament start date. It does not train on the replay tournament's actual results. If local historical inputs or pre-tournament training rows are missing, it writes explicit skipped metrics instead of faking data.

The 2010, 2014, 2018, and 2022 packs have been populated from local OpenFootball-derived World Cup match data and local pre-start match/rating artifacts where available:

```text
data/historical/world_cups/2010/fixtures.csv
data/historical/world_cups/2010/teams.csv
data/historical/world_cups/2010/actual_results.csv
data/historical/world_cups/2010/pre_tournament_features.csv
data/historical/world_cups/2014/fixtures.csv
data/historical/world_cups/2014/teams.csv
data/historical/world_cups/2014/actual_results.csv
data/historical/world_cups/2014/pre_tournament_features.csv
data/historical/world_cups/2018/fixtures.csv
data/historical/world_cups/2018/teams.csv
data/historical/world_cups/2018/actual_results.csv
data/historical/world_cups/2018/pre_tournament_features.csv
data/historical/world_cups/2022/fixtures.csv
data/historical/world_cups/2022/teams.csv
data/historical/world_cups/2022/actual_results.csv
data/historical/world_cups/2022/pre_tournament_features.csv
```

Pack status for each populated year:

- fixtures: `64`
- teams: `32`
- actual result rows: `64`
- pre-tournament feature rows: `32`
- 2018/2022 internal Elo ratings: populated from local rated artifacts strictly before tournament start
- 2010/2014 internal Elo ratings: blank where local rated artifacts do not cover those dates
- recent goals for/against: derived from local pre-start match rows only
- FIFA rank, FIFA points, squad value, player-depth fields, coach tenure, and xG fields: intentionally blank until a local pre-tournament source is added

Validation command:

```powershell
python scripts\validate_historical_world_cup_data.py --year 2010
python scripts\validate_historical_world_cup_data.py --year 2014
python scripts\validate_historical_world_cup_data.py --year 2018
python scripts\validate_historical_world_cup_data.py --year 2022
```

Rating-prior source state:

- `internal_rating` completed for 2010, 2014, 2018, and 2022.
- `none` completed as a sensitivity check with rating-prior columns removed.
- `fifa_rank`, `fifa_points`, and `fifa_rank_and_points` are implemented but currently skip because local `data/external/fifa_rankings/fifa_rankings_{year}_pre_wc.csv` files are not populated.
- Missing FIFA ranking values are not fabricated. The zero-coverage reports live under `reports/tables/historical_replays/fifa_ranking_coverage_{year}.md`.

Current implementation note: 32-team historical World Cups with eight groups use a simulated top-two group stage and historical 32-team knockout bracket path. Other fixture shapes fall back to the supplied fixture list until tournament-specific bracket rules are added.

## Team Strength v1 State

`team_strength_v1` is an explicit experimental model and is not the default.

Current local generated artifacts:

```text
data/processed/team_strength_indexes.csv
data/processed/team_strength_indexes_time_decay.csv
data/processed/feature_correlation_matrix.csv
data/processed/sportmonks_national_team_rolling_features_time_decay.csv
data/processed/head_to_head_features.csv
data/processed/fixture_prediction_input_sportmonks_national_enriched_h2h.csv
data/processed/simple_vs_time_decay_feature_delta.csv
data/processed/team_strength_backtest_metrics.csv
data/processed/team_strength_backtest_diagnostics.csv
data/processed/team_strength_backtest_predictions.csv
data/processed/team_strength_coefficients_by_split.csv
data/processed/team_strength_fixture_explanations.csv
data/processed/team_strength_odds_calibration.csv
data/processed/team_strength_smoke/fair_odds.csv
reports/tables/team_strength_indexes.md
reports/tables/team_strength_indexes_time_decay.md
reports/tables/team_strength_index_report.md
reports/tables/feature_redundancy_audit.md
reports/tables/time_decay_diagnostics.md
reports/tables/head_to_head_features.md
reports/tables/simple_vs_time_decay_comparison.md
reports/tables/team_strength_backtest.md
reports/tables/team_strength_backtest_diagnostics.md
reports/tables/team_strength_odds_calibration.md
reports/tables/team_strength_fixture_explanations.md
```

Commands:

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

Current local score extraction state:

- `data/interim/sportmonks_national_fixtures.csv`: `1,818` scored fixtures out of `1,830`.
- `data/processed/sportmonks_national_team_match_features.csv`: `3,636` scored fixture-team rows out of `3,660`.
- Score source is fixture-level Sportmonks score data first; statistics goals are fallback only.
- Backtest splits now produce metric rows, diagnostics, prediction-level rows, and learned coefficient snapshots.

Current backtest caveat: on the latest local 2022-01-01 to 2026-06-10 Sportmonks national-team slice, `team_strength_v1_fixed` and `team_strength_v1_learned` do not beat `baseline_v2` on average log loss. `team_strength_v1` remains experimental and non-default.

Odds-style outputs are model-derived fair odds only. They are not bookmaker odds and use no betting-market data. Bookmaker odds also include margin, market/liability movement, injury/news adjustments, and trader risk; the project target is calibrated true probability.

Current time-decay state:

- Exponential rolling features are available alongside the original simple rolling features.
- Defaults use 180-day form half-life, 365-day strength/profile half-life, 180-day lineup half-life, and 730-day H2H half-life.
- Max ages are 730 days for form, 1095 days for strength/profile/H2H, and 540 days for lineup continuity.
- H2H is fixture-level context only, low-impact, capped at `0.035` log adjustment, and neutral when effective H2H samples are below `2`.
- `configs/final_pipeline_report_team_strength_smoke.yaml` now points to time-decay/H2H experimental inputs and writes isolated outputs under `data/processed/team_strength_time_decay/`.

Current simulation diagnostics include path tracing artifacts:

```text
reports/tables/simulated_path_diagnostics.md
data/processed/simulated_path_traces.csv
data/processed/simulated_path_opponent_frequencies.csv
```

Path tracing is diagnostic only. It should not change normal pipeline behavior, model weights, bracket rules, or qualification logic.

Current forensic interpretation of surprising champion rates:

- No confirmed champion-counting or bracket-mapping bug.
- Argentina high rate is mostly explained by `baseline_v2` plus favorable path.
- Morocco and Iran high rates appear under both `baseline_v1` and `baseline_v2`, so they are not only an Elo-adjustment artifact.
- Path effects, model calibration, baseline goal rates, and 48-team best-third variance remain the main explanation before any model tuning.

## Tests Recently Verified

Full test suite:

```powershell
python -m pytest tests -q
```

Current result:

```text
337 passed
```

## Reproduction Order For A Fresh Local Machine

1. Install package dependencies.
2. Recreate or obtain local raw/open data outside git.
3. Build canonical match and rating artifacts for the rated pipeline.
4. Run the fast rated final pipeline if event data is not needed.
5. Optional: build StatsBomb match metadata CSV locally with `scripts/build_statsbomb_match_metadata.py`.
6. Optional: ingest StatsBomb events into `data/interim/events_canonical.csv`.
7. Optional: validate event data with `--no-strict`.
8. Optional: build chunked xG/team event features.
9. Optional: run scoped Sportmonks provider pulls into local ignored CSVs.
10. Optional: merge event/provider features into match/fixture inputs and run event-aware configs.

The default reliable path remains the rated match pipeline. Event/xG features are additive and should remain optional until the missing-date coverage is resolved or accepted as a documented drop.
