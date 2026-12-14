# Final Results Guide

> **Research status · 14 December 2026.** The archived 2026 run is retrospective. Historical Elo features included results from the matches being predicted, scoring periods overlap, and models were evaluated on different fixtures. Withhold accuracy comparisons and tournament probabilities until the inputs, labels and evaluation have been rebuilt and checked.

This guide explains where to find the current report outputs and how to interpret them.

## Current Canonical Report

The current main non-Bayesian report run is:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson.yaml
```

Fast smoke/report check:

```bash
python scripts/run_final_pipeline.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml
```

## Core Outputs

Full report artifacts are written under:

```text
data/processed/regularized_poisson/report/
reports/tables/regularized_poisson/report/
reports/figures/regularized_poisson/report/
```

Most-used files:

- `data/processed/regularized_poisson/report/final_champion_rates.csv`
- `data/processed/regularized_poisson/report/final_stage_rates.csv`
- `data/processed/regularized_poisson/report/final_fixture_predictions.csv`
- `data/processed/regularized_poisson/report/final_model_comparison_metrics.csv`
- `data/processed/regularized_poisson/report/final_model_comparison_predictions.csv`
- `data/processed/regularized_poisson/report/champion_decomposition.csv`
- `data/processed/regularized_poisson/report/suspicion_flags.csv`
- `reports/tables/regularized_poisson/report/final_model_card.md`

To inspect champion probabilities:

```powershell
Get-Content data\processed\regularized_poisson\report\final_champion_rates.csv -TotalCount 20
```

## Diagnostics

Pairwise top-team matrix:

```bash
python scripts/build_pairwise_top_team_matrix.py --config configs/final_pipeline_report_regularized_poisson_fast.yaml --top-n 16
```

Outputs:

- `data/processed/pairwise_top_team_matrix.csv`
- `reports/tables/pairwise_top_team_matrix.md`

Realism audit:

```bash
python scripts/audit_regularized_poisson_realism.py --config configs/final_pipeline_report_regularized_poisson.yaml
```

Outputs:

- `data/processed/regularized_poisson/realism_audit.csv`
- `data/processed/regularized_poisson/regularized_poisson_coefficients.csv`
- `reports/tables/regularized_poisson/realism_audit.md`

## Interpreting Metrics

Lower is better:

- `log_loss`: rewards probability on the actual result and heavily penalizes overconfident wrong calls.
- `brier_score`: squared probability error across team-a win, draw, and team-b win.
- `rps`: ranked probability score for ordered 1X2 outcomes.

Calibration tables compare predicted confidence to observed frequencies. Temperature calibration is fitted and summarized on the same prediction rows. Unless a report says otherwise, calibrated probabilities are display/reporting diagnostics and tournament simulation remains score-rate based.

## Interpreting Simulation Outputs

`final_stage_rates.csv` estimates how often each team reaches each stage.

`final_champion_rates.csv` estimates tournament-winning probability.

`champion_decomposition.csv` combines champion rate, conditional advancement rates, pairwise strength rank, and path difficulty diagnostics.

`suspicion_flags.csv` highlights outputs that need human review, such as low overlap between champion top 10 and neutral pairwise top 10.

## Reporting Rules

- State the exact config used.
- State whether the run is smoke, diagnostic, or report mode.
- State the data cutoff.
- Report model validation metrics next to champion probabilities.
- Use pairwise/path diagnostics when explaining surprising teams.
- Do not describe sample or placeholder runs as credible forecasts.
- Do not use bookmaker odds, betting odds, market odds, implied odds, or odds-derived data.
