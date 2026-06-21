# Final Results Guide

## Run Outputs

The final pipeline writes core data artifacts to `data/processed/`:

- `final_model_comparison_metrics.csv`
- `final_model_comparison_predictions.csv`
- `final_fixture_predictions.csv`
- `final_stage_rates.csv`
- `final_champion_rates.csv`
- `final_simulation_diagnostics.csv`

Each CSV artifact written through the artifact helper also receives a `.metadata.json` sidecar.

## Report Tables

Report tables are written to `reports/tables/`:

- `champion_probability_table.csv`
- `stage_probability_table.csv`
- `model_comparison_table.csv`
- `diagnostics_table.csv`
- `calibration_table.csv` when prediction outputs exist

## Report Figures

Report figures are written to `reports/figures/`:

- `champion_probability_bar.png`
- `stage_probability_bar.png`
- `calibration_team_a_win.png` when prediction outputs exist

## Interpreting Metrics

Lower log loss is better. It rewards calibrated probability mass on the actual outcome and penalizes overconfident wrong predictions.

Lower Brier score is better. It measures squared error across the three outcome probabilities.

## Interpreting Simulation Outputs

`final_stage_rates.csv` contains the estimated probability that each team reaches each tournament stage.

`final_champion_rates.csv` contains the estimated tournament-winning probability for each team.

`final_simulation_diagnostics.csv` records sanity checks, whether a full tournament was simulated, and any important assumptions or fallback notes.

## Recommended Report Language

When using sample or placeholder data, describe results as workflow validation, not a credible final prediction. Credible final results require complete historical data, real 2026 fixtures/seed slots, and carefully chosen model settings.

## Smoke Versus Report Runs

Smoke mode:

```bash
pip install -r requirements.txt
pip install -e .
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
```

Smoke mode may use placeholder fixtures, has plots disabled, and has Bayesian variants disabled by default.

Report mode:

```bash
pip install -r requirements.txt
pip install -r requirements-report.txt
pip install -r requirements-bayes.txt
pip install -e .
python scripts/validate_final_inputs.py --config configs/final_pipeline_report.yaml
python scripts/run_final_pipeline.py --config configs/final_pipeline_report.yaml
```

Report mode disables placeholder fixtures, requires real `data/processed/fixture_prediction_input.csv`, and enables the dynamic Bayesian model with required Bayesian dependencies. Install `requirements-report.txt` for figures and `requirements-bayes.txt` for Bayesian variants.

Outputs are only as credible as the historical data, fixture inputs, and model settings used to generate them.
