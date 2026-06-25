# Data Contracts

Sprint 1 supports deterministic loaders that emit the canonical match schema in `src/wc26/schemas/match.py`.

## Canonical Match Schema

Required fields:

- `match_id`: stable internal identifier. If a loader does not receive one, it should generate one deterministically from source/date/competition/teams/source_match_id.
- `date`: match date parseable as a calendar date.
- `competition`: non-empty competition name.
- `team_a`: non-empty first team name after harmonization.
- `team_b`: non-empty second team name after harmonization; must differ from `team_a`.

Optional fields:

- `goals_a`, `goals_b`: non-negative final scores. Both must be present or both omitted.
- `xg_a`, `xg_b`: optional non-negative expected-goals values. Both must be present or both omitted.
- `neutral_site`: boolean, defaults to `true`.
- `venue`: stadium or host venue name.
- `stage`: source stage/round label.
- `source`: loader/source identifier.
- `source_match_id`: source-system match identifier.

## OpenFootball-Style CSV

Configured in `configs/data_sources.yaml` under `openfootball`.

Required source columns by default:

- `date`
- `competition`
- `home_team`
- `away_team`
- `home_goals`
- `away_goals`

Optional source columns by default:

- `venue`
- `stage`
- `source_match_id`
- `neutral_site`
- `home_xg`
- `away_xg`

The loader maps source columns through `column_map`, applies centralized team-name harmonization, validates each row with `MatchRecord`, and writes canonical CSV output.

## StatsBomb Match Metadata JSON

Configured in `configs/data_sources.yaml` under `statsbomb`.

Supported Sprint 1 input is match metadata JSON, not event streams. The loader accepts:

- a single match JSON object
- a list of match JSON objects
- an object with a `matches` list
- a directory containing any of the above as `*.json`

Required StatsBomb-style fields:

- `match_date`, `date`, or `match_datetime`
- `competition.competition_name` or `competition_name`
- `home_team.home_team_name` or `home_team_name`
- `away_team.away_team_name` or `away_team_name`
- `home_score` or `home_goals`
- `away_score` or `away_goals`

Optional fields:

- `match_id` or `id` maps to `source_match_id`
- `stadium.name` or `stadium_name` maps to `venue`
- `competition_stage.name` or `stage` maps to `stage`
- `neutral_site` or `neutral_ground` maps to `neutral_site`
- `home_xg` and `away_xg` map to optional xG columns when present

## Rating/Ranking Snapshot CSV

Configured in `configs/data_sources.yaml` under `ratings`.

Expected raw path:

- `data/raw/team_ratings.csv`

Required source columns:

- `date`
- `team`
- `rating`
- `rating_rank`
- `source`

Optional source columns:

- `confederation`
- `rating_type`
- `as_of_date`
- `matches_played`
- `last_match_id`
- `competition`

Accepted `source` values:

- `elo`
- `fifa`
- `manual`

Canonical output path:

- `data/interim/team_ratings_canonical.csv`

Canonical output columns:

- `date`: rating snapshot date.
- `team`: canonical team name.
- `rating`: numeric team strength rating.
- `rating_rank`: integer rank where lower usually means stronger.
- `source`: one of `elo`, `fifa`, or `manual`.
- `confederation`: optional confederation label.
- `rating_type`: optional provider-specific rating type; defaults to `source`.
- `as_of_date`: optional cutoff date if latest-per-team snapshots are exported.

Rules:

- Team names are normalized through `harmonize.py`.
- Duplicate `team` and `date` snapshots are invalid unless a future config explicitly defines a resolution strategy.
- Template/example rows are invalid as final inputs.
- Rating ingestion with `--as-of-date` keeps the latest snapshot per team with `date <= as_of_date`.
- Feature joins must use the latest snapshot with `date <= match_date` or `date <= as_of_date`.
- Internal Elo ratings can be generated from local historical results with `python scripts/build_team_elo_ratings.py --matches data/raw/international_results/results.csv --output data/raw/team_ratings.csv --end-date 2026-06-10 --output-start-date 2016-01-01`.
- The internal Elo builder writes `source=elo` and `rating_type=elo_internal`. It is a reproducible local strength covariate, not an exact copy of any external Elo provider.
- Build with `python scripts/ingest_team_ratings.py --input data/raw/team_ratings.csv --output data/interim/team_ratings_canonical.csv`.
- Merge with `python scripts/merge_team_ratings.py --matches data/processed/match_features.csv --ratings data/interim/team_ratings_canonical.csv --output data/processed/match_features_rated.csv --fixture-output data/processed/fixture_prediction_input_rated.csv --fixture-as-of-date 2026-06-10`.

