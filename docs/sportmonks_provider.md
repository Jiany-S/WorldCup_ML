# Sportmonks Provider

Sportmonks is an optional provider layer for accessible Football API v3 data. It is not required for the rated World Cup pipeline, and it is not plugged into `dynamic_v1` yet.

## Token Setup

Set the API token locally. Do not commit `.env` or tokens.

```powershell
$env:SPORTMONKS_API_TOKEN="your-token"
```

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

API usage is logged locally to:

- `data/processed/sportmonks_api_usage_log.csv`

Raw JSON responses are only persisted when `--raw-output-dir` is provided:

```powershell
python scripts/ingest_sportmonks.py --config configs/providers/sportmonks.yaml --season-id 12345 --raw-output-dir data/raw/sportmonks
```

Use `--no-raw` to force no raw persistence.

## Validation

Validate normalized tables with:

```powershell
python scripts/validate_sportmonks_data.py --input-dir data/interim --coverage-output data/processed/sportmonks_provider_coverage.csv
```

Validation checks required columns, impossible duplicates, xG source/coverage fields, and forbids odds or betting columns. Missing xG or pressure is allowed and reported as zero coverage.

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
