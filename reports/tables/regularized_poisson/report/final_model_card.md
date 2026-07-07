# Final Model Card

- data cutoff/config cutoffs: `2023-06-01, 2024-06-01, 2025-06-01`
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
| regularized_poisson_strength | regularized_poisson_v1 |          3 |            6692 |   0.779214 |      0.45247  | 0.143507 |
| feature_aware_baseline_v2    | baseline_v2            |          3 |            6692 |   0.901599 |      0.532228 | 0.180795 |
| baseline_poisson             | baseline_v1            |          3 |            6692 |   0.93281  |      0.552217 | 0.190328 |

## Calibration Summary

| enabled   | method      | model_variant          |   temperature | apply_to_fixture_predictions   | apply_to_simulation_outcomes   | note                                                         |
|:----------|:------------|:-----------------------|--------------:|:-------------------------------|:-------------------------------|:-------------------------------------------------------------|
| True      | temperature | baseline_v1            |          0.9  | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | baseline_v2            |          1.1  | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | regularized_poisson_v1 |          0.95 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |

Temperature calibration is fitted only on validation predictions. If `apply_to_simulation_outcomes` is false, calibrated 1X2 probabilities are diagnostic/reporting outputs only; Monte Carlo score-rate simulation still uses the model lambdas.

|   bin |   bin_lower |   bin_upper |   count |   confidence_mean |   accuracy |
|------:|------------:|------------:|--------:|------------------:|-----------:|
|     0 |         0   |         0.1 |       0 |          0        |   0        |
|     1 |         0.1 |         0.2 |       0 |          0        |   0        |
|     2 |         0.2 |         0.3 |       0 |          0        |   0        |
|     3 |         0.3 |         0.4 |    2609 |          0.374896 |   0.365274 |
|     4 |         0.4 |         0.5 |    5153 |          0.448051 |   0.449253 |
|     5 |         0.5 |         0.6 |    3965 |          0.547364 |   0.549559 |
|     6 |         0.6 |         0.7 |    3108 |          0.646417 |   0.64897  |
|     7 |         0.7 |         0.8 |    2121 |          0.749411 |   0.772749 |
|     8 |         0.8 |         0.9 |    1724 |          0.848209 |   0.854988 |
|     9 |         0.9 |         1   |    1396 |          0.953496 |   0.939112 |

## Top Champion Rates

| team                   |   champion_rate |
|:-----------------------|----------------:|
| Norway                 |         0.10185 |
| Morocco                |         0.05    |
| Canada                 |         0.0462  |
| England                |         0.04415 |
| Austria                |         0.0375  |
| Switzerland            |         0.0338  |
| Czech Republic         |         0.0323  |
| Bosnia and Herzegovina |         0.032   |
| Turkey                 |         0.0318  |
| Japan                  |         0.0295  |
| Brazil                 |         0.02695 |
| Portugal               |         0.02685 |
| Algeria                |         0.02665 |
| Spain                  |         0.02435 |
| Australia              |         0.02395 |

## Suspicion Flags

| flag                                | team      | severity   | details                     |
|:------------------------------------|:----------|:-----------|:----------------------------|
| low_champion_pairwise_top10_overlap |           | warning    | overlap=2/10                |
| large_model_disagreement            | Argentina | info       | champion_rate_spread=0.1554 |
| large_model_disagreement            | Norway    | info       | champion_rate_spread=0.0923 |
| large_model_disagreement            | Morocco   | info       | champion_rate_spread=0.0702 |
| large_model_disagreement            | Belgium   | info       | champion_rate_spread=0.0687 |
| large_model_disagreement            | Portugal  | info       | champion_rate_spread=0.0630 |

## Known Limitations

- Path effects are real in a 48-team tournament and can move title probabilities away from pairwise strength ranking.
- Penalty shootouts are modeled as near-coin-flip events with mild strength adjustment, not full regular-time dominance.
- Dynamic tournament updates are scenario mechanics, not fitted evidence, unless clearly labeled as live/in-tournament mode.
- Advanced xG/event/provider features are optional and coverage-gated.

## Notes

- final legacy simulation outputs use model_variant=regularized_poisson_v1