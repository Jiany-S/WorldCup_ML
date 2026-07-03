# Historical World Cup Replay Summary

Diagnostic only. No team-specific tuning, raw-data changes, betting data, or 2026 bracket changes were performed.

- output dir: `data\processed\historical_replays`
- report dir: `reports\tables\historical_replays`
- metric rows: `4`

## Status

|   year | model_variant             | status   | skip_reason   |
|-------:|:--------------------------|:---------|:--------------|
|   2022 | baseline_v2               | ok       |               |
|   2022 | team_strength_v1          | ok       |               |
|   2022 | calibrated_ensemble_v1    | ok       |               |
|   2022 | regularized_wc_poisson_v1 | ok       |               |

## Replay Metrics

|   year | model_variant             |   match_log_loss |   actual_champion_probability |   actual_runner_up_reach_final_probability |   actual_semi_finalists_reach_semi_probability |   average_probability_assigned_to_actual_stage |
|-------:|:--------------------------|-----------------:|------------------------------:|-------------------------------------------:|-----------------------------------------------:|-----------------------------------------------:|
|   2022 | baseline_v2               |          1.07432 |                       0.09989 |                                    0.04127 |                                       0.165123 |                                       0.50132  |
|   2022 | team_strength_v1          |          1.07432 |                       0.09989 |                                    0.04127 |                                       0.165123 |                                       0.50132  |
|   2022 | calibrated_ensemble_v1    |          1.05684 |                       0.10679 |                                    0.06048 |                                       0.15889  |                                       0.470308 |
|   2022 | regularized_wc_poisson_v1 |          1.06513 |                       0.04076 |                                    0.07094 |                                       0.138237 |                                       0.491872 |
