# Historical World Cup Replay Summary

Diagnostic only. No team-specific tuning, raw-data changes, betting data, or 2026 bracket changes were performed.

- output dir: `data\processed\historical_replays`
- report dir: `reports\tables\historical_replays`
- metric rows: `80`

## Status

|   year | model_variant             | rating_prior_source   | status   | skip_reason                                                                        |
|-------:|:--------------------------|:----------------------|:---------|:-----------------------------------------------------------------------------------|
|   2010 | baseline_v2               | internal_rating       | ok       |                                                                                    |
|   2010 | team_strength_v1          | internal_rating       | ok       |                                                                                    |
|   2010 | calibrated_ensemble_v1    | internal_rating       | ok       |                                                                                    |
|   2010 | regularized_wc_poisson_v1 | internal_rating       | ok       |                                                                                    |
|   2010 | baseline_v2               | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2010 | team_strength_v1          | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2010 | calibrated_ensemble_v1    | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2010 | regularized_wc_poisson_v1 | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2010 | baseline_v2               | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2010 | team_strength_v1          | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2010 | calibrated_ensemble_v1    | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2010 | regularized_wc_poisson_v1 | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2010 | baseline_v2               | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2010 | team_strength_v1          | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2010 | calibrated_ensemble_v1    | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2010 | regularized_wc_poisson_v1 | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2010 | baseline_v2               | none                  | ok       |                                                                                    |
|   2010 | team_strength_v1          | none                  | ok       |                                                                                    |
|   2010 | calibrated_ensemble_v1    | none                  | ok       |                                                                                    |
|   2010 | regularized_wc_poisson_v1 | none                  | ok       |                                                                                    |
|   2014 | baseline_v2               | internal_rating       | ok       |                                                                                    |
|   2014 | team_strength_v1          | internal_rating       | ok       |                                                                                    |
|   2014 | calibrated_ensemble_v1    | internal_rating       | ok       |                                                                                    |
|   2014 | regularized_wc_poisson_v1 | internal_rating       | ok       |                                                                                    |
|   2014 | baseline_v2               | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2014 | team_strength_v1          | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2014 | calibrated_ensemble_v1    | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2014 | regularized_wc_poisson_v1 | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2014 | baseline_v2               | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2014 | team_strength_v1          | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2014 | calibrated_ensemble_v1    | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2014 | regularized_wc_poisson_v1 | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2014 | baseline_v2               | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2014 | team_strength_v1          | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2014 | calibrated_ensemble_v1    | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2014 | regularized_wc_poisson_v1 | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2014 | baseline_v2               | none                  | ok       |                                                                                    |
|   2014 | team_strength_v1          | none                  | ok       |                                                                                    |
|   2014 | calibrated_ensemble_v1    | none                  | ok       |                                                                                    |
|   2014 | regularized_wc_poisson_v1 | none                  | ok       |                                                                                    |
|   2018 | baseline_v2               | internal_rating       | ok       |                                                                                    |
|   2018 | team_strength_v1          | internal_rating       | ok       |                                                                                    |
|   2018 | calibrated_ensemble_v1    | internal_rating       | ok       |                                                                                    |
|   2018 | regularized_wc_poisson_v1 | internal_rating       | ok       |                                                                                    |
|   2018 | baseline_v2               | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2018 | team_strength_v1          | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2018 | calibrated_ensemble_v1    | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2018 | regularized_wc_poisson_v1 | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2018 | baseline_v2               | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2018 | team_strength_v1          | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2018 | calibrated_ensemble_v1    | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2018 | regularized_wc_poisson_v1 | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2018 | baseline_v2               | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2018 | team_strength_v1          | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2018 | calibrated_ensemble_v1    | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2018 | regularized_wc_poisson_v1 | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2018 | baseline_v2               | none                  | ok       |                                                                                    |
|   2018 | team_strength_v1          | none                  | ok       |                                                                                    |
|   2018 | calibrated_ensemble_v1    | none                  | ok       |                                                                                    |
|   2018 | regularized_wc_poisson_v1 | none                  | ok       |                                                                                    |
|   2022 | baseline_v2               | internal_rating       | ok       |                                                                                    |
|   2022 | team_strength_v1          | internal_rating       | ok       |                                                                                    |
|   2022 | calibrated_ensemble_v1    | internal_rating       | ok       |                                                                                    |
|   2022 | regularized_wc_poisson_v1 | internal_rating       | ok       |                                                                                    |
|   2022 | baseline_v2               | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2022 | team_strength_v1          | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2022 | calibrated_ensemble_v1    | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2022 | regularized_wc_poisson_v1 | fifa_rank             | skipped  | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2022 | baseline_v2               | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2022 | team_strength_v1          | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2022 | calibrated_ensemble_v1    | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2022 | regularized_wc_poisson_v1 | fifa_points           | skipped  | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2022 | baseline_v2               | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2022 | team_strength_v1          | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2022 | calibrated_ensemble_v1    | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2022 | regularized_wc_poisson_v1 | fifa_rank_and_points  | skipped  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2022 | baseline_v2               | none                  | ok       |                                                                                    |
|   2022 | team_strength_v1          | none                  | ok       |                                                                                    |
|   2022 | calibrated_ensemble_v1    | none                  | ok       |                                                                                    |
|   2022 | regularized_wc_poisson_v1 | none                  | ok       |                                                                                    |

