# Reproducibility Checklist

## Environment

1. Use Python 3.11 or newer.
2. Install default dependencies:
   ```bash
   pip install -r requirements.txt
   pip install -e .
   ```
3. Optional Bayesian runs:
   ```bash
   pip install -r requirements-bayes.txt
   ```
4. Optional report figures:
   ```bash
   pip install -r requirements-report.txt
   ```

## Data Preparation

1. Confirm canonical/interim data exists or run sample ingestion:
   ```bash
   python scripts/ingest_sample.py
   ```
2. Build processed features:
   ```bash
   python scripts/build_features.py
   ```
3. Provide `data/processed/fixture_prediction_input.csv` for real final outputs.
4. Use placeholder fixtures only for smoke testing. `configs/final_pipeline_report.yaml` disables placeholder fallback.
5. Use templates only as column guides:
   - `data/templates/fixture_prediction_input_template.csv`
   - `data/templates/match_features_minimum_template.csv`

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
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report.yaml
```

Report mode requires real fixture inputs and Bayesian dependencies. Dynamic Bayesian report settings are in `configs/bayesian_dynamic_report.yaml`; increase draws/tune/chains/n_sims if runtime allows. Do not use tiny smoke settings for final claims.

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