## 2026 Fixture Config

Configured in `configs/data_sources.yaml` under `fixtures`.

Supported formats:

- YAML with a top-level `fixtures` list.
- CSV with equivalent columns.

Required fixture fields:

- `stage`
- `team_a`
- `team_b`

Optional fixture fields:

- `fixture_id`
- `match_no`
- `date`
- `group`
- `neutral_site`
- `venue`

Rules:

- `team_a` and `team_b` may be known teams or seed slots such as `A1`.
- Missing `fixture_id` is generated deterministically.
- Missing `neutral_site` defaults to `true`.

## Canonical Event Data

Configured in `configs/data_sources.yaml` under `statsbomb_events`.

Expected canonical path:

- `data/interim/events_canonical.csv`

Required columns:

- `match_id`
- `date`
- `team`
- `opponent`
- `player`
- `event_type`
- `period`
- `timestamp_seconds`
- `x`
- `y`
- `end_x`
- `end_y`
- `outcome`
- `body_part`
- `is_shot`
- `is_goal`
- `source`

Optional columns:

- `shot_type`
- `assist_type`
- `under_pressure`
- `play_pattern`
- `possession_id`
- `competition`
- `provider_match_id`
- `provider_event_id`

Rules:

- Coordinates are normalized to a 120 by 80 pitch, attacking left-to-right.
- `x` and `end_x` must be between 0 and 120; `y` and `end_y` must be between 0 and 80.
- `timestamp_seconds` must be non-negative.
- `is_shot` and `is_goal` must be boolean-like.
- Template/example rows are invalid.
- Validate with `python scripts/validate_event_data.py --events data/interim/events_canonical.csv --coverage-output data/processed/event_coverage_report.csv`.
- Convert local StatsBomb event JSON with `python scripts/ingest_statsbomb_open_data.py --input data/raw/statsbomb_open/events --output data/interim/events_canonical.csv --match-metadata data/raw/statsbomb_matches.csv`.
- StatsBomb match metadata CSV must include `match_id`, `date`, `home_team`, and `away_team` so opponents can be mapped correctly.
- Event data is optional and must not block match-only or Elo-rated workflows.

## Shot xG And Team Event Features

Expected paths:

- `data/interim/shots_with_xg.csv`
- `data/processed/team_event_features.csv`

`shots_with_xg` contains shot event identifiers plus:

- `xg`
- `distance_to_goal`
- `shot_angle`
- `is_goal`

`team_event_features` contains leakage-safe rolling/as-of rows:

- `date`
- `team`
- `event_matches`
- `xg_for_per90`
- `xg_against_per90`
- `shots_for_per90`
- `shots_against_per90`
- `goals_for_per90`
- `goals_against_per90`
- `xg_diff_per90`
- `avg_seconds_to_shot`
- `avg_seconds_to_goal`
- `directness_score`
- `event_source_coverage_score`

Rules:

- Build with `python scripts/build_xg_features.py --events data/interim/events_canonical.csv --shots-output data/interim/shots_with_xg.csv --team-output data/processed/team_event_features.csv --window-matches 5 --end-date 2026-06-10`.
- Team-event features use prior matches only for each team row.
- Use `--end-date 2026-06-10` for clean pre-tournament features.
- Merge with `python scripts/merge_event_features.py --matches data/processed/match_features_rated.csv --team-event-features data/processed/team_event_features.csv --output data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_rated.csv --fixture-output data/processed/fixture_prediction_input_event_enriched.csv --fixture-as-of-date 2026-06-10`.
- Event/xG covariates are optional Bayesian model inputs; missing columns preserve existing model behavior.

