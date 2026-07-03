# Historical Replay Model Comparison

Diagnostic only. No country-specific tuning, odds data, or future historical replay data were used.

## Summary

| model_variant             |   replayed_world_cups |   average_log_loss |   average_tournament_calibration |   average_actual_champion_probability |   finalist_calibration |   semi_finalist_calibration |   quarter_finalist_calibration |   average_overconfidence_score | squad_quality_columns_present   |
|:--------------------------|----------------------:|-------------------:|---------------------------------:|--------------------------------------:|-----------------------:|----------------------------:|-------------------------------:|-------------------------------:|:--------------------------------|
| calibrated_ensemble_v1    |                     2 |            1.03202 |                         0.459992 |                              0.07582  |               0.0553   |                    0.168686 |                       0.322042 |                       0.080795 | False                           |
| baseline_v2               |                     2 |            1.04699 |                         0.484181 |                              0.06479  |               0.036165 |                    0.167264 |                       0.372205 |                       0.32583  | False                           |
| team_strength_v1          |                     2 |            1.04699 |                         0.484181 |                              0.06479  |               0.036165 |                    0.167264 |                       0.372205 |                       0.32583  | False                           |
| regularized_wc_poisson_v1 |                     2 |            1.047   |                         0.469891 |                              0.035225 |               0.067215 |                    0.15323  |                       0.330729 |                       0.18084  | False                           |

- best average log loss: `calibrated_ensemble_v1`
- best tournament-stage calibration: `baseline_v2`

## By World Cup

|   year | model_variant             |   match_log_loss |   actual_champion_probability |   actual_runner_up_reach_final_probability |   actual_semi_finalists_reach_semi_probability |   average_probability_assigned_to_actual_stage |   overconfidence_score |
|-------:|:--------------------------|-----------------:|------------------------------:|-------------------------------------------:|-----------------------------------------------:|-----------------------------------------------:|-----------------------:|
|   2018 | baseline_v2               |          1.01966 |                       0.02969 |                                    0.03106 |                                       0.169405 |                                       0.467042 |                0.27237 |
|   2018 | team_strength_v1          |          1.01966 |                       0.02969 |                                    0.03106 |                                       0.169405 |                                       0.467042 |                0.27237 |
|   2018 | calibrated_ensemble_v1    |          1.00719 |                       0.04485 |                                    0.05012 |                                       0.178482 |                                       0.449676 |                0.10456 |
|   2018 | regularized_wc_poisson_v1 |          1.02887 |                       0.02969 |                                    0.06349 |                                       0.168222 |                                       0.44791  |                0.1574  |
|   2022 | baseline_v2               |          1.07432 |                       0.09989 |                                    0.04127 |                                       0.165123 |                                       0.50132  |                0.37929 |
|   2022 | team_strength_v1          |          1.07432 |                       0.09989 |                                    0.04127 |                                       0.165123 |                                       0.50132  |                0.37929 |
|   2022 | calibrated_ensemble_v1    |          1.05684 |                       0.10679 |                                    0.06048 |                                       0.15889  |                                       0.470308 |                0.05703 |
|   2022 | regularized_wc_poisson_v1 |          1.06513 |                       0.04076 |                                    0.07094 |                                       0.138237 |                                       0.491872 |                0.20428 |
