# Historical World Cup Replay Summary

Diagnostic only. No team-specific tuning, raw-data changes, betting data, or 2026 bracket changes were performed.

- output dir: `data\processed\historical_replays`
- report dir: `reports\tables\historical_replays`
- metric rows: `8`

## Status

|   year | model_variant          | rating_prior_source   | status   | skip_reason   |
|-------:|:-----------------------|:----------------------|:---------|:--------------|
|   2010 | calibrated_ensemble_v2 | internal_rating       | ok       |               |
|   2010 | calibrated_ensemble_v2 | none                  | ok       |               |
|   2014 | calibrated_ensemble_v2 | internal_rating       | ok       |               |
|   2014 | calibrated_ensemble_v2 | none                  | ok       |               |
|   2018 | calibrated_ensemble_v2 | internal_rating       | ok       |               |
|   2018 | calibrated_ensemble_v2 | none                  | ok       |               |
|   2022 | calibrated_ensemble_v2 | internal_rating       | ok       |               |
|   2022 | calibrated_ensemble_v2 | none                  | ok       |               |

## Replay Metrics

|   year | model_variant          | rating_prior_source   |   match_log_loss |   match_brier_score |   actual_champion_probability |   actual_runner_up_reach_final_probability |   actual_semi_finalists_reach_semi_probability |   average_probability_assigned_to_actual_stage |
|-------:|:-----------------------|:----------------------|-----------------:|--------------------:|------------------------------:|-------------------------------------------:|-----------------------------------------------:|-----------------------------------------------:|
|   2010 | calibrated_ensemble_v2 | internal_rating       |         1.02698  |            0.614261 |                       0.09334 |                                    0.08355 |                                       0.20365  |                                       0.441719 |
|   2010 | calibrated_ensemble_v2 | none                  |         1.02698  |            0.614261 |                       0.09334 |                                    0.08355 |                                       0.20365  |                                       0.441719 |
|   2014 | calibrated_ensemble_v2 | internal_rating       |         1.01829  |            0.613601 |                       0.12747 |                                    0.17756 |                                       0.30856  |                                       0.388584 |
|   2014 | calibrated_ensemble_v2 | none                  |         1.01829  |            0.613601 |                       0.12747 |                                    0.17756 |                                       0.30856  |                                       0.388584 |
|   2018 | calibrated_ensemble_v2 | internal_rating       |         0.995419 |            0.593878 |                       0.0404  |                                    0.05965 |                                       0.181752 |                                       0.466403 |
|   2018 | calibrated_ensemble_v2 | none                  |         1.01556  |            0.607897 |                       0.03668 |                                    0.06019 |                                       0.17241  |                                       0.445169 |
|   2022 | calibrated_ensemble_v2 | internal_rating       |         1.04246  |            0.624602 |                       0.07036 |                                    0.07583 |                                       0.1538   |                                       0.482528 |
|   2022 | calibrated_ensemble_v2 | none                  |         1.05999  |            0.637436 |                       0.06548 |                                    0.06816 |                                       0.149075 |                                       0.480152 |

## Actual Outcome Probability Rows

|   year | model_variant          | rating_prior_source   | actual_champion   | actual_runner_up   | actual_semi_finalists                   |   actual_champion_probability |   actual_runner_up_reach_final_probability |   actual_semi_finalists_reach_semi_probability |
|-------:|:-----------------------|:----------------------|:------------------|:-------------------|:----------------------------------------|------------------------------:|-------------------------------------------:|-----------------------------------------------:|
|   2010 | calibrated_ensemble_v2 | internal_rating       | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.09334 |                                    0.08355 |                                       0.20365  |
|   2010 | calibrated_ensemble_v2 | none                  | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.09334 |                                    0.08355 |                                       0.20365  |
|   2014 | calibrated_ensemble_v2 | internal_rating       | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.12747 |                                    0.17756 |                                       0.30856  |
|   2014 | calibrated_ensemble_v2 | none                  | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.12747 |                                    0.17756 |                                       0.30856  |
|   2018 | calibrated_ensemble_v2 | internal_rating       | France            | Croatia            | France; Croatia; Belgium; England       |                       0.0404  |                                    0.05965 |                                       0.181752 |
|   2018 | calibrated_ensemble_v2 | none                  | France            | Croatia            | France; Croatia; Belgium; England       |                       0.03668 |                                    0.06019 |                                       0.17241  |
|   2022 | calibrated_ensemble_v2 | internal_rating       | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.07036 |                                    0.07583 |                                       0.1538   |
|   2022 | calibrated_ensemble_v2 | none                  | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.06548 |                                    0.06816 |                                       0.149075 |

## Rating Prior Notes

- `internal_rating` uses the local pre-tournament rating prior when available.
- `none` removes the rating-prior columns and is a sensitivity check, not a recommended default by itself.
- FIFA rank/points variants skip when the local pre-tournament FIFA ranking files are missing or incomplete; no ranks or points are invented.
- Spain 2014, Belgium 2018/2022, Morocco 2022, and the title-winning sides can be inspected in the generated stage-rate CSVs by `year`, `model_variant`, and `rating_prior_source`.

## Model Warnings

- calibrated_ensemble_v2 partial fallback active: no historical team-strength index found for 2010; its calibrated_v1 component uses baseline-equivalent team-strength behavior.
- calibrated_ensemble_v2 partial fallback active: no historical team-strength index found for 2014; its calibrated_v1 component uses baseline-equivalent team-strength behavior.
- calibrated_ensemble_v2 partial fallback active: no historical team-strength index found for 2018; its calibrated_v1 component uses baseline-equivalent team-strength behavior.
- calibrated_ensemble_v2 partial fallback active: no historical team-strength index found for 2022; its calibrated_v1 component uses baseline-equivalent team-strength behavior.