## Optional Team And Host Context

Configured in `configs/data_sources.yaml` under `team_context`.

Expected team context columns:

- `team`
- `confederation`
- optional source-specific context columns

Expected host context columns:

- `venue`
- `country`
- optional source-specific venue or host columns

Rules:

- Missing context tables should not break feature generation.
- Present context tables should join deterministically by canonical team name or venue.

## Sprint 2 And Sprint 3 Modeling Tables

Sprint 2 adds modeling-ready tables while keeping `canonical_matches` as the source-normalized base artifact. Sprint 3 adds an optional static Bayesian posterior draw artifact without changing the default lightweight install.
Sprint 4 adds optional dynamic Bayesian time-period state modeling.

### `international_results`

Purpose: free historical international match results used to build real report-mode match features.

Expected raw path:

- `data/raw/international_results/results.csv`

Supported input columns:

- `date`: match date, parseable by pandas.
- `home_team`: home team name.
- `away_team`: away team name.
- `home_score`: home-team goals.
- `away_score`: away-team goals.
- `tournament`: optional competition/tournament name; mapped to `competition`.
- `city`: optional city text.
- `country`: optional country text.
- `venue`: optional venue text; takes priority over city/country when present.
- `neutral`: optional boolean-like neutral-site flag.
- `source_match_id`: optional source-system row identifier.

Normalization rules:

- `home_team` maps to `team_a`; `away_team` maps to `team_b`.
- `home_score` maps to `goals_a`; `away_score` maps to `goals_b`.
- `tournament` maps to `competition`; missing tournament falls back to `International`.
- `neutral` maps to `neutral_site`; if the column is missing, `neutral_site` defaults to `false`.
- Rows with missing dates, teams, or scores are dropped before canonical schema validation.
- Common aliases such as `USA`, `Korea Republic`, `IR Iran`, `TÃ¼rkiye`, `CÃ´te d'Ivoire`, and `DR Congo` are normalized to project-style team names.
- Default command filters to the past 10 years from `2016-01-01`; use `--include-all-history` to keep every row.
- Build with `python scripts/ingest_international_results.py --input data/raw/international_results/results.csv --output data/interim/matches_canonical.csv --start-date 2016-01-01`.

### `canonical_matches`

Purpose: one row per match after source normalization and schema validation.

Expected path:

- `data/interim/matches_canonical.csv`

Expected columns:

- `match_id`: stable internal match identifier.
- `date`: match date.
- `competition`: competition or tournament name.
- `tournament`: source tournament name; usually same as `competition` for international results.
- `city`: optional city text from the raw source.
- `country`: optional country text from the raw source.
- `stage`: optional stage or round label.
- `team_a`: canonical first team.
- `team_b`: canonical second team.
- `goals_a`: non-negative integer or missing for future fixtures.
- `goals_b`: non-negative integer or missing for future fixtures.
- `neutral_site`: boolean context flag.
- `venue`: optional venue or stadium name.
- `source`: optional loader/source identifier.
- `source_match_id`: optional source-system match identifier.

### `world_cup_matches`

Purpose: normalized past completed FIFA World Cup fixture/result context from local OpenFootball snapshots.

Expected path:

- `data/interim/world_cup_matches.csv`

Expected columns:

- `tournament_year`: World Cup year.
- `date`: match date.
- `stage`: group, round of 16, quarter-final, semi-final, third-place, final, or source stage label.
- `group`: group label for group-stage matches, otherwise missing.
- `team_a`: canonical first team.
- `team_b`: canonical second team.
- `goals_a`: team A goals.
- `goals_b`: team B goals.
- `neutral_site`: boolean context flag, defaulting to `true`.
- `source`: loader/source identifier.
- `source_match_id`: deterministic source match identifier.

Rules:

- The target completed tournaments are 1986, 1990, 1994, 1998, 2002, 2006, 2010, 2014, 2018, and 2022.
- The ingester reads local files only and does not download data.
- A normalized fallback CSV at `data/raw/openfootball_worldcup/world_cup_matches_raw.csv` is supported for reproducible tests and manual snapshots.

