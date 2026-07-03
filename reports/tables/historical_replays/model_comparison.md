# Historical Replay Model Comparison

Diagnostic only. No country-specific tuning, odds data, or future historical replay data were used.

## Summary

| model_variant             |   replayed_world_cups |   average_log_loss |   average_tournament_calibration |   average_actual_champion_probability |   finalist_calibration |   semi_finalist_calibration |   quarter_finalist_calibration |   average_overconfidence_score | squad_quality_columns_present   |
|:--------------------------|----------------------:|-------------------:|---------------------------------:|--------------------------------------:|-----------------------:|----------------------------:|-------------------------------:|-------------------------------:|:--------------------------------|
| calibrated_ensemble_v1    |                     1 |            1.05684 |                         0.470308 |                               0.10679 |                0.06048 |                    0.15889  |                       0.343715 |                        0.05703 | False                           |
| regularized_wc_poisson_v1 |                     1 |            1.06513 |                         0.491872 |                               0.04076 |                0.07094 |                    0.138237 |                       0.364605 |                        0.20428 | False                           |
| baseline_v2               |                     1 |            1.07432 |                         0.50132  |                               0.09989 |                0.04127 |                    0.165123 |                       0.413906 |                        0.37929 | False                           |
| team_strength_v1          |                     1 |            1.07432 |                         0.50132  |                               0.09989 |                0.04127 |                    0.165123 |                       0.413906 |                        0.37929 | False                           |

- best average log loss: `calibrated_ensemble_v1`
- best tournament-stage calibration: `team_strength_v1`

## By World Cup

|   year | model_variant             |   match_log_loss |   actual_champion_probability |   actual_runner_up_reach_final_probability |   actual_semi_finalists_reach_semi_probability |   average_probability_assigned_to_actual_stage |   overconfidence_score |
|-------:|:--------------------------|-----------------:|------------------------------:|-------------------------------------------:|-----------------------------------------------:|-----------------------------------------------:|-----------------------:|
|   2022 | baseline_v2               |          1.07432 |                       0.09989 |                                    0.04127 |                                       0.165123 |                                       0.50132  |                0.37929 |
|   2022 | team_strength_v1          |          1.07432 |                       0.09989 |                                    0.04127 |                                       0.165123 |                                       0.50132  |                0.37929 |
|   2022 | calibrated_ensemble_v1    |          1.05684 |                       0.10679 |                                    0.06048 |                                       0.15889  |                                       0.470308 |                0.05703 |
|   2022 | regularized_wc_poisson_v1 |          1.06513 |                       0.04076 |                                    0.07094 |                                       0.138237 |                                       0.491872 |                0.20428 |
