# Event And xG Layer

## Purpose

The event layer is optional. It turns local event files into shot/xG and tempo covariates that can enter the Bayesian attack/defense model. Match-only and Elo-rated workflows remain valid when event data is absent.

## Canonical Input

Use `data/interim/events_canonical.csv` with provider-neutral columns documented in `docs/data_contracts.md`.

Coordinate convention:

- pitch size: 120 by 80
- attacking direction: left-to-right
- goal center: `(120, 40)`

## xG Formula

`src/wc26/features/xg.py` uses a transparent logistic model:

- distance to goal lowers xG
- wider shot angle raises xG
- headers and direct free kicks lower xG
- penalties are fixed at `0.76`

This is a simple project-local baseline for covariates, not a calibrated production xG model. A fitted logistic model can be added later if enough labeled shot data exists.

## Workflow

```bash
python scripts/validate_event_data.py --events data/interim/events_canonical.csv --coverage-output data/processed/event_coverage_report.csv
python scripts/build_xg_features.py --events data/interim/events_canonical.csv --shots-output data/interim/shots_with_xg.csv --team-output data/processed/team_event_features.csv --window-matches 5 --end-date 2026-06-10
python scripts/merge_event_features.py --matches data/processed/match_features_rated.csv --team-event-features data/processed/team_event_features.csv --output data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_rated.csv --fixture-output data/processed/fixture_prediction_input_event_enriched.csv --fixture-as-of-date 2026-06-10
```

## Bayesian Use

`DynamicBayesianTeamModel` uses these optional columns when present:

- `rating_diff`
- `xg_diff_a_minus_b`
- `shot_volume_diff_a_minus_b`
- `tempo_diff_a_minus_b`
- `event_coverage_diff_a_minus_b`

Covariates are standardized internally and receive weakly informative normal priors. Missing event columns preserve current behavior.

## Sources

- StatsBomb Open Data can be used as a free test/example source if files are downloaded separately and stored locally.
- `scripts/ingest_statsbomb_open_data.py` converts local StatsBomb event JSON files only. It does not download data.
- `socceraction` and `kloppy` are suitable future parser libraries for StatsBomb, Wyscout, Opta, and related event formats.
- SportRadar or other paid/proprietary feeds should be added only as local exported files when the user has legal access.

Do not commit raw event data. Keep raw provider files in ignored local data directories.