### `team_match_long`

Purpose: one row per team per match for team-state feature construction.

Expected path:

- `data/interim/team_match_long.csv`

Expected columns:

- `match_id`: stable internal match identifier.
- `date`: match date.
- `competition`: competition or tournament name.
- `stage`: optional stage or round label.
- `team`: canonical team for this row.
- `opponent`: canonical opponent.
- `is_team_a`: boolean side indicator.
- `goals_for`: team goals or missing for future fixtures.
- `goals_against`: opponent goals or missing for future fixtures.
- `result`: `win`, `draw`, `loss`, or missing for future fixtures.
- `neutral_site`: boolean context flag.
- `venue`: optional venue or stadium name.
- `source`: optional loader/source identifier.
- `source_match_id`: optional source-system match identifier.
- `match_weight`: numeric training weight, defaulting to `1.0`.

Rules:

- Each canonical match must produce exactly two long rows.
- Future fixtures may omit both score columns.
- Partial scores are invalid.
- Current-match goals must not be used to create pre-match state features for that same match.

### `match_features`

Purpose: one row per historical match for model training and evaluation.

Expected path:

- `data/processed/match_features.csv`

Expected columns:

- `match_id`: stable internal match identifier.
- `date`: match date.
- `competition`: competition or tournament name.
- `team_a`: canonical first team.
- `team_b`: canonical second team.
- `goals_a`: target goals for team A.
- `goals_b`: target goals for team B.
- `neutral_site`: boolean context flag when available.
- `venue`: optional venue.
- `stage`: optional stage.
- `rolling_goals_for_a`: leakage-safe team A rolling goals for.
- `rolling_goals_for_b`: leakage-safe team B rolling goals for.
- `rolling_goals_against_a`: leakage-safe team A rolling goals against.
- `rolling_goals_against_b`: leakage-safe team B rolling goals against.
- `goal_diff_a_minus_b`: observed goal-difference target diagnostic.
- `rolling_form_diff`: rolling goals-for difference.

Sprint 2 planned columns:

- `rating_a`
- `rating_b`
- `rating_diff`
- `opp_adjusted_attack_a`
- `opp_adjusted_attack_b`
- `opp_adjusted_defense_a`
- `opp_adjusted_defense_b`
- `xg_diff_a_minus_b`
- `shot_volume_diff_a_minus_b`
- `tempo_diff_a_minus_b`
- `event_coverage_diff_a_minus_b`
- `recency_weight`
- `match_weight`
- `time_period`: optional monthly period label used by dynamic Bayesian models.
- `time_period_index`: optional chronological period index used by dynamic Bayesian models.

### `team_state_features`

Purpose: latest per-team features as of a prediction cutoff date.

Expected path:

- `data/processed/team_state_features.csv`

Expected columns:

- `as_of_date`: feature cutoff date.
- `team`: canonical team.
- `matches_played_window`: number of prior matches used.
- `rolling_goals_for`: prior rolling goals for.
- `rolling_goals_against`: prior rolling goals against.
- `opp_adjusted_attack`: opponent-adjusted attack proxy.
- `opp_adjusted_defense`: opponent-adjusted defense proxy.
- `rating`: optional latest rating as of the cutoff.
- `rating_rank`: optional latest ranking as of the cutoff.

### `player_squads`

Purpose: optional current squad lists for player-enriched features.

Expected path:

- `data/interim/player_squads.csv` or curated raw `data/raw/squads/worldcup_2026_squads.csv`

Required columns:

- `as_of_date`
- `team`
- `player_name`
- `position`
- `club`
- `league`
- `source`

Optional columns:

- `tournament_year`
- `date_of_birth`
- `age`
- `player_id`
- `fifa_id`
- `fbref_id`
- `understat_id`
- `sportmonks_id`
- `football_data_id`
- `footystats_id`
- `wikidata_id`

### `player_season_stats`

Purpose: optional player club-season production and xG/xA fields where available.

