# Colab Workflow

Colab should stay a thin execution wrapper. Core logic belongs in `src/wc26/`, scripts, and tests.

## Recommended Setup

```bash
git clone https://github.com/Jiany-S/WorldCup_ML.git
cd WorldCup_ML
pip install -e .
pip install pytest
```

## Recommended Execution

```bash
python scripts/ingest_sample.py
python scripts/build_features.py
python scripts/run_simulation.py --n-sims 200 --seed 42
python scripts/evaluate_baseline.py
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
pytest -q
```

## Notebook Rules

- Import package modules from `src/wc26`.
- Call scripts or package functions.
- Do not copy model, feature, simulation, or evaluation logic into notebook cells.
- Keep generated files under `data/interim` or `data/processed`.
- Commit source, tests, configs, and docs; avoid committing large generated artifacts.

## Sprint 2 Extensions

For Sprint 2 workflows, use package modules directly:

- `wc26.features.fixture_inputs.build_fixture_prediction_input`
- `wc26.models.baseline_v2.FeatureAwareBaselineModel`
- `wc26.evaluation.backtesting.run_chronological_backtest`
- `wc26.simulation.monte_carlo.simulate_tournament`

The dynamic Bayesian model is only a skeleton in Sprint 2. Do not add PyMC, NumPyro, JAX, or ArviZ in Colab unless Sprint 3 explicitly scopes that work.

## Sprint 3 Optional Bayesian Setup

Use the optional dependency file only for Bayesian smoke runs:

```bash
pip install -r requirements-bayes.txt
python scripts/fit_bayesian_static.py --draws 20 --tune 20 --chains 1
```

If `fixture_prediction_input.csv` exists, posterior fixture draws can be generated with:

```bash
python scripts/predict_bayesian_static.py \
  --fixtures data/processed/fixture_prediction_input.csv \
  --posterior-draws 20
python scripts/simulate_bayesian_static.py --n-sims 100
```

Do not put Bayesian model code in notebook cells. Use `wc26.models.bayesian_static.BayesianStaticPoissonModel` or the scripts above.

For chronological Bayesian checks, use:

```bash
python scripts/evaluate_bayesian_static.py --cutoff-date 2025-06-01 --draws 20 --tune 20 --chains 1
```

The dynamic state-space model remains Sprint 4 scope.

## Sprint 4 Optional Dynamic Bayesian Setup

Use the optional Bayesian dependencies and keep notebooks as wrappers:

```bash
pip install -r requirements-bayes.txt
python scripts/fit_bayesian_dynamic.py --draws 20 --tune 20 --chains 1
python scripts/predict_bayesian_dynamic.py \
  --fixtures data/processed/fixture_prediction_input.csv \
  --posterior-draws 20
python scripts/evaluate_bayesian_dynamic.py --cutoff-date 2025-06-01 --draws 20 --tune 20 --chains 1
python scripts/simulate_bayesian_dynamic.py --n-sims 100
```

The dynamic model is a Sprint 4 MVP, not a final calibrated model. Final project/report comparison and polish are Sprint 5 scope.

## Sprint 5 Final Report Workflow

Use the final pipeline script rather than copying logic into Colab cells:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
```

Outputs are written to:

- `data/processed/final_model_comparison_metrics.csv`
- `data/processed/final_model_comparison_predictions.csv`
- `data/processed/final_stage_rates.csv`
- `data/processed/final_champion_rates.csv`
- `data/processed/final_simulation_diagnostics.csv`
- `reports/tables/`
- `reports/figures/`

Smoke mode may use placeholder fixtures, has plots disabled, and does not require Bayesian dependencies or matplotlib.

For credible report runs, provide `data/processed/fixture_prediction_input.csv` and install optional dependencies:

```bash
pip install -r requirements-report.txt
pip install -r requirements-bayes.txt
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report.yaml
```

`configs/final_pipeline_report.yaml` disables placeholder fixtures and requires Bayesian dependencies for the dynamic Bayesian model. Keep smoke settings small in Colab unless runtime allows a larger report run. `configs/bayesian_dynamic_report.yaml` gives a report-oriented starting point and can be increased when runtime allows.

If plotting dependencies are unavailable, set `reporting.generate_plots: false` to still produce tables.

`notebooks/04_final_report_workflow.ipynb` should only load these outputs, display tables/figures, and document assumptions.
