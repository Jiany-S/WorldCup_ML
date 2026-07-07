# Final Model Card

- data cutoff/config cutoffs: `2025-06-01`
- selected model variant: `regularized_poisson_v1`
- match features input: `data/processed/match_features_rated.csv`
- fixture input: `data/processed/fixture_prediction_input_rated.csv`
- mode note: pre-tournament simulations do not update fitted team state unless `dynamic_in_tournament` and `dynamic_match_engine` are explicitly enabled.

## Features Used

- historical goals for/against
- neutral/home context
- internal ratings/ranks when present
- rolling goals/xG/event covariates when present and leakage-safe

## Features Explicitly Not Used

- bookmaker odds
- betting-market odds
- market-implied probabilities
- odds-derived features

## Validation Metrics

| model_name                   | model_variant          |   n_splits |   n_predictions |   log_loss |   brier_score |      rps |
|:-----------------------------|:-----------------------|-----------:|----------------:|-----------:|--------------:|---------:|
| regularized_poisson_strength | regularized_poisson_v1 |          1 |            1099 |   0.761958 |      0.440827 | 0.139285 |
| feature_aware_baseline_v2    | baseline_v2            |          1 |            1099 |   0.889586 |      0.525897 | 0.178981 |
| baseline_poisson             | baseline_v1            |          1 |            1099 |   0.925448 |      0.547615 | 0.18924  |

## Calibration Summary

| enabled   | method      | model_variant          |   temperature | apply_to_fixture_predictions   | apply_to_simulation_outcomes   | note                                                         |
|:----------|:------------|:-----------------------|--------------:|:-------------------------------|:-------------------------------|:-------------------------------------------------------------|
| True      | temperature | baseline_v1            |          0.85 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | baseline_v2            |          1.05 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | regularized_poisson_v1 |          0.85 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |

Temperature calibration is fitted only on validation predictions. If `apply_to_simulation_outcomes` is false, calibrated 1X2 probabilities are diagnostic/reporting outputs only; Monte Carlo score-rate simulation still uses the model lambdas.

|   bin |   bin_lower |   bin_upper |   count |   confidence_mean |   accuracy |
|------:|------------:|------------:|--------:|------------------:|-----------:|
|     0 |         0   |         0.1 |       0 |          0        |   0        |
|     1 |         0.1 |         0.2 |       0 |          0        |   0        |
|     2 |         0.2 |         0.3 |       0 |          0        |   0        |
|     3 |         0.3 |         0.4 |     428 |          0.374328 |   0.383178 |
|     4 |         0.4 |         0.5 |     862 |          0.447154 |   0.451276 |
|     5 |         0.5 |         0.6 |     668 |          0.547469 |   0.550898 |
|     6 |         0.6 |         0.7 |     477 |          0.646112 |   0.672956 |
|     7 |         0.7 |         0.8 |     353 |          0.750554 |   0.784703 |
|     8 |         0.8 |         0.9 |     287 |          0.8482   |   0.881533 |
|     9 |         0.9 |         1   |     222 |          0.951914 |   0.959459 |

## Top Champion Rates

| team                   |   champion_rate |
|:-----------------------|----------------:|
| Norway                 |          0.1024 |
| Morocco                |          0.0504 |
| England                |          0.0458 |
| Canada                 |          0.0424 |
| Bosnia and Herzegovina |          0.0364 |
| Switzerland            |          0.0344 |
| Czech Republic         |          0.034  |
| Austria                |          0.0318 |
| Algeria                |          0.0304 |
| Turkey                 |          0.029  |
| Brazil                 |          0.0268 |
| Spain                  |          0.0264 |
| Australia              |          0.0264 |
| Japan                  |          0.026  |
| Portugal               |          0.0244 |

## Suspicion Flags

| flag                                | team      | severity   | details                     |
|:------------------------------------|:----------|:-----------|:----------------------------|
| low_champion_pairwise_top10_overlap |           | warning    | overlap=2/10                |
| large_model_disagreement            | Argentina | info       | champion_rate_spread=0.1584 |
| large_model_disagreement            | Norway    | info       | champion_rate_spread=0.0924 |
| large_model_disagreement            | Morocco   | info       | champion_rate_spread=0.0704 |
| large_model_disagreement            | Portugal  | info       | champion_rate_spread=0.0674 |
| large_model_disagreement            | Belgium   | info       | champion_rate_spread=0.0662 |

## Known Limitations

- Path effects are real in a 48-team tournament and can move title probabilities away from pairwise strength ranking.
- Penalty shootouts are modeled as near-coin-flip events with mild strength adjustment, not full regular-time dominance.
- Dynamic tournament updates are scenario mechanics, not fitted evidence, unless clearly labeled as live/in-tournament mode.
- Advanced xG/event/provider features are optional and coverage-gated.

## Notes

- final legacy simulation outputs use model_variant=regularized_poisson_v1