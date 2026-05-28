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

## Sprint 2 Modeling Tables

Sprint 2 adds modeling-ready tables while keeping `canonical_matches` as the source-normalized base artifact.

### `canonical_matches`

Purpose: one row per match after source normalization and schema validation.

Expected path:

- `data/interim/matches_canonical.csv`

Expected columns:

- `match_id`: stable internal match identifier.
- `date`: match date.
- `competition`: competition or tournament name.
- `stage`: optional stage or round label.
- `team_a`: canonical first team.
- `team_b`: canonical second team.
- `goals_a`: non-negative integer or missing for future fixtures.
- `goals_b`: non-negative integer or missing for future fixtures.
- `neutral_site`: boolean context flag.
- `venue`: optional venue or stadium name.
- `source`: optional loader/source identifier.
- `source_match_id`: optional source-system match identifier.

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
- `recency_weight`
- `match_weight`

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

### `fixture_prediction_input`

Purpose: future fixtures with context and feature columns ready for model prediction.

Expected path:

- `data/processed/fixture_prediction_input.csv`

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

### `simulation_outputs`

Purpose: normalized tournament simulation artifacts.

Expected paths:

- `data/processed/simulation_stage_rates.csv`
- `data/processed/simulation_champion_rates.csv`
- `data/processed/simulation_diagnostics.csv`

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
