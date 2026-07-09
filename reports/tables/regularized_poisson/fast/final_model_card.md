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
- configured covariates: rating_diff, rating_rank_diff

## Features Explicitly Not Used

- bookmaker odds
- betting-market odds
- market-implied probabilities
- odds-derived features

## Validation Metrics

| model_name                   | model_variant          |   n_splits |   n_predictions |   log_loss |   brier_score |      rps |
|:-----------------------------|:-----------------------|-----------:|----------------:|-----------:|--------------:|---------:|
| regularized_poisson_strength | regularized_poisson_v1 |          1 |            1099 |   0.765979 |      0.444052 | 0.140437 |
| feature_aware_baseline_v2    | baseline_v2            |          1 |            1080 |   0.891177 |      0.526868 | 0.179065 |
| baseline_poisson             | baseline_v1            |          1 |            1080 |   0.927394 |      0.548234 | 0.189203 |

## Calibration Summary

| enabled   | method      | model_variant          |   temperature | apply_to_fixture_predictions   | apply_to_simulation_outcomes   | note                                                         |
|:----------|:------------|:-----------------------|--------------:|:-------------------------------|:-------------------------------|:-------------------------------------------------------------|
| True      | temperature | baseline_v1            |          0.85 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | baseline_v2            |          1.05 | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |
| True      | temperature | regularized_poisson_v1 |          0.8  | True                           | False                          | score-rate simulation lambdas are not probability-calibrated |

Temperature calibration is fitted only on validation predictions. If `apply_to_simulation_outcomes` is false, calibrated 1X2 probabilities are diagnostic/reporting outputs only; Monte Carlo score-rate simulation still uses the model lambdas.

## Score-Rate Temperature

- score-rate temperature: `1.25`
- applied to champion simulation lambdas: `True`
- effect: preserves total expected goals for each matchup while shrinking the score-rate edge between teams.
- validation metrics shown above are from the raw fitted model unless a separate score-rate-tempered validation run is explicitly reported.
- this is separate from 1X2 probability temperature calibration, which only affects calibrated fixture probability reporting columns unless explicitly configured otherwise.
Champion probabilities are generated from score-rate-tempered simulation lambdas.

|   bin |   bin_lower |   bin_upper |   count |   confidence_mean |   accuracy |
|------:|------------:|------------:|--------:|------------------:|-----------:|
|     0 |         0   |         0.1 |       0 |          0        |   0        |
|     1 |         0.1 |         0.2 |       0 |          0        |   0        |
|     2 |         0.2 |         0.3 |       0 |          0        |   0        |
|     3 |         0.3 |         0.4 |     433 |          0.375086 |   0.369515 |
|     4 |         0.4 |         0.5 |     866 |          0.447844 |   0.468822 |
|     5 |         0.5 |         0.6 |     667 |          0.547401 |   0.557721 |
|     6 |         0.6 |         0.7 |     469 |          0.646796 |   0.671642 |
|     7 |         0.7 |         0.8 |     346 |          0.748201 |   0.780347 |
|     8 |         0.8 |         0.9 |     286 |          0.845922 |   0.888112 |
|     9 |         0.9 |         1   |     192 |          0.948632 |   0.96875  |

## Top Champion Rates

| team        |   champion_rate |
|:------------|----------------:|
| Spain       |          0.1892 |
| Argentina   |          0.1396 |
| France      |          0.0668 |
| England     |          0.0644 |
| Colombia    |          0.0614 |
| Brazil      |          0.0494 |
| Ecuador     |          0.046  |
| Portugal    |          0.043  |
| Norway      |          0.0364 |
| Japan       |          0.0302 |
| Germany     |          0.03   |
| Mexico      |          0.026  |
| Netherlands |          0.021  |
| Turkey      |          0.0208 |
| Morocco     |          0.0204 |

## Suspicion Flags

| flag                     | team      | severity   | details                     |
|:-------------------------|:----------|:-----------|:----------------------------|
| large_model_disagreement | Spain     | info       | champion_rate_spread=0.1208 |
| large_model_disagreement | Morocco   | info       | champion_rate_spread=0.0836 |
| large_model_disagreement | Argentina | info       | champion_rate_spread=0.0828 |
| large_model_disagreement | Belgium   | info       | champion_rate_spread=0.0636 |
| large_model_disagreement | Iran      | info       | champion_rate_spread=0.0566 |

## Known Limitations

- Path effects are real in a 48-team tournament and can move title probabilities away from pairwise strength ranking.
- Penalty shootouts are modeled as near-coin-flip events with mild strength adjustment, not full regular-time dominance.
- Dynamic tournament updates are scenario mechanics, not fitted evidence, unless clearly labeled as live/in-tournament mode.
- Advanced xG/event/provider features are optional and coverage-gated.

## Notes

- training universe filtered rows from 9952 to 9655
- final legacy simulation outputs use model_variant=regularized_poisson_v1