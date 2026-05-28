# Data Contracts

Sprint 1 supports deterministic loaders that emit the canonical match schema in `src/wc26/schemas/match.py`.

## Canonical Match Schema

Required fields:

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
