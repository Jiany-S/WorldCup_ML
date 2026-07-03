# Rating Prior Source Audit

Diagnostic only. This report compares requested rating-prior sources and does not claim a source is better unless metrics support it.

## Source Metrics

| rating_prior_source   |   average_log_loss |   average_brier |   average_stage_calibration |   average_actual_champion_probability |   average_actual_finalist_probability |   replay_rows |
|:----------------------|-------------------:|----------------:|----------------------------:|--------------------------------------:|--------------------------------------:|--------------:|
| internal_rating       |            1.03908 |        0.620254 |                    0.448416 |                             0.0879756 |                             0.0917787 |            16 |
| none                  |            1.04171 |        0.623437 |                    0.442909 |                             0.085025  |                             0.0912581 |            16 |

## Skipped Rating Sources

|   year | model_variant             | rating_prior_source   | skip_reason                                                                        |
|-------:|:--------------------------|:----------------------|:-----------------------------------------------------------------------------------|
|   2010 | baseline_v2               | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2010 | team_strength_v1          | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2010 | calibrated_ensemble_v1    | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2010 | regularized_wc_poisson_v1 | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2010 | baseline_v2               | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2010 | team_strength_v1          | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2010 | calibrated_ensemble_v1    | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2010 | regularized_wc_poisson_v1 | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2010 | baseline_v2               | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2010 | team_strength_v1          | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2010 | calibrated_ensemble_v1    | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2010 | regularized_wc_poisson_v1 | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2014 | baseline_v2               | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2014 | team_strength_v1          | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2014 | calibrated_ensemble_v1    | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2014 | regularized_wc_poisson_v1 | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2014 | baseline_v2               | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2014 | team_strength_v1          | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2014 | calibrated_ensemble_v1    | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2014 | regularized_wc_poisson_v1 | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2014 | baseline_v2               | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2014 | team_strength_v1          | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2014 | calibrated_ensemble_v1    | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2014 | regularized_wc_poisson_v1 | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2018 | baseline_v2               | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2018 | team_strength_v1          | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2018 | calibrated_ensemble_v1    | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2018 | regularized_wc_poisson_v1 | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2018 | baseline_v2               | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2018 | team_strength_v1          | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2018 | calibrated_ensemble_v1    | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2018 | regularized_wc_poisson_v1 | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2018 | baseline_v2               | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2018 | team_strength_v1          | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2018 | calibrated_ensemble_v1    | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2018 | regularized_wc_poisson_v1 | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2022 | baseline_v2               | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2022 | team_strength_v1          | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2022 | calibrated_ensemble_v1    | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2022 | regularized_wc_poisson_v1 | fifa_rank             | rating_prior_source=fifa_rank missing values for columns: ['fifa_rank']            |
|   2022 | baseline_v2               | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2022 | team_strength_v1          | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2022 | calibrated_ensemble_v1    | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2022 | regularized_wc_poisson_v1 | fifa_points           | rating_prior_source=fifa_points missing required columns: ['fifa_points']          |
|   2022 | baseline_v2               | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2022 | team_strength_v1          | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2022 | calibrated_ensemble_v1    | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |
|   2022 | regularized_wc_poisson_v1 | fifa_rank_and_points  | rating_prior_source=fifa_rank_and_points missing required columns: ['fifa_points'] |

## Watched Team Sensitivity