Expected path:

- `data/interim/player_season_stats.csv`

Required columns:

- `player_name`
- `season`
- `club`
- `league`
- `competition`
- `minutes`
- `goals`
- `assists`
- `source`

Optional columns:

- `player_id`
- `shots`
- `shots_on_target`
- `xg`
- `np_xg`
- `xa`
- `key_passes`
- `xg_chain`
- `xg_buildup`
- `progressive_passes`
- `progressive_carries`
- `tackles`
- `interceptions`
- `ucl_minutes`
- `uel_minutes`
- `provider_stat_namespace`

### `player_international_stats`

Purpose: optional player international participation aggregates.

Expected path:

- `data/interim/player_international_stats.csv`

Required columns:

- `player_name`
- `team`
- `competition`
- `tournament_year`
- `matches`
- `starts`
- `minutes`
- `goals`
- `assists`
- `source`

Optional columns:

- `xg`
- `xa`
- `cards`
- `penalties`
- `provider_stat_namespace`

### `player_feature_aggregates`

Purpose: optional team-level features derived from local player/squad/stat files.

Expected path:

- `data/processed/player_feature_aggregates.csv`

Required columns:

- `team`
- `as_of_date`
- `squad_size`
- `avg_player_minutes_last_5_seasons`
- `total_goals_last_5_seasons`
- `total_assists_last_5_seasons`
- `missing_player_stats_rate`
- `source_coverage_score`

Optional columns:

- `total_xg_last_5_seasons`
- `total_np_xg_last_5_seasons`
- `total_xa_last_5_seasons`
- `ucl_minutes_last_5_seasons`
- `uel_minutes_last_5_seasons`
- `top5_league_minutes_last_5_seasons`
- `avg_player_age`
- `club_league_strength_index`
- `provider_mix`

### `data_coverage_report`

Purpose: explicit missing-data report for match history, fixture-team coverage, and optional player features.

Expected path:

- `data/processed/data_coverage_report.csv`

Required columns:

- `entity_type`
- `entity_name`
- `source`
- `expected_fields`
- `present_fields`
- `missing_fields`
- `coverage_score`
- `blocking_for_report`
- `notes`

Rules:

- Player data is optional and must not silently enter models when coverage is weak.
- Template/example player rows are invalid as final inputs.
- Match-only final predictions remain valid when player data is absent, subject to match-history coverage.

### `fixture_prediction_input`

Purpose: future fixtures with context and feature columns ready for model prediction.

Expected path:

- `data/processed/fixture_prediction_input.csv`

Template path:

- `data/templates/fixture_prediction_input_template.csv`

Expected columns:

- `fixture_id`: stable fixture identifier.
- `match_no`: optional FIFA match number.
- `date`: fixture date if known.
- `stage`: tournament stage.
- `group`: group label for group-stage fixtures.
- `team_a`: team or seed slot.
- `team_b`: team or seed slot.
- `neutral_site`: boolean context flag.
- `venue`: optional venue.
- Team-state and rating feature columns needed by the selected model.

Final/report rules:

- Report mode requires a real `data/processed/fixture_prediction_input.csv`.
- Placeholder/template rows are only for smoke testing and must not be used for final claims.
- Group-stage rows must include non-missing `group`.
- Missing `fixture_id` can be generated deterministically when enough fixture fields are present.
- Missing `neutral_site` can default to `true`.
- Validate report inputs with `python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml`.

### `match_features_minimum_template`

Purpose: a minimal column guide for externally prepared match features.

Template path:

- `data/templates/match_features_minimum_template.csv`

Minimum required columns:

- `date`
- `team_a`
- `team_b`
- `goals_a`
- `goals_b`
- `neutral_site`

Supported optional model columns:

- `rating_diff`
- `rolling_goals_for_a`
- `rolling_goals_for_b`
- `rolling_goals_against_a`
- `rolling_goals_against_b`
- `opp_adjusted_attack_a`
- `opp_adjusted_attack_b`
- `opp_adjusted_defense_a`
- `opp_adjusted_defense_b`

### `model_predictions`

