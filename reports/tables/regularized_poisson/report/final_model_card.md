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
| regularized_poisson_strength | regularized_poisson_v1 |          3 |            6584 |   0.781292 |      0.45358  | 0.143769 |
| feature_aware_baseline_v2    | baseline_v2            |          3 |            6584 |   0.901576 |      0.532588 | 0.180529 |
| baseline_poisson             | baseline_v1            |          3 |            6584 |   0.933229 |      0.552321 | 0.189981 |

## Calibration Summary

| enabled   | method      | model_variant          |   temperature | apply_to_fixture_predictions   | apply_to_simulation_outcomes   | note                                                         |
|:----------|:------------|:-----------------------|--------------:|:-------------------------------|:-------------------------------|:-------------------------------------------------------------|
| True      | temperature | baseline_v1            |           0.9 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | baseline_v2            |           1.1 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | regularized_poisson_v1 |           0.9 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |

Temperature calibration is fitted only on validation predictions. If `apply_to_simulation_outcomes` is false, calibrated 1X2 probabilities are diagnostic/reporting outputs only; Monte Carlo score-rate simulation still uses the model lambdas.

|   bin |   bin_lower |   bin_upper |   count |   confidence_mean |   accuracy |
|------:|------------:|------------:|--------:|------------------:|-----------:|
|     0 |         0   |         0.1 |       0 |          0        |   0        |
|     1 |         0.1 |         0.2 |       0 |          0        |   0        |
|     2 |         0.2 |         0.3 |       0 |          0        |   0        |
|     3 |         0.3 |         0.4 |    2621 |          0.375579 |   0.365891 |
|     4 |         0.4 |         0.5 |    5074 |          0.448313 |   0.454868 |
|     5 |         0.5 |         0.6 |    4009 |          0.547796 |   0.551509 |
|     6 |         0.6 |         0.7 |    3029 |          0.64655  |   0.654011 |
|     7 |         0.7 |         0.8 |    2120 |          0.748817 |   0.768396 |
|     8 |         0.8 |         0.9 |    1663 |          0.846425 |   0.873722 |
|     9 |         0.9 |         1   |    1236 |          0.950683 |   0.943366 |

## Top Champion Rates

| team                   |   champion_rate |
|:-----------------------|----------------:|
| Norway                 |         0.0847  |
| Japan                  |         0.0666  |
| Ecuador                |         0.0473  |
| Canada                 |         0.0452  |
| Paraguay               |         0.0449  |
| New Zealand            |         0.0414  |
| Morocco                |         0.0398  |
| Switzerland            |         0.03275 |
| Ivory Coast            |         0.0321  |
| England                |         0.0318  |
| Australia              |         0.03025 |
| Bosnia and Herzegovina |         0.028   |
| Colombia               |         0.02635 |
| Argentina              |         0.02535 |
| Germany                |         0.02505 |

## Suspicion Flags

| flag                                 | team                             | severity   | details                                |
|:-------------------------------------|:---------------------------------|:-----------|:---------------------------------------|
| low_champion_pairwise_top10_overlap  |                                  | warning    | overlap=4/10                           |
| high_champion_outside_top25_strength | New Zealand                      | warning    | champion_rate=0.0414; strength_rank=40 |
| high_champion_outside_top25_strength | Ivory Coast                      | warning    | champion_rate=0.0321; strength_rank=32 |
| high_champion_outside_top30_strength | New Zealand                      | warning    | champion_rate=0.0414; strength_rank=40 |
| high_champion_outside_top30_strength | Ivory Coast                      | warning    | champion_rate=0.0321; strength_rank=32 |
| high_champion_outside_top30_strength | Democratic Republic of the Congo | warning    | champion_rate=0.0218; strength_rank=37 |
| high_champion_given_final_non_elite  | New Zealand                      | warning    | champion_given_final=0.5953            |
| large_model_disagreement             | Argentina                        | info       | champion_rate_spread=0.1556            |
| large_model_disagreement             | Morocco                          | info       | champion_rate_spread=0.0771            |
| large_model_disagreement             | Norway                           | info       | champion_rate_spread=0.0751            |
| large_model_disagreement             | Portugal                         | info       | champion_rate_spread=0.0747            |
| large_model_disagreement             | Belgium                          | info       | champion_rate_spread=0.0735            |

## Known Limitations

- Path effects are real in a 48-team tournament and can move title probabilities away from pairwise strength ranking.
- Penalty shootouts are modeled as near-coin-flip events with mild strength adjustment, not full regular-time dominance.
- Dynamic tournament updates are scenario mechanics, not fitted evidence, unless clearly labeled as live/in-tournament mode.
- Advanced xG/event/provider features are optional and coverage-gated.

## Notes

- training universe filtered rows from 9952 to 9655
- final legacy simulation outputs use model_variant=regularized_poisson_v1