|   year | model_variant             | rating_prior_source   | team        |   champion_rate_internal |   champion_rate_source |   champion_rate_delta |
|-------:|:--------------------------|:----------------------|:------------|-------------------------:|-----------------------:|----------------------:|
|   2010 | baseline_v2               | none                  | Germany     |                  0.10952 |                0.10952 |               0       |
|   2010 | baseline_v2               | none                  | Spain       |                  0.08599 |                0.08599 |               0       |
|   2010 | baseline_v2               | none                  | Netherlands |                  0.02936 |                0.02936 |               0       |
|   2010 | baseline_v2               | none                  | Uruguay     |                  0.00011 |                0.00011 |               0       |
|   2010 | team_strength_v1          | none                  | Germany     |                  0.10952 |                0.10952 |               0       |
|   2010 | team_strength_v1          | none                  | Spain       |                  0.08599 |                0.08599 |               0       |
|   2010 | team_strength_v1          | none                  | Netherlands |                  0.02936 |                0.02936 |               0       |
|   2010 | team_strength_v1          | none                  | Uruguay     |                  0.00011 |                0.00011 |               0       |
|   2010 | calibrated_ensemble_v1    | none                  | Germany     |                  0.09401 |                0.09401 |               0       |
|   2010 | calibrated_ensemble_v1    | none                  | Spain       |                  0.09131 |                0.09131 |               0       |
|   2010 | calibrated_ensemble_v1    | none                  | Netherlands |                  0.03817 |                0.03817 |               0       |
|   2010 | calibrated_ensemble_v1    | none                  | Uruguay     |                  0.0034  |                0.0034  |               0       |
|   2010 | regularized_wc_poisson_v1 | none                  | Germany     |                  0.1043  |                0.1043  |               0       |
|   2010 | regularized_wc_poisson_v1 | none                  | Spain       |                  0.08824 |                0.08824 |               0       |
|   2010 | regularized_wc_poisson_v1 | none                  | Netherlands |                  0.031   |                0.031   |               0       |
|   2010 | regularized_wc_poisson_v1 | none                  | Uruguay     |                  0.0004  |                0.0004  |               0       |
|   2014 | baseline_v2               | none                  | Brazil      |                  0.21875 |                0.21875 |               0       |
|   2014 | baseline_v2               | none                  | Germany     |                  0.15159 |                0.15159 |               0       |
|   2014 | baseline_v2               | none                  | Spain       |                  0.1071  |                0.1071  |               0       |
|   2014 | baseline_v2               | none                  | Argentina   |                  0.10352 |                0.10352 |               0       |
|   2014 | baseline_v2               | none                  | Netherlands |                  0.03876 |                0.03876 |               0       |
|   2014 | team_strength_v1          | none                  | Brazil      |                  0.21875 |                0.21875 |               0       |
|   2014 | team_strength_v1          | none                  | Germany     |                  0.15159 |                0.15159 |               0       |
|   2014 | team_strength_v1          | none                  | Spain       |                  0.1071  |                0.1071  |               0       |
|   2014 | team_strength_v1          | none                  | Argentina   |                  0.10352 |                0.10352 |               0       |
|   2014 | team_strength_v1          | none                  | Netherlands |                  0.03876 |                0.03876 |               0       |
|   2014 | calibrated_ensemble_v1    | none                  | Brazil      |                  0.14072 |                0.14072 |               0       |
|   2014 | calibrated_ensemble_v1    | none                  | Germany     |                  0.1161  |                0.1161  |               0       |
|   2014 | calibrated_ensemble_v1    | none                  | Spain       |                  0.09159 |                0.09159 |               0       |
|   2014 | calibrated_ensemble_v1    | none                  | Argentina   |                  0.09133 |                0.09133 |               0       |
|   2014 | calibrated_ensemble_v1    | none                  | Netherlands |                  0.04668 |                0.04668 |               0       |
|   2014 | regularized_wc_poisson_v1 | none                  | Brazil      |                  0.21485 |                0.21485 |               0       |
|   2014 | regularized_wc_poisson_v1 | none                  | Germany     |                  0.14765 |                0.14765 |               0       |
|   2014 | regularized_wc_poisson_v1 | none                  | Spain       |                  0.10701 |                0.10701 |               0       |
|   2014 | regularized_wc_poisson_v1 | none                  | Argentina   |                  0.10355 |                0.10355 |               0       |
|   2014 | regularized_wc_poisson_v1 | none                  | Netherlands |                  0.03953 |                0.03953 |               0       |
|   2018 | baseline_v2               | none                  | Belgium     |                  0.08012 |                0.08581 |               0.00569 |
|   2018 | baseline_v2               | none                  | France      |                  0.02969 |                0.02836 |              -0.00133 |
|   2018 | baseline_v2               | none                  | Croatia     |                  0.00951 |                0.01116 |               0.00165 |
|   2018 | baseline_v2               | none                  | England     |                  0.0091  |                0.00904 |              -6e-05   |
|   2018 | team_strength_v1          | none                  | Belgium     |                  0.08012 |                0.08581 |               0.00569 |
|   2018 | team_strength_v1          | none                  | France      |                  0.02969 |                0.02836 |              -0.00133 |
|   2018 | team_strength_v1          | none                  | Croatia     |                  0.00951 |                0.01116 |               0.00165 |
|   2018 | team_strength_v1          | none                  | England     |                  0.0091  |                0.00904 |              -6e-05   |
|   2018 | calibrated_ensemble_v1    | none                  | Belgium     |                  0.08994 |                0.09017 |               0.00023 |
|   2018 | calibrated_ensemble_v1    | none                  | France      |                  0.04485 |                0.0429  |              -0.00195 |
|   2018 | calibrated_ensemble_v1    | none                  | Croatia     |                  0.02058 |                0.02181 |               0.00123 |
|   2018 | calibrated_ensemble_v1    | none                  | England     |                  0.01914 |                0.01745 |              -0.00169 |
|   2018 | regularized_wc_poisson_v1 | none                  | Belgium     |                  0.07455 |                0.0694  |              -0.00515 |
|   2018 | regularized_wc_poisson_v1 | none                  | France      |                  0.03194 |                0.03062 |              -0.00132 |
|   2018 | regularized_wc_poisson_v1 | none                  | Croatia     |                  0.0267  |                0.02768 |               0.00098 |
|   2018 | regularized_wc_poisson_v1 | none                  | England     |                  0.02013 |                0.01692 |              -0.00321 |
|   2022 | baseline_v2               | none                  | Argentina   |                  0.09989 |                0.08758 |              -0.01231 |
|   2022 | baseline_v2               | none                  | Belgium     |                  0.03994 |                0.04046 |               0.00052 |
|   2022 | baseline_v2               | none                  | Morocco     |                  0.01532 |                0.02059 |               0.00527 |
|   2022 | baseline_v2               | none                  | France      |                  0.01142 |                0.01109 |              -0.00033 |
|   2022 | baseline_v2               | none                  | Croatia     |                  0.00117 |                0.0012  |               3e-05   |
|   2022 | team_strength_v1          | none                  | Argentina   |                  0.09989 |                0.08758 |              -0.01231 |
|   2022 | team_strength_v1          | none                  | Belgium     |                  0.03994 |                0.04046 |               0.00052 |
|   2022 | team_strength_v1          | none                  | Morocco     |                  0.01532 |                0.02059 |               0.00527 |
|   2022 | team_strength_v1          | none                  | France      |                  0.01142 |                0.01109 |              -0.00033 |
|   2022 | team_strength_v1          | none                  | Croatia     |                  0.00117 |                0.0012  |               3e-05   |
|   2022 | calibrated_ensemble_v1    | none                  | Argentina   |                  0.10679 |                0.09668 |              -0.01011 |
|   2022 | calibrated_ensemble_v1    | none                  | Belgium     |                  0.06613 |                0.05986 |              -0.00627 |
|   2022 | calibrated_ensemble_v1    | none                  | Morocco     |                  0.03028 |                0.03468 |               0.0044  |
|   2022 | calibrated_ensemble_v1    | none                  | France      |                  0.02567 |                0.02313 |              -0.00254 |
|   2022 | calibrated_ensemble_v1    | none                  | Croatia     |                  0.00583 |                0.00547 |              -0.00036 |
|   2022 | regularized_wc_poisson_v1 | none                  | Belgium     |                  0.05507 |                0.05154 |              -0.00353 |
|   2022 | regularized_wc_poisson_v1 | none                  | Argentina   |                  0.04641 |                0.03986 |              -0.00655 |
|   2022 | regularized_wc_poisson_v1 | none                  | France      |                  0.03475 |                0.03238 |              -0.00237 |
|   2022 | regularized_wc_poisson_v1 | none                  | Morocco     |                  0.03443 |                0.04399 |               0.00956 |
|   2022 | regularized_wc_poisson_v1 | none                  | Croatia     |                  0.00246 |                0.00229 |              -0.00017 |

## Interpretation Notes

- Missing FIFA ranking files cause FIFA source variants to skip; no values were invented.
- Belgium/Morocco/France/Spain/Argentina/Germany sensitivity can only be judged for sources with completed stage outputs.
- If only `internal_rating` and `none` complete, FIFA rank/points cannot yet be judged.
