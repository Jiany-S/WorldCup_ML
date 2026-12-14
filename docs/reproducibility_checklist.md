# Reproducibility Checklist

## Environment

1. Use Python 3.11 for the core reference run. Use a separate Python 3.12 environment for PyMC 6.
2. Install default dependencies:
   ```bash
   python -m pip install -c constraints-core.txt -r requirements.txt -e .
   ```
3. Optional Bayesian runs:
   ```bash
   pip install -r requirements-bayes.txt
   ```
4. Optional report figures:
   ```bash
   pip install -r requirements-report.txt
   ```

## Isolated runs

Run these commands from the repository root. The smoke test reads ten synthetic matches
and six fixtures in `data/smoke/` and writes only under `runs/smoke/`.

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
python -m pytest tests -q -rs
python scripts/prepare_research.py
python scripts/prepare_targets.py
python scripts/benchmark_regulation.py
python scripts/report_figures.py --check
```

The [report](https://jiany-s.github.io/WorldCup_ML/) compares the same 530 fixtures
per model. The last command checks five charts against the benchmark's hashed CSVs.
The benchmark stops if the frozen label or predictor files change. Investigate
the input vintage and coverage before replacing any hashes. To reproduce the
separate tournament study, run `python scripts/tournament_study.py` after the
target step. The commands above keep generated tables under `runs/`.

The research build covers 2016-01-01 through 2026-06-10 inclusive. Compare
`runs/research/inputs.json` against 9,952 match IDs, 19,899 rating snapshots,
72 future fixtures and 205 matches missing a prior pair. Do not discard those rows.
Calendar-day Elo updates first enter history the next day. Teams with no form history
receive the prior-day cumulative mean, using one goal per side if there is no earlier data.
The June 10 fixture cutoff is inclusive for future fixtures.

For a raw-to-report diagnostic, run `python scripts/prepare_research.py --rebuild-elo --report`.
The Elo warm-up uses all earlier scored games and keeps the tracked CSV intact. This
command replaces previous files in `runs/research/`. It uses the fast regularized Poisson
config and retains its evaluation limitations. The generated config uses local absolute
paths. Regenerate it after moving the checkout. Keep runs private.

## Legacy commands

The remaining historical instructions share intermediate filenames and can overwrite
archived reports. Use a disposable copy. The smoke command above needs no preparation.

1. To inspect the historical sample importer separately, run
   ```bash
   python scripts/ingest_sample.py --output runs/smoke/sample.csv
   ```
2. For report-mode predictions, place `martj42/international_results` `results.csv` at `data/raw/international_results/results.csv` and ingest it:
   ```bash
   python scripts/ingest_international_results.py --input data/raw/international_results/results.csv --output data/interim/matches_canonical.csv --start-date 2016-01-01 --end-date 2026-06-10
   ```
3. Optionally prepare completed World Cup context from local OpenFootball snapshots:
   ```bash
   python scripts/ingest_openfootball_worldcups.py --raw-dir data/raw/openfootball_worldcup --output data/interim/world_cup_matches.csv --allow-missing
   ```
4. Build processed features:
   ```bash
   python scripts/build_features.py --input data/interim/matches_canonical.csv --output data/processed/match_features.csv
   ```
5. Summarize historical coverage of 2026 fixture teams:
   ```bash
   python scripts/summarize_data_coverage.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv --pre-tournament-cutoff 2026-06-10
   ```
6. Optionally build, ingest, and merge local team ratings:
   ```bash
   python scripts/build_team_elo_ratings.py --matches data/raw/international_results/results.csv --output data/raw/team_ratings.csv --end-date 2026-06-10 --output-start-date 2016-01-01
   python scripts/ingest_team_ratings.py --input data/raw/team_ratings.csv --output data/interim/team_ratings_canonical.csv
   python scripts/merge_team_ratings.py --matches data/processed/match_features.csv --ratings data/interim/team_ratings_canonical.csv --output data/processed/match_features_rated.csv --fixture-output data/processed/fixture_prediction_input_rated.csv --fixture-as-of-date 2026-06-10
   python scripts/summarize_data_coverage.py --matches data/processed/match_features_rated.csv --fixtures data/processed/fixture_prediction_input_rated.csv --ratings data/interim/team_ratings_canonical.csv --pre-tournament-cutoff 2026-06-10
   ```
7. Optionally build and merge local event/xG features:
   ```bash
   python scripts/ingest_statsbomb_open_data.py --input data/raw/statsbomb_open/events --output data/interim/events_canonical.csv --match-metadata data/raw/statsbomb_matches.csv
   python scripts/validate_event_data.py --events data/interim/events_canonical.csv --coverage-output data/processed/event_coverage_report.csv
   python scripts/build_xg_features.py --events data/interim/events_canonical.csv --shots-output data/interim/shots_with_xg.csv --team-output data/processed/team_event_features.csv --window-matches 5 --end-date 2026-06-10
   python scripts/merge_event_features.py --matches data/processed/match_features_rated.csv --team-event-features data/processed/team_event_features.csv --output data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_rated.csv --fixture-output data/processed/fixture_prediction_input_event_enriched.csv --fixture-as-of-date 2026-06-10
   python scripts/summarize_data_coverage.py --matches data/processed/match_features_event_enriched.csv --fixtures data/processed/fixture_prediction_input_event_enriched.csv --ratings data/interim/team_ratings_canonical.csv --pre-tournament-cutoff 2026-06-10
   python scripts/validate_final_inputs.py --config configs/final_pipeline_report_event.yaml
   ```
8. Provide `data/processed/fixture_prediction_input.csv` for real final outputs. The curated fixture CSV is static project data; knockout fixtures are generated by the simulator.
9. Use placeholder fixtures and sample match data only for smoke testing. `configs/final_pipeline_report.yaml` disables placeholder fallback.
10. Use templates only as column guides:
   - `data/templates/fixture_prediction_input_template.csv`
   - `data/templates/match_features_minimum_template.csv`
   - `data/templates/worldcup_2026_squads_template.csv`
   - `data/templates/player_season_stats_template.csv`
   - `data/templates/player_international_stats_template.csv`
   - `data/templates/player_aliases_template.csv`
11. Validate final inputs before report mode:
   ```bash
   python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
   ```

## Testing

Run the default lightweight suite:

```bash
pytest -q
```

Run optional Bayesian smoke tests after installing optional dependencies:

```bash
pytest -q tests/test_bayesian_static_optional.py tests/test_bayesian_dynamic_optional.py tests/test_posterior_simulation.py
```

## Final Pipeline

Smoke-safe run:

```bash
pip install -r requirements.txt
pip install -e .
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
```

Smoke mode has plots disabled and Bayesian variants disabled. It can run with only `requirements.txt`.

Report run:

```bash
pip install -r requirements.txt
pip install -r requirements-report.txt
pip install -r requirements-bayes.txt
pip install -e .
python scripts/ingest_international_results.py --input data/raw/international_results/results.csv --output data/interim/matches_canonical.csv --start-date 2016-01-01 --end-date 2026-06-10
python scripts/ingest_openfootball_worldcups.py --raw-dir data/raw/openfootball_worldcup --output data/interim/world_cup_matches.csv --allow-missing
python scripts/build_features.py --input data/interim/matches_canonical.csv --output data/processed/match_features.csv
python scripts/build_team_elo_ratings.py --matches data/raw/international_results/results.csv --output data/raw/team_ratings.csv --end-date 2026-06-10 --output-start-date 2016-01-01
python scripts/ingest_team_ratings.py --input data/raw/team_ratings.csv --output data/interim/team_ratings_canonical.csv
python scripts/merge_team_ratings.py --matches data/processed/match_features.csv --ratings data/interim/team_ratings_canonical.csv --output data/processed/match_features_rated.csv --fixture-output data/processed/fixture_prediction_input_rated.csv --fixture-as-of-date 2026-06-10
python scripts/summarize_data_coverage.py --matches data/processed/match_features.csv --fixtures data/processed/fixture_prediction_input.csv --pre-tournament-cutoff 2026-06-10
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report.yaml
```

Report mode requires real fixture inputs, real historical match features, and Bayesian dependencies. Dynamic Bayesian report settings are in `configs/bayesian_dynamic_report.yaml`; increase draws/tune/chains/n_sims if runtime allows. Do not use tiny smoke settings or missing-coverage historical data for final claims.

If `match_features.csv` includes rows after `2026-06-10`, it is not a clean pre-tournament prediction run. For live or in-tournament predictions, use a fixture file containing only remaining fixtures and document the live cutoff.

Optional player-enriched runs require local player files and acceptable coverage:

```bash
pip install -r requirements-player.txt
python scripts/validate_player_data.py --squads data/raw/squads/worldcup_2026_squads.csv --season-stats data/interim/player_season_stats.csv --international-stats data/interim/player_international_stats.csv --coverage-output data/processed/data_coverage_report.csv
python scripts/build_player_feature_aggregates.py --squads data/raw/squads/worldcup_2026_squads.csv --season-stats data/interim/player_season_stats.csv --international-stats data/interim/player_international_stats.csv --output data/processed/player_feature_aggregates.csv --coverage-output data/processed/data_coverage_report.csv
python scripts/merge_player_features.py --matches data/processed/match_features.csv --player-aggregates data/processed/player_feature_aggregates.csv --output data/processed/match_features_player_enriched.csv
```

API tokens are optional and local only. Use `.env.example` for variable names and never commit `.env`.

## Artifact Checks

Confirm these files exist after the final pipeline:

- `data/processed/final_model_comparison_metrics.csv`
- `data/processed/final_model_comparison_predictions.csv`
- `data/processed/final_stage_rates.csv`
- `data/processed/final_champion_rates.csv`
- `data/processed/final_simulation_diagnostics.csv`
- `reports/tables/model_comparison_table.csv`
- `reports/figures/champion_probability_bar.png`

## Reporting Rules

- Do not copy model logic into notebooks.
- Cite config settings used for final runs.
- State whether placeholder or real fixtures were used.
- State whether Bayesian variants were enabled.
- State whether figures were generated or `reporting.generate_plots: false` was used.
- Report limitations next to predictions.
