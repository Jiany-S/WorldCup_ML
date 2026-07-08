# Final Model Card

- data cutoff/config cutoffs: `2023-06-01, 2024-06-01, 2025-06-01`
- selected model variant: `regularized_poisson_v1`
- match features input: `data/processed/match_features_rated.csv`
- fixture input: `data/processed/fixture_prediction_input_rated.csv`
- final training universe: filtered/weighted FIFA-relevant senior men's matches when `training_universe.enabled` is true.
- mode note: pre-tournament simulations do not update fitted team state unless `dynamic_in_tournament` and `dynamic_match_engine` are explicitly enabled.

## Training Universe Summary

| metric                                                                     |   value |
|:---------------------------------------------------------------------------|--------:|
| rows_before_filtering                                                      |    9952 |
| rows_after_filtering                                                       |    9655 |
| rows_filtered                                                              |     297 |
| teams_included                                                             |     239 |
| teams_excluded                                                             |      55 |
| excluded_low_relevance_competition                                         |      51 |
| excluded_non_fifa_or_alternative_federation_team                           |      63 |
| excluded_non_fifa_or_alternative_federation_team;low_relevance_competition |     183 |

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
| regularized_poisson_strength | regularized_poisson_v1 |          3 |            6584 |   0.7794   |      0.452995 | 0.143025 |
| feature_aware_baseline_v2    | baseline_v2            |          3 |            6584 |   0.901576 |      0.532588 | 0.180529 |
| baseline_poisson             | baseline_v1            |          3 |            6584 |   0.933229 |      0.552321 | 0.189981 |

## Calibration Summary

| enabled   | method      | model_variant          |   temperature | apply_to_fixture_predictions   | apply_to_simulation_outcomes   | note                                                         |
|:----------|:------------|:-----------------------|--------------:|:-------------------------------|:-------------------------------|:-------------------------------------------------------------|
| True      | temperature | baseline_v1            |          0.9  | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | baseline_v2            |          1.1  | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | regularized_poisson_v1 |          0.85 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |

Temperature calibration is fitted only on validation predictions. If `apply_to_simulation_outcomes` is false, calibrated 1X2 probabilities are diagnostic/reporting outputs only; Monte Carlo score-rate simulation still uses the model lambdas.

|   bin |   bin_lower |   bin_upper |   count |   confidence_mean |   accuracy |
|------:|------------:|------------:|--------:|------------------:|-----------:|
|     0 |         0   |         0.1 |       0 |          0        |   0        |
|     1 |         0.1 |         0.2 |       0 |          0        |   0        |
|     2 |         0.2 |         0.3 |       0 |          0        |   0        |
|     3 |         0.3 |         0.4 |    2573 |          0.37613  |   0.357948 |
|     4 |         0.4 |         0.5 |    5142 |          0.448254 |   0.46266  |
|     5 |         0.5 |         0.6 |    4038 |          0.54736  |   0.556711 |
|     6 |         0.6 |         0.7 |    3041 |          0.647118 |   0.652746 |
|     7 |         0.7 |         0.8 |    2182 |          0.747567 |   0.777727 |
|     8 |         0.8 |         0.9 |    1666 |          0.847981 |   0.869748 |
|     9 |         0.9 |         1   |    1110 |          0.949342 |   0.951351 |

## Top Champion Rates

| team        |   champion_rate |
|:------------|----------------:|
| Spain       |         0.1917  |
| Argentina   |         0.134   |
| France      |         0.0684  |
| England     |         0.0673  |
| Colombia    |         0.05625 |
| Brazil      |         0.05    |
| Ecuador     |         0.04575 |
| Portugal    |         0.03925 |
| Norway      |         0.03885 |
| Japan       |         0.032   |
| Germany     |         0.02905 |
| Mexico      |         0.02515 |
| Morocco     |         0.02205 |
| Netherlands |         0.02175 |
| Switzerland |         0.0207  |

## Suspicion Flags

| flag                     | team      | severity   | details                     |
|:-------------------------|:----------|:-----------|:----------------------------|
| large_model_disagreement | Spain     | info       | champion_rate_spread=0.1253 |
| large_model_disagreement | Morocco   | info       | champion_rate_spread=0.0830 |
| large_model_disagreement | Argentina | info       | champion_rate_spread=0.0826 |
| large_model_disagreement | Belgium   | info       | champion_rate_spread=0.0675 |
| large_model_disagreement | Iran      | info       | champion_rate_spread=0.0594 |

## Known Limitations

- Path effects are real in a 48-team tournament and can move title probabilities away from pairwise strength ranking.
- Penalty shootouts are modeled as near-coin-flip events with mild strength adjustment, not full regular-time dominance.
- Dynamic tournament updates are scenario mechanics, not fitted evidence, unless clearly labeled as live/in-tournament mode.
- Advanced xG/event/provider features are optional and coverage-gated.

## Notes

- training universe filtered rows from 9952 to 9655
- final legacy simulation outputs use model_variant=regularized_poisson_v1