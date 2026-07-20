# WorldCup_ML

WorldCup_ML is a package-first FIFA World Cup 2026 prediction toolkit. It builds leakage-safe match features, fits comparable football scoring models, runs the official 48-team tournament simulation, and writes report-ready diagnostics for model evaluation.

The current preferred lightweight report model is `regularized_poisson_v1`, implemented by `RegularizedPoissonStrengthModel`. It fits an opponent-adjusted Poisson goal model with regularized team attack/defense effects and learned covariate effects.

This project does **not** use bookmaker odds, betting odds, market odds, implied odds, or odds-derived features for prediction, training, tuning, calibration, or simulation.

## What It Does

- Ingests and validates historical international match data.
- Builds optional internal Elo/rating features.
- Supports optional local event/xG and Sportmonks-derived feature experiments.
- Fits baseline, feature-aware, dynamic, Bayesian, and regularized Poisson models.
- Evaluates models with chronological backtests, log loss, Brier score, RPS, and calibration bins.
- Simulates the 2026 World Cup with group rules, best-third qualification, knockout paths, penalties, and path tracing.
- Generates champion probabilities, stage probabilities, pairwise team diagnostics, decomposition tables, suspicion flags, and a final model card.

## Repository Layout

```text
configs/        Reproducible pipeline and model configs
data/           Local raw/interim/processed data; large generated files are ignored
docs/           Methodology, data state, reproducibility, and GitHub Pages content
notebooks/      Thin exploratory notebooks only; source of truth is src/
reports/        Report tables and figures
scripts/        CLI entrypoints for ingestion, features, evaluation, and reports
src/wc26/       Package source code
tests/          Fast unit and workflow tests
```

## Quickstart

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
python -m pytest tests -q
```

Smoke mode is for interface and regression checks. It is not a final forecasting claim.

## Current Final Model Run

Use the regularized Poisson report config for the current main non-Bayesian forecast:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml
```

Fast version:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
```

Key outputs:

- `data/processed/regularized_poisson/report/final_champion_rates.csv`
- `data/processed/regularized_poisson/report/final_stage_rates.csv`
- `data/processed/regularized_poisson/report/final_fixture_predictions.csv`
- `reports/tables/regularized_poisson/report/final_model_card.md`
- `reports/tables/regularized_poisson/report/champion_decomposition_table.csv`
- `reports/tables/regularized_poisson/report/suspicion_flags_table.csv`

To inspect winner probabilities:

```powershell
Get-Content data\processed\regularized_poisson\report\final_champion_rates.csv -TotalCount 20
```

## Diagnostics

Run these after a report run when reviewing surprising probabilities:

```bash
python scripts/build_pairwise_top_team_matrix.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --top-n 16
python scripts/audit_regularized_poisson_realism.py --config configs/final_pipeline_report_regularized_poisson.yaml
```

Diagnostics are written to:

- `data/processed/pairwise_top_team_matrix.csv`
- `reports/tables/pairwise_top_team_matrix.md`
- `data/processed/regularized_poisson/realism_audit.csv`
- `reports/tables/regularized_poisson/realism_audit.md`

The final report also writes calibration tables. Temperature calibration is fitted only on validation predictions. Unless explicitly documented otherwise, Monte Carlo simulation remains score-rate based and uses model lambdas rather than calibrated 1X2 display probabilities.

## Data Policy

Large generated data and provider exports are local-only. The repo intentionally ignores most of:

- `data/interim/*`
- `data/processed/*`
- raw Sportmonks exports
- full StatsBomb event exports
- `.env` and API tokens

See [docs/current_data_state.md](docs/current_data_state.md) for the current local data/artifact state and reproduction commands.

## Documentation

- [GitHub Pages index](docs/index.md)
- [Final methodology](docs/final_methodology.md)
- [Final results guide](docs/final_results_guide.md)
- [Reproducibility checklist](docs/reproducibility_checklist.md)
- [Data contracts](docs/data_contracts.md)
- [Current data state](docs/current_data_state.md)
- [Sportmonks provider notes](docs/sportmonks_provider.md)

## Optional Workflows

Optional Bayesian models require:

```bash
python -m pip install -r requirements-bayes.txt
```

Optional report figures require:

```bash
python -m pip install -r requirements-report.txt
```

Optional local event/xG and provider features are coverage-gated and should remain additive. The normal rated pipeline must keep working without event/xG data.

## Project Standards

- Source of truth is `src/`, not notebooks.
- Use small, testable Python modules and CLI scripts.
- Keep smoke tests synthetic and fast.
- Do not hardcode country-specific model corrections.
- Do not use odds or market data in model features, calibration, tuning, or simulation.
