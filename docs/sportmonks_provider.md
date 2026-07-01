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
python scripts\merge_sportmonks_features.py --rolling-features data\processed\sportmonks_team_rolling_features.csv --fixture-input data\processed\fixture_prediction_input.csv --output data\processed\fixture_prediction_input_sportmonks_enriched.csv --as-of-date 2026-06-10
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

## Feature-Building Rules

`scripts/build_sportmonks_team_match_features.py` builds one row per fixture-team from normalized Sportmonks CSVs. Goals are only populated when safe mapped statistic names are present in `sportmonks_fixture_statistics.csv`; the script does not invent scores or xG.

`scripts/build_sportmonks_rolling_features.py` uses only strictly earlier matches for each team row. The `--as-of-date` cutoff filters the source rows before output is written, so future fixtures are not included in pre-match features.

`scripts/merge_sportmonks_features.py` uses exact team-name matching only and fills missing Sportmonks coverage with `0`. It writes a separate enriched fixture file for later experiments.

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
