# Final Model Card

- data cutoff/config cutoffs: `2025-06-01`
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
| regularized_poisson_strength | regularized_poisson_v1 |          1 |            1080 |   0.769045 |      0.445033 | 0.141246 |
| feature_aware_baseline_v2    | baseline_v2            |          1 |            1080 |   0.891177 |      0.526868 | 0.179065 |
| baseline_poisson             | baseline_v1            |          1 |            1080 |   0.927394 |      0.548234 | 0.189203 |

## Calibration Summary

| enabled   | method      | model_variant          |   temperature | apply_to_fixture_predictions   | apply_to_simulation_outcomes   | note                                                         |
|:----------|:------------|:-----------------------|--------------:|:-------------------------------|:-------------------------------|:-------------------------------------------------------------|
| True      | temperature | baseline_v1            |          0.85 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | baseline_v2            |          1.05 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | regularized_poisson_v1 |          0.8  | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |

Temperature calibration is fitted only on validation predictions. If `apply_to_simulation_outcomes` is false, calibrated 1X2 probabilities are diagnostic/reporting outputs only; Monte Carlo score-rate simulation still uses the model lambdas.

|   bin |   bin_lower |   bin_upper |   count |   confidence_mean |   accuracy |
|------:|------------:|------------:|--------:|------------------:|-----------:|
|     0 |         0   |         0.1 |       0 |          0        |   0        |
|     1 |         0.1 |         0.2 |       0 |          0        |   0        |
|     2 |         0.2 |         0.3 |       0 |          0        |   0        |
|     3 |         0.3 |         0.4 |     430 |          0.375116 |   0.402326 |
|     4 |         0.4 |         0.5 |     857 |          0.447903 |   0.456243 |
|     5 |         0.5 |         0.6 |     662 |          0.547706 |   0.546828 |
|     6 |         0.6 |         0.7 |     468 |          0.644833 |   0.675214 |
|     7 |         0.7 |         0.8 |     352 |          0.750105 |   0.78125  |
|     8 |         0.8 |         0.9 |     275 |          0.845693 |   0.890909 |
|     9 |         0.9 |         1   |     196 |          0.949722 |   0.97449  |

## Top Champion Rates

| team                   |   champion_rate |
|:-----------------------|----------------:|
| Norway                 |          0.0764 |
| Japan                  |          0.0666 |
| Ecuador                |          0.0478 |
| Canada                 |          0.045  |
| New Zealand            |          0.0444 |
| Paraguay               |          0.0402 |
| Morocco                |          0.0392 |
| England                |          0.035  |
| Australia              |          0.0332 |
| Switzerland            |          0.0294 |
| Colombia               |          0.0294 |
| Ivory Coast            |          0.029  |
| Bosnia and Herzegovina |          0.0284 |
| Turkey                 |          0.027  |
| Argentina              |          0.0268 |

## Suspicion Flags

| flag                                 | team                   | severity   | details                                |
|:-------------------------------------|:-----------------------|:-----------|:---------------------------------------|
| low_champion_pairwise_top10_overlap  |                        | warning    | overlap=4/10                           |
| high_champion_outside_top25_strength | New Zealand            | warning    | champion_rate=0.0444; strength_rank=40 |
| high_champion_outside_top30_strength | New Zealand            | warning    | champion_rate=0.0444; strength_rank=40 |
| high_champion_outside_top30_strength | Ivory Coast            | warning    | champion_rate=0.0290; strength_rank=32 |
| high_champion_given_final_non_elite  | New Zealand            | warning    | champion_given_final=0.6133            |
| high_champion_given_final_non_elite  | Bosnia and Herzegovina | warning    | champion_given_final=0.5917            |
| high_champion_given_final_non_elite  | Sweden                 | warning    | champion_given_final=0.6053            |
| large_model_disagreement             | Argentina              | info       | champion_rate_spread=0.1516            |
| large_model_disagreement             | Belgium                | info       | champion_rate_spread=0.0782            |
| large_model_disagreement             | Portugal               | info       | champion_rate_spread=0.0720            |
| large_model_disagreement             | Morocco                | info       | champion_rate_spread=0.0712            |
| large_model_disagreement             | Norway                 | info       | champion_rate_spread=0.0682            |

## Known Limitations

- Path effects are real in a 48-team tournament and can move title probabilities away from pairwise strength ranking.
- Penalty shootouts are modeled as near-coin-flip events with mild strength adjustment, not full regular-time dominance.
- Dynamic tournament updates are scenario mechanics, not fitted evidence, unless clearly labeled as live/in-tournament mode.
- Advanced xG/event/provider features are optional and coverage-gated.

## Notes

- training universe filtered rows from 9952 to 9655
- final legacy simulation outputs use model_variant=regularized_poisson_v1