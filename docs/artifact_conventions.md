# Data Artifact Conventions

Sprint 1 scripts write small, inspectable CSV artifacts with JSON metadata sidecars.

## Naming

- Canonical interim matches: `data/interim/matches_canonical.csv`
- Processed match features: `data/processed/match_features.csv`
- Simulation stage rates: `data/processed/qualification_rates.csv`
- Simulation champion rates: `<stage-rates-stem>_champion_rates.csv`
- Simulation diagnostics: returned by `simulate_tournament()["diagnostics"]`; persist as JSON in future scripts if needed.
- Metadata sidecars: `<artifact>.metadata.json`

## Overwrite Behavior

Scripts overwrite outputs by default so the quickstart remains runnable out of the box. Each relevant config has:

```yaml
artifacts:
  overwrite: true
```

Set `overwrite: false` to fail fast instead of replacing an existing artifact or metadata sidecar.

## Minimal Metadata

Every script-written CSV artifact should include a sidecar with:

- `artifact_type`
- project-relative `path`
- `format`
- `rows`
- `columns`
- `created_at_utc`
- `overwrite`
- `source_paths`
- `config_path`
- `params`

Use `wc26.utils.artifacts.write_csv_artifact` for new script outputs.

## Sprint 2 Simulation Output Columns

Stage-rate tables should include:

- `team`
- `qualify_rate`
- `reach_round_of_16_rate`
- `reach_quarter_final_rate`
- `reach_semi_final_rate`
- `reach_final_rate`
- `champion_rate`

Champion-rate tables should include:

- `team`
- `champion_rate`

Use `wc26.simulation.outputs.validate_stage_rates` and `validate_champion_rates` before publishing new simulation artifacts.
