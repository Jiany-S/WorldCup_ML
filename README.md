# WorldCup_ML

> **Research status · 14 December 2026.** The archived run used post-match Elo, overlapping evaluation periods and different fixtures across models. Keep its figures out of performance claims. The [rebuilt tournament study](docs/tournament_study.md) is retrospective. Its probabilities describe a model exercise using a reconstructed pre-tournament cutoff.

WorldCup_ML is a package-first FIFA World Cup 2026 prediction toolkit. It builds match features, fits football scoring models, simulates a 48-team tournament, and writes report-ready diagnostics for model evaluation.

The archived lightweight report model is `regularized_poisson_v1`, implemented by `RegularizedPoissonStrengthModel`. It fits an opponent-adjusted Poisson goal model with regularized team attack/defense effects and learned covariate effects.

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

From the repository root in a fresh Python 3.11 environment, run

```bash
python -m pip install -c constraints-core.txt -r requirements.txt -e .
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
python -m pytest tests -q -rs
```

The synthetic smoke test needs no provider account or existing data build. It writes to
`runs/smoke/`. Its four fictional teams check the pipeline only.

## Rebuild the research tables

```bash
python scripts/prepare_research.py
python scripts/prepare_targets.py
python scripts/benchmark_regulation.py
python scripts/tournament_study.py
```

This reads the tracked result history, Elo snapshots and fixture list. Check
`runs/research/inputs.json` for dates, file hashes, match counts and missing prior ratings.
Use `--rebuild-elo` to recompute snapshots from the full history. Add `--report` only to
run the legacy fast diagnostic in the same isolated directory. Neither mode changes
the tracked report tables. See the [reproduction notes](docs/reproducibility_checklist.md).

**Research target.** Predict the probabilities of a win, draw and loss after 90 minutes
including stoppage time, using information available before kickoff. Advancement is a
separate outcome. For Croatia–England in 2018, score the prediction on a 1–1 draw
and record Croatia as advancing after extra time. Use the [90-minute target audit](docs/regulation_targets.md)
in `runs/research/targets/`. Only the `eligible` rows of `labels.csv` have supported
research scores. Join them to `predictors.csv` by `match_id` exactly once.
The benchmark verifies the frozen input hashes, scores the 530 eligible European
group matches once per model, and writes predictions, fits, scores, reliability,
intervals and sensitivity tables under `runs/benchmark/`. All dates were explored.
The legacy model report still reads the original mixed-duration scores.

The final command generates separate [tournament tables](docs/tournament_study.md)
under `runs/tournament/`. It fits once per Cup and generates knockout opponents
from group scores. It needs the research and target rebuilds above. Historical
reports and the web app continue to use their own archived workflow.

## Archived report workflow

The following historical commands require generated legacy inputs and can overwrite
prior outputs. Run them only in a disposable copy. Prefer the isolated rebuild above.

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

The final report also writes calibration tables. Temperature calibration is fitted and summarized on the same prediction rows. Unless explicitly documented otherwise, Monte Carlo simulation remains score-rate based and uses model lambdas rather than calibrated 1X2 display probabilities.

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