## Replay Metrics

|   year | model_variant             | rating_prior_source   |   match_log_loss |   match_brier_score |   actual_champion_probability |   actual_runner_up_reach_final_probability |   actual_semi_finalists_reach_semi_probability |   average_probability_assigned_to_actual_stage |
|-------:|:--------------------------|:----------------------|-----------------:|--------------------:|------------------------------:|-------------------------------------------:|-----------------------------------------------:|-----------------------------------------------:|
|   2010 | baseline_v2               | internal_rating       |          1.04903 |            0.624079 |                       0.08599 |                                    0.07365 |                                       0.222565 |                                       0.45711  |
|   2010 | team_strength_v1          | internal_rating       |          1.04903 |            0.624079 |                       0.08599 |                                    0.07365 |                                       0.222565 |                                       0.45711  |
|   2010 | calibrated_ensemble_v1    | internal_rating       |          1.0331  |            0.618641 |                       0.09131 |                                    0.08387 |                                       0.1955   |                                       0.438083 |
|   2010 | regularized_wc_poisson_v1 | internal_rating       |          1.02331 |            0.613864 |                       0.08824 |                                    0.07415 |                                       0.210762 |                                       0.449229 |
|   2010 | baseline_v2               | none                  |          1.04903 |            0.624079 |                       0.08599 |                                    0.07365 |                                       0.222565 |                                       0.45711  |
|   2010 | team_strength_v1          | none                  |          1.04903 |            0.624079 |                       0.08599 |                                    0.07365 |                                       0.222565 |                                       0.45711  |
|   2010 | calibrated_ensemble_v1    | none                  |          1.0331  |            0.618641 |                       0.09131 |                                    0.08387 |                                       0.1955   |                                       0.438083 |
|   2010 | regularized_wc_poisson_v1 | none                  |          1.02331 |            0.613864 |                       0.08824 |                                    0.07415 |                                       0.210762 |                                       0.449229 |
|   2014 | baseline_v2               | internal_rating       |          1.04973 |            0.629808 |                       0.15159 |                                    0.20197 |                                       0.373505 |                                       0.373423 |
|   2014 | team_strength_v1          | internal_rating       |          1.04973 |            0.629808 |                       0.15159 |                                    0.20197 |                                       0.373505 |                                       0.373423 |
|   2014 | calibrated_ensemble_v1    | internal_rating       |          1.03032 |            0.622392 |                       0.1161  |                                    0.16318 |                                       0.287168 |                                       0.392123 |
|   2014 | regularized_wc_poisson_v1 | internal_rating       |          1.01962 |            0.612482 |                       0.14765 |                                    0.19594 |                                       0.361875 |                                       0.383365 |
|   2014 | baseline_v2               | none                  |          1.04973 |            0.629808 |                       0.15159 |                                    0.20197 |                                       0.373505 |                                       0.373423 |
|   2014 | team_strength_v1          | none                  |          1.04973 |            0.629808 |                       0.15159 |                                    0.20197 |                                       0.373505 |                                       0.373423 |
|   2014 | calibrated_ensemble_v1    | none                  |          1.03032 |            0.622392 |                       0.1161  |                                    0.16318 |                                       0.287168 |                                       0.392123 |
|   2014 | regularized_wc_poisson_v1 | none                  |          1.01962 |            0.612482 |                       0.14765 |                                    0.19594 |                                       0.361875 |                                       0.383365 |
|   2018 | baseline_v2               | internal_rating       |          1.01966 |            0.605344 |                       0.02969 |                                    0.03106 |                                       0.169405 |                                       0.467042 |
|   2018 | team_strength_v1          | internal_rating       |          1.01966 |            0.605344 |                       0.02969 |                                    0.03106 |                                       0.169405 |                                       0.467042 |
|   2018 | calibrated_ensemble_v1    | internal_rating       |          1.00719 |            0.601743 |                       0.04485 |                                    0.05012 |                                       0.178483 |                                       0.449676 |
|   2018 | regularized_wc_poisson_v1 | internal_rating       |          1.0161  |            0.601372 |                       0.03194 |                                    0.06359 |                                       0.181368 |                                       0.488817 |
|   2018 | baseline_v2               | none                  |          1.02232 |            0.608756 |                       0.02836 |                                    0.03482 |                                       0.168357 |                                       0.457589 |
|   2018 | team_strength_v1          | none                  |          1.02232 |            0.608756 |                       0.02836 |                                    0.03482 |                                       0.168357 |                                       0.457589 |
|   2018 | calibrated_ensemble_v1    | none                  |          1.01212 |            0.605249 |                       0.0429  |                                    0.05171 |                                       0.17589  |                                       0.443233 |
|   2018 | regularized_wc_poisson_v1 | none                  |          1.02844 |            0.616181 |                       0.03062 |                                    0.06348 |                                       0.16482  |                                       0.448729 |
|   2022 | baseline_v2               | internal_rating       |          1.07432 |            0.638635 |                       0.09989 |                                    0.04127 |                                       0.165122 |                                       0.50132  |
|   2022 | team_strength_v1          | internal_rating       |          1.07432 |            0.638635 |                       0.09989 |                                    0.04127 |                                       0.165122 |                                       0.50132  |
|   2022 | calibrated_ensemble_v1    | internal_rating       |          1.05684 |            0.635813 |                       0.10679 |                                    0.06048 |                                       0.15889  |                                       0.470308 |
|   2022 | regularized_wc_poisson_v1 | internal_rating       |          1.05334 |            0.622028 |                       0.04641 |                                    0.08123 |                                       0.14645  |                                       0.505269 |
|   2022 | baseline_v2               | none                  |          1.07704 |            0.642062 |                       0.08758 |                                    0.03918 |                                       0.157192 |                                       0.496722 |
|   2022 | team_strength_v1          | none                  |          1.07704 |            0.642062 |                       0.08758 |                                    0.03918 |                                       0.157192 |                                       0.496722 |
|   2022 | calibrated_ensemble_v1    | none                  |          1.06127 |            0.638846 |                       0.09668 |                                    0.05618 |                                       0.154982 |                                       0.469446 |
|   2022 | regularized_wc_poisson_v1 | none                  |          1.06298 |            0.637929 |                       0.03986 |                                    0.07238 |                                       0.13776  |                                       0.492642 |

