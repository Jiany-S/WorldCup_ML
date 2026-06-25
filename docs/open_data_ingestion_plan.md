# Open Data Ingestion Plan

## Required Sources

Required team-level data is local-file based:

- `martj42/international_results`: menâ€™s international match results in `data/raw/international_results/`.
- `openfootball/worldcup`: completed World Cup context in `data/raw/openfootball_worldcup/`.
- Curated 2026 fixtures: `data/processed/fixture_prediction_input.csv`.
- Optional/recommended team ratings: local `data/raw/team_ratings.csv` from the internal Elo builder or generic `elo`, `fifa`, or `manual` sources.

The final prediction can run match-only when optional player data is absent. Match-only quality still depends on historical coverage for all 2026 teams.

## Optional Player Sources

Player data is optional because free coverage is uneven:

- FBref via `soccerdata`: player season stats, match stats, lineups, schedules, and events where available.
- Understat via `soccerdata`: xG, non-penalty xG, xA, shots, key passes, xGChain, and xGBuildup, mostly for top European leagues.
- Sportmonks: optional API source for squads, players, clubs, statistics, and xG only if the user has the paid add-on.
- football-data.org: optional API source for competitions, teams, matches, and accessible person-match participation.
- FootyStats: secondary broad-coverage adapter only after exact fields are verified.

StatsBomb Open Data is useful for event modeling experiments, but it is not the main current player-stat source because open-data coverage is competition-specific and not complete for current World Cup squads.

## Raw Locations

- `data/raw/international_results/results.csv`
- `data/raw/international_results/shootouts.csv`
- `data/raw/international_results/goalscorers.csv`
- `data/raw/openfootball_worldcup/world_cup_matches_raw.csv`
- `data/raw/team_ratings.csv`
- `data/raw/statsbomb_events/`
- `data/raw/squads/worldcup_2026_squads.csv`
- `data/raw/player_aliases.csv`
- `data/raw/soccerdata/fbref/`
- `data/raw/soccerdata/understat/`
- `data/raw/sportmonks/`
- `data/raw/football_data_org/`
- `data/raw/footystats/`

## Processed Locations

- `data/interim/matches_canonical.csv`
- `data/interim/world_cup_matches.csv`
- `data/interim/team_ratings_canonical.csv`
- `data/interim/events_canonical.csv`
- `data/interim/shots_with_xg.csv`
- `data/interim/player_squads.csv`
- `data/interim/player_season_stats.csv`
- `data/interim/player_international_stats.csv`
- `data/processed/match_features.csv`
- `data/processed/match_features_rated.csv`
- `data/processed/team_event_features.csv`
- `data/processed/match_features_event_enriched.csv`
- `data/processed/fixture_prediction_input_event_enriched.csv`
- `data/processed/player_feature_aggregates.csv`
- `data/processed/match_features_player_enriched.csv`
- `data/processed/data_coverage_report.csv`

## Required Team-Level Workflow

```bash
python scripts/ingest_international_results.py --input data/raw/international_results/results.csv --output data/interim/matches_canonical.csv --start-date 2016-01-01 --end-date 2026-06-10
python scripts/ingest_openfootball_worldcups.py --raw-dir data/raw/openfootball_worldcup --output data/interim/world_cup_matches.csv --allow-missing
python scripts/build_features.py --input data/interim/matches_canonical.csv --output data/processed/match_features.csv
python scripts/summarize_data_coverage.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv --pre-tournament-cutoff 2026-06-10
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
```

Use `2026-06-10` as the recommended pre-tournament cutoff. If `match_features.csv` includes 2026 World Cup rows and the goal is pre-tournament prediction, the run is leaky. Live or in-tournament prediction should use a different fixture file with only remaining fixtures.

## Optional Team-Rating Workflow

```bash
python scripts/build_team_elo_ratings.py --matches data/raw/international_results/results.csv --output data/raw/team_ratings.csv --end-date 2026-06-10 --output-start-date 2016-01-01
python scripts/ingest_team_ratings.py --input data/raw/team_ratings.csv --output data/interim/team_ratings_canonical.csv
python scripts/merge_team_ratings.py --matches data/processed/match_features.csv --ratings data/interim/team_ratings_canonical.csv --output data/processed/match_features_rated.csv --fixture-output data/processed/fixture_prediction_input_rated.csv --fixture-as-of-date 2026-06-10
python scripts/summarize_data_coverage.py --matches data/processed/match_features_rated.csv --fixtures data/processed/fixture_prediction_input_rated.csv --ratings data/interim/team_ratings_canonical.csv --pre-tournament-cutoff 2026-06-10
```

Ratings are local covariates, not betting odds. The internal Elo builder is reproducible from local match results and is not an exact external Elo clone. Missing fixture-team ratings are reported in `data_coverage_report.csv`; they do not break the match-only pipeline.

## Optional Event/xG Workflow

Event data is optional and must be supplied as local files. StatsBomb Open Data is the recommended free test source, but `scripts/ingest_statsbomb_open_data.py` only converts local JSON files and never downloads data automatically. `socceraction` and `kloppy` are good future parser options for StatsBomb, Wyscout, Opta, and related formats. Paid providers such as SportRadar should be used only from legally accessible local exports.

```bash
python scripts/ingest_statsbomb_open_data.py --input data/raw/statsbomb_open/events --output data/interim/events_canonical.csv --match-metadata data/raw/statsbomb_matches.csv
python scripts/validate_event_data.py --events data/interim/events_canonical.csv --coverage-output data/processed/event_coverage_report.csv
python scripts/build_xg_features.py --events data/interim/events_canonical.csv --shots-output data/interim/shots_with_xg.csv --team-output data/processed/team_event_features.csv --window-matches 5 --end-date 2026-06-10
python scripts/merge_event_features.py --matches data/processed/match_features_rated.csv --team-event-features data/processed/team_event_features.csv --output data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_rated.csv --fixture-output data/processed/fixture_prediction_input_event_enriched.csv --fixture-as-of-date 2026-06-10
python scripts/summarize_data_coverage.py --matches data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_event_enriched.csv --ratings data/interim/team_ratings_canonical.csv --pre-tournament-cutoff 2026-06-10
python scripts/validate_final_inputs.py --config configs/final_pipeline_report_event.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_event.yaml
```

Event features are rolling/as-of covariates for Bayesian models. Missing event data must not block match-only or Elo-rated predictions. Review event coverage before making claims; StatsBomb Open Data is useful for tests but may not cover all 2026 teams/qualifiers.

## Optional Player-Enrichment Workflow

```bash
pip install -r requirements-player.txt
python scripts/validate_player_data.py --squads data/raw/squads/worldcup_2026_squads.csv --season-stats data/interim/player_season_stats.csv --international-stats data/interim/player_international_stats.csv --coverage-output data/processed/data_coverage_report.csv
python scripts/build_player_feature_aggregates.py --squads data/raw/squads/worldcup_2026_squads.csv --season-stats data/interim/player_season_stats.csv --international-stats data/interim/player_international_stats.csv --output data/processed/player_feature_aggregates.csv --coverage-output data/processed/data_coverage_report.csv
python scripts/merge_player_features.py --matches data/processed/match_features.csv --player-aggregates data/processed/player_feature_aggregates.csv --output data/processed/match_features_player_enriched.csv
```

Use player-enriched predictions only if coverage reports show acceptable squad and stat coverage. Missing xG/xA or UCL/UEL fields must be visible in `data_coverage_report.csv`; they must not silently enter the model.