Purpose: model outputs independent of tournament simulation.

Expected path:

- `data/processed/model_predictions.csv`

Expected columns:

- `prediction_id`: stable prediction row identifier.
- `model_name`: model family/name.
- `model_version`: explicit model version label.
- `fixture_id`: fixture being predicted.
- `team_a`: first team.
- `team_b`: second team.
- `lambda_a`: expected goals for team A.
- `lambda_b`: expected goals for team B.
- `p_team_a_win`: 90-minute team A win probability.
- `p_draw`: 90-minute draw probability.
- `p_team_b_win`: 90-minute team B win probability.
- `draw_id`: optional posterior draw index for future Bayesian models.
- `created_at_utc`: prediction creation timestamp.

### `bayesian_static_posterior_draws`

Purpose: posterior expected-goal draws from the optional Sprint 3 static Bayesian model.

Expected path:

- `data/processed/bayesian_static_posterior_draws.csv`

Required columns:

- `fixture_id`: stable fixture identifier.
- `draw_id`: posterior draw index.
- `lambda_a`: posterior draw for expected goals for team A.
- `lambda_b`: posterior draw for expected goals for team B.

Rules:

- `lambda_a` and `lambda_b` must be positive.
- Draw tables should validate with `wc26.simulation.posterior.validate_posterior_score_rate_draws`.
- Missing fixture IDs should be generated deterministically before writing draws.
- This artifact is optional and requires Bayesian dependencies from `requirements-bayes.txt`.

### `bayesian_dynamic_posterior_draws`

Purpose: posterior expected-goal draws from the optional Sprint 4 dynamic Bayesian model.

Expected path:

- `data/processed/bayesian_dynamic_posterior_draws.csv`

Required columns:

- `fixture_id`: stable fixture identifier.
- `draw_id`: posterior draw index.
- `lambda_a`: posterior draw for expected goals for team A.
- `lambda_b`: posterior draw for expected goals for team B.

Rules:

- Uses the latest fitted time period unless fixture context provides `time_period`, `time_period_index`, `as_of_date`, or `date`.
- The same validation rules as static posterior draws apply.

### `simulation_outputs`

Purpose: normalized tournament simulation artifacts.

Expected paths:

- `data/processed/simulation_stage_rates.csv`
- `data/processed/simulation_champion_rates.csv`
- `data/processed/simulation_diagnostics.csv`
- `data/processed/bayesian_static_stage_rates.csv`
- `data/processed/bayesian_static_champion_rates.csv`
- `data/processed/bayesian_static_simulation_diagnostics.csv`
- `data/processed/bayesian_dynamic_stage_rates.csv`
- `data/processed/bayesian_dynamic_champion_rates.csv`
- `data/processed/bayesian_dynamic_simulation_diagnostics.csv`

Expected stage-rate columns:

- `team`
- `qualify_rate`
- `reach_round_of_16_rate`
- `reach_quarter_final_rate`
- `reach_semi_final_rate`
- `reach_final_rate`
- `champion_rate`

Expected diagnostics:

- Champion probabilities should sum to `1.0` for full tournament simulations.
- Later-stage probabilities should not exceed earlier-stage probabilities.
- Reproducibility checks should pass for fixed random seeds.

### `final_pipeline_outputs`

Purpose: Sprint 5 report-ready comparison and simulation artifacts.

Expected paths:

- `data/processed/final_model_comparison_metrics.csv`
- `data/processed/final_model_comparison_predictions.csv`
- `data/processed/final_fixture_predictions.csv`
- `data/processed/final_stage_rates.csv`
- `data/processed/final_champion_rates.csv`
- `data/processed/final_simulation_diagnostics.csv`
- `reports/tables/*.csv`
- `reports/figures/*.png`

Rules:

- Final comparison metrics must include `model_name`, `model_variant`, `log_loss`, and `brier_score`.
- Final prediction tables must include valid three-way outcome probabilities.
- Final stage/champion outputs follow the same simulation output schema above.
- Placeholder fixtures are allowed only for smoke runs and must be disclosed in diagnostics.
