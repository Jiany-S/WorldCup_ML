# WorldCup_ML

> **Research status · 14 December 2026.** The archived 2026 run is retrospective. Historical Elo features included results from the matches being predicted, scoring periods overlap, and models were evaluated on different fixtures. Withhold accuracy comparisons and tournament probabilities until the inputs, labels and evaluation have been rebuilt and checked.

WorldCup_ML is a FIFA World Cup 2026 research toolkit. It focuses on transparent data processing, out-of-sample model evaluation, and explainable tournament simulation.

The archived non-Bayesian report model is `regularized_poisson_v1`, a regularized opponent-adjusted Poisson scoring model. It learns team attack, team defense, and covariate effects from historical matches.

No bookmaker odds, betting odds, market odds, implied odds, or odds-derived features are used for prediction, training, tuning, calibration, or simulation.

## Main Outputs

After running the regularized Poisson report config, the most useful outputs are:

- Champion probabilities: `data/processed/regularized_poisson/report/final_champion_rates.csv`
- Stage probabilities: `data/processed/regularized_poisson/report/final_stage_rates.csv`
- Fixture predictions: `data/processed/regularized_poisson/report/final_fixture_predictions.csv`
- Model card: `reports/tables/regularized_poisson/report/final_model_card.md`
- Suspicion flags: `reports/tables/regularized_poisson/report/suspicion_flags_table.csv`
- Champion decomposition: `reports/tables/regularized_poisson/report/champion_decomposition_table.csv`

## Archived report commands

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml
```

Fast smoke-style report:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
```

## Diagnostics

```bash
python scripts/build_pairwise_top_team_matrix.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --top-n 16
python scripts/audit_regularized_poisson_realism.py --config configs/final_pipeline_report_regularized_poisson.yaml
```

These diagnostics help separate true model strength from bracket/path effects and flag teams whose tournament probability looks suspicious relative to neutral-site pairwise strength.

## Documentation

- [Final Methodology](final_methodology.md)
- [Final Results Guide](final_results_guide.md)
- [Reproducibility Checklist](reproducibility_checklist.md)
- [Current Data State](current_data_state.md)
- [Data Contracts](data_contracts.md)
- [Sportmonks Provider](sportmonks_provider.md)
- [Event/xG Layer](event_xg_layer.md)

## Local Data Policy

Most generated data is intentionally not committed. Large local files under `data/interim/`, `data/processed/`, provider exports, full event data, and API tokens should stay local. The repo should be reproducible from source files, configs, and documented local data commands.