## Actual Outcome Probability Rows

|   year | model_variant             | rating_prior_source   | actual_champion   | actual_runner_up   | actual_semi_finalists                   |   actual_champion_probability |   actual_runner_up_reach_final_probability |   actual_semi_finalists_reach_semi_probability |
|-------:|:--------------------------|:----------------------|:------------------|:-------------------|:----------------------------------------|------------------------------:|-------------------------------------------:|-----------------------------------------------:|
|   2010 | baseline_v2               | internal_rating       | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.08599 |                                    0.07365 |                                       0.222565 |
|   2010 | team_strength_v1          | internal_rating       | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.08599 |                                    0.07365 |                                       0.222565 |
|   2010 | calibrated_ensemble_v1    | internal_rating       | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.09131 |                                    0.08387 |                                       0.1955   |
|   2010 | regularized_wc_poisson_v1 | internal_rating       | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.08824 |                                    0.07415 |                                       0.210762 |
|   2010 | baseline_v2               | none                  | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.08599 |                                    0.07365 |                                       0.222565 |
|   2010 | team_strength_v1          | none                  | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.08599 |                                    0.07365 |                                       0.222565 |
|   2010 | calibrated_ensemble_v1    | none                  | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.09131 |                                    0.08387 |                                       0.1955   |
|   2010 | regularized_wc_poisson_v1 | none                  | Spain             | Netherlands        | Spain; Netherlands; Germany; Uruguay    |                       0.08824 |                                    0.07415 |                                       0.210762 |
|   2014 | baseline_v2               | internal_rating       | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.15159 |                                    0.20197 |                                       0.373505 |
|   2014 | team_strength_v1          | internal_rating       | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.15159 |                                    0.20197 |                                       0.373505 |
|   2014 | calibrated_ensemble_v1    | internal_rating       | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.1161  |                                    0.16318 |                                       0.287168 |
|   2014 | regularized_wc_poisson_v1 | internal_rating       | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.14765 |                                    0.19594 |                                       0.361875 |
|   2014 | baseline_v2               | none                  | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.15159 |                                    0.20197 |                                       0.373505 |
|   2014 | team_strength_v1          | none                  | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.15159 |                                    0.20197 |                                       0.373505 |
|   2014 | calibrated_ensemble_v1    | none                  | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.1161  |                                    0.16318 |                                       0.287168 |
|   2014 | regularized_wc_poisson_v1 | none                  | Germany           | Argentina          | Germany; Argentina; Netherlands; Brazil |                       0.14765 |                                    0.19594 |                                       0.361875 |
|   2018 | baseline_v2               | internal_rating       | France            | Croatia            | France; Croatia; Belgium; England       |                       0.02969 |                                    0.03106 |                                       0.169405 |
|   2018 | team_strength_v1          | internal_rating       | France            | Croatia            | France; Croatia; Belgium; England       |                       0.02969 |                                    0.03106 |                                       0.169405 |
|   2018 | calibrated_ensemble_v1    | internal_rating       | France            | Croatia            | France; Croatia; Belgium; England       |                       0.04485 |                                    0.05012 |                                       0.178483 |
|   2018 | regularized_wc_poisson_v1 | internal_rating       | France            | Croatia            | France; Croatia; Belgium; England       |                       0.03194 |                                    0.06359 |                                       0.181368 |
|   2018 | baseline_v2               | none                  | France            | Croatia            | France; Croatia; Belgium; England       |                       0.02836 |                                    0.03482 |                                       0.168357 |
|   2018 | team_strength_v1          | none                  | France            | Croatia            | France; Croatia; Belgium; England       |                       0.02836 |                                    0.03482 |                                       0.168357 |
|   2018 | calibrated_ensemble_v1    | none                  | France            | Croatia            | France; Croatia; Belgium; England       |                       0.0429  |                                    0.05171 |                                       0.17589  |
|   2018 | regularized_wc_poisson_v1 | none                  | France            | Croatia            | France; Croatia; Belgium; England       |                       0.03062 |                                    0.06348 |                                       0.16482  |
|   2022 | baseline_v2               | internal_rating       | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.09989 |                                    0.04127 |                                       0.165122 |
|   2022 | team_strength_v1          | internal_rating       | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.09989 |                                    0.04127 |                                       0.165122 |
|   2022 | calibrated_ensemble_v1    | internal_rating       | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.10679 |                                    0.06048 |                                       0.15889  |
|   2022 | regularized_wc_poisson_v1 | internal_rating       | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.04641 |                                    0.08123 |                                       0.14645  |
|   2022 | baseline_v2               | none                  | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.08758 |                                    0.03918 |                                       0.157192 |
|   2022 | team_strength_v1          | none                  | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.08758 |                                    0.03918 |                                       0.157192 |
|   2022 | calibrated_ensemble_v1    | none                  | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.09668 |                                    0.05618 |                                       0.154982 |
|   2022 | regularized_wc_poisson_v1 | none                  | Argentina         | France             | Argentina; France; Croatia; Morocco     |                       0.03986 |                                    0.07238 |                                       0.13776  |

## Rating Prior Notes

- `internal_rating` uses the local pre-tournament rating prior when available.
- `none` removes the rating-prior columns and is a sensitivity check, not a recommended default by itself.
- FIFA rank/points variants skip when the local pre-tournament FIFA ranking files are missing or incomplete; no ranks or points are invented.
- Spain 2014, Belgium 2018/2022, Morocco 2022, and the title-winning sides can be inspected in the generated stage-rate CSVs by `year`, `model_variant`, and `rating_prior_source`.

## Model Warnings

- team_strength_v1 fallback active: no historical team-strength index found for 2010; predictions equal baseline_v2.
- team_strength_v1 fallback active: no historical team-strength index found for 2014; predictions equal baseline_v2.
- team_strength_v1 fallback active: no historical team-strength index found for 2018; predictions equal baseline_v2.
- team_strength_v1 fallback active: no historical team-strength index found for 2022; predictions equal baseline_v2.
