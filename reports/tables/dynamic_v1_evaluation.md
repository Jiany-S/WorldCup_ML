# Dynamic V1 Evaluation

- cutoff: `2025-06-01`
- Evaluation uses only matches before the cutoff for fitting and held-out matches at or after the cutoff for scoring.

## Metrics
| model_name | model_variant | n_predictions | log_loss | brier_score | probability_sums_valid | xg_coverage_predictions |
| --- | --- | --- | --- | --- | --- | --- |
| baseline_poisson | baseline_v1 | 1099 | 0.9308189821879872 | 0.5511510131207517 | True | 0 |
| dynamic_strength_model | dynamic_v1 | 1099 | 0.9208669156372942 | 0.5458013938184683 | True | 0 |
| feature_aware_baseline_v2 | baseline_v2 | 1099 | 0.893789382187751 | 0.5283645932855681 | True | 0 |

## Calibration
| bin | bin_lower | bin_upper | count | predicted_mean | observed_frequency | model_name | model_variant |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0.0 | 0.2 | 169 | 0.11860990992554808 | 0.13609467455621302 | baseline_poisson | baseline_v1 |
| 1 | 0.2 | 0.4 | 418 | 0.3079299917502393 | 0.41866028708133973 | baseline_poisson | baseline_v1 |
| 2 | 0.4 | 0.6 | 339 | 0.49706449310175643 | 0.5663716814159292 | baseline_poisson | baseline_v1 |
| 3 | 0.6 | 0.8 | 138 | 0.6840844140111947 | 0.8043478260869565 | baseline_poisson | baseline_v1 |
| 4 | 0.8 | 1.0 | 35 | 0.8746052794692554 | 0.9142857142857143 | baseline_poisson | baseline_v1 |
| 0 | 0.0 | 0.2 | 242 | 0.10442638392121698 | 0.17355371900826447 | dynamic_strength_model | dynamic_v1 |
| 1 | 0.2 | 0.4 | 301 | 0.3023645444687583 | 0.45182724252491696 | dynamic_strength_model | dynamic_v1 |
| 2 | 0.4 | 0.6 | 264 | 0.4924050321449408 | 0.5075757575757576 | dynamic_strength_model | dynamic_v1 |
| 3 | 0.6 | 0.8 | 198 | 0.6900277783162726 | 0.702020202020202 | dynamic_strength_model | dynamic_v1 |
| 4 | 0.8 | 1.0 | 94 | 0.8824467906531636 | 0.8723404255319149 | dynamic_strength_model | dynamic_v1 |
| 0 | 0.0 | 0.2 | 230 | 0.10027206761377398 | 0.1608695652173913 | feature_aware_baseline_v2 | baseline_v2 |
| 1 | 0.2 | 0.4 | 296 | 0.30125838275729233 | 0.3885135135135135 | feature_aware_baseline_v2 | baseline_v2 |
| 2 | 0.4 | 0.6 | 300 | 0.4934052790522487 | 0.57 | feature_aware_baseline_v2 | baseline_v2 |
| 3 | 0.6 | 0.8 | 187 | 0.6994533387256149 | 0.7219251336898396 | feature_aware_baseline_v2 | baseline_v2 |
| 4 | 0.8 | 1.0 | 86 | 0.8858125185605186 | 0.872093023255814 | feature_aware_baseline_v2 | baseline_v2 |
