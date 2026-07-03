# Team Strength Odds Calibration

Model-derived fair odds only. These are not bookmaker odds and use no betting-market data.

## Backtest Metrics

| model_variant | split_date | n_predictions | log_loss | brier_score | mean_absolute_goal_error | exact_score_accuracy | favorite_win_rate | upset_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v2 | 2024-01-01 | 1213 | 0.964330 | 0.565947 | 1.040303 | 0.110470 | 0.577906 | 0.182193 |
| sportmonks_enriched_v1 | 2024-01-01 | 1213 | 0.964330 | 0.565947 | 1.040303 | 0.110470 | 0.577906 | 0.182193 |
| team_strength_v1_fixed | 2024-01-01 | 1213 | 0.994293 | 0.576149 | 1.083673 | 0.103050 | 0.569662 | 0.190437 |
| team_strength_v1_learned | 2024-01-01 | 1213 | 1.036898 | 0.592412 | 1.137615 | 0.098928 | 0.567189 | 0.192910 |
| baseline_v2 | 2025-01-01 | 633 | 0.948843 | 0.551505 | 1.048187 | 0.082148 | 0.587678 | 0.181675 |
| sportmonks_enriched_v1 | 2025-01-01 | 633 | 0.948843 | 0.551505 | 1.048187 | 0.082148 | 0.587678 | 0.181675 |
| team_strength_v1_fixed | 2025-01-01 | 633 | 1.017054 | 0.567934 | 1.158857 | 0.094787 | 0.601896 | 0.167457 |
| team_strength_v1_learned | 2025-01-01 | 633 | 1.044159 | 0.577618 | 1.193985 | 0.099526 | 0.586098 | 0.183254 |
| baseline_v2 | 2026-01-01 | 151 | 0.942796 | 0.550692 | 0.925271 | 0.099338 | 0.569536 | 0.185430 |
| sportmonks_enriched_v1 | 2026-01-01 | 151 | 0.942796 | 0.550692 | 0.925271 | 0.099338 | 0.569536 | 0.185430 |
| team_strength_v1_fixed | 2026-01-01 | 151 | 0.966625 | 0.558661 | 0.982685 | 0.079470 | 0.569536 | 0.185430 |
| team_strength_v1_learned | 2026-01-01 | 151 | 0.994977 | 0.574077 | 0.995634 | 0.086093 | 0.562914 | 0.192053 |

## Prediction Calibration Summary

| model_variant | n_predictions | mean_predicted_favorite_probability | actual_favorite_win_rate | mean_predicted_draw_probability | actual_draw_rate | mean_predicted_upset_probability | actual_upset_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v2 | 1997 | 0.623807 | 0.580371 | 0.220606 | 0.237356 | 0.155587 | 0.182273 |
| sportmonks_enriched_v1 | 1997 | 0.623807 | 0.580371 | 0.220606 | 0.237356 | 0.155587 | 0.182273 |
| team_strength_v1_fixed | 1997 | 0.671688 | 0.579870 | 0.196469 | 0.237356 | 0.131843 | 0.182774 |
| team_strength_v1_learned | 1997 | 0.687468 | 0.572859 | 0.187978 | 0.237356 | 0.124554 | 0.189785 |

## Calibration Buckets

| model_variant | target | bucket | n | mean_predicted_probability | actual_rate | calibration_error |
| --- | --- | --- | --- | --- | --- | --- |
| baseline_v2 | favorite_win | (0.2, 0.3] | 9 | 0.294911 | 0.333333 | 0.038422 |
| baseline_v2 | favorite_win | (0.3, 0.4] | 239 | 0.369325 | 0.414226 | 0.044901 |
| baseline_v2 | favorite_win | (0.4, 0.5] | 370 | 0.449359 | 0.470270 | 0.020912 |
| baseline_v2 | favorite_win | (0.5, 0.6] | 350 | 0.546203 | 0.542857 | -0.003345 |
| baseline_v2 | favorite_win | (0.6, 0.7] | 322 | 0.649653 | 0.574534 | -0.075119 |
| baseline_v2 | favorite_win | (0.7, 0.8] | 292 | 0.750333 | 0.643836 | -0.106497 |
| baseline_v2 | favorite_win | (0.8, 0.9] | 238 | 0.844710 | 0.710084 | -0.134626 |
| baseline_v2 | favorite_win | (0.9, 1.0] | 177 | 0.949490 | 0.853107 | -0.096383 |
| sportmonks_enriched_v1 | favorite_win | (0.2, 0.3] | 9 | 0.294911 | 0.333333 | 0.038422 |
| sportmonks_enriched_v1 | favorite_win | (0.3, 0.4] | 239 | 0.369325 | 0.414226 | 0.044901 |
| sportmonks_enriched_v1 | favorite_win | (0.4, 0.5] | 370 | 0.449359 | 0.470270 | 0.020912 |
| sportmonks_enriched_v1 | favorite_win | (0.5, 0.6] | 350 | 0.546203 | 0.542857 | -0.003345 |
| sportmonks_enriched_v1 | favorite_win | (0.6, 0.7] | 322 | 0.649653 | 0.574534 | -0.075119 |
| sportmonks_enriched_v1 | favorite_win | (0.7, 0.8] | 292 | 0.750333 | 0.643836 | -0.106497 |
| sportmonks_enriched_v1 | favorite_win | (0.8, 0.9] | 238 | 0.844710 | 0.710084 | -0.134626 |
| sportmonks_enriched_v1 | favorite_win | (0.9, 1.0] | 177 | 0.949490 | 0.853107 | -0.096383 |
| team_strength_v1_fixed | favorite_win | (0.2, 0.3] | 6 | 0.284407 | 0.666667 | 0.382259 |
| team_strength_v1_fixed | favorite_win | (0.3, 0.4] | 183 | 0.368729 | 0.382514 | 0.013785 |
| team_strength_v1_fixed | favorite_win | (0.4, 0.5] | 302 | 0.447288 | 0.443709 | -0.003579 |
| team_strength_v1_fixed | favorite_win | (0.5, 0.6] | 311 | 0.553297 | 0.543408 | -0.009888 |
| team_strength_v1_fixed | favorite_win | (0.6, 0.7] | 283 | 0.646840 | 0.544170 | -0.102670 |
| team_strength_v1_fixed | favorite_win | (0.7, 0.8] | 272 | 0.748445 | 0.580882 | -0.167563 |
| team_strength_v1_fixed | favorite_win | (0.8, 0.9] | 321 | 0.851095 | 0.663551 | -0.187544 |
| team_strength_v1_fixed | favorite_win | (0.9, 1.0] | 319 | 0.956698 | 0.802508 | -0.154190 |
| team_strength_v1_learned | favorite_win | (0.2, 0.3] | 5 | 0.279480 | 0.200000 | -0.079480 |
| team_strength_v1_learned | favorite_win | (0.3, 0.4] | 161 | 0.368352 | 0.347826 | -0.020526 |
| team_strength_v1_learned | favorite_win | (0.4, 0.5] | 282 | 0.444676 | 0.468085 | 0.023409 |
| team_strength_v1_learned | favorite_win | (0.5, 0.6] | 306 | 0.554179 | 0.506536 | -0.047643 |
| team_strength_v1_learned | favorite_win | (0.6, 0.7] | 274 | 0.646808 | 0.540146 | -0.106662 |
| team_strength_v1_learned | favorite_win | (0.7, 0.8] | 277 | 0.750934 | 0.584838 | -0.166096 |
| team_strength_v1_learned | favorite_win | (0.8, 0.9] | 295 | 0.854056 | 0.620339 | -0.233717 |
| team_strength_v1_learned | favorite_win | (0.9, 1.0] | 397 | 0.957215 | 0.773300 | -0.183915 |
| baseline_v2 | draw | (-0.001, 0.1] | 254 | 0.053815 | 0.110236 | 0.056421 |
| baseline_v2 | draw | (0.1, 0.2] | 515 | 0.156481 | 0.225243 | 0.068761 |
| baseline_v2 | draw | (0.2, 0.3] | 845 | 0.250243 | 0.250888 | 0.000645 |
| baseline_v2 | draw | (0.3, 0.4] | 329 | 0.337058 | 0.313070 | -0.023988 |
| baseline_v2 | draw | (0.4, 0.5] | 48 | 0.434742 | 0.208333 | -0.226408 |
| baseline_v2 | draw | (0.5, 0.6] | 6 | 0.513126 | 0.833333 | 0.320207 |
| sportmonks_enriched_v1 | draw | (-0.001, 0.1] | 254 | 0.053815 | 0.110236 | 0.056421 |
| sportmonks_enriched_v1 | draw | (0.1, 0.2] | 515 | 0.156481 | 0.225243 | 0.068761 |
| sportmonks_enriched_v1 | draw | (0.2, 0.3] | 845 | 0.250243 | 0.250888 | 0.000645 |
| sportmonks_enriched_v1 | draw | (0.3, 0.4] | 329 | 0.337058 | 0.313070 | -0.023988 |
| sportmonks_enriched_v1 | draw | (0.4, 0.5] | 48 | 0.434742 | 0.208333 | -0.226408 |
| sportmonks_enriched_v1 | draw | (0.5, 0.6] | 6 | 0.513126 | 0.833333 | 0.320207 |
| team_strength_v1_fixed | draw | (-0.001, 0.1] | 431 | 0.047934 | 0.134571 | 0.086637 |
| team_strength_v1_fixed | draw | (0.1, 0.2] | 521 | 0.150864 | 0.255278 | 0.104414 |
| team_strength_v1_fixed | draw | (0.2, 0.3] | 730 | 0.250495 | 0.260274 | 0.009779 |
| team_strength_v1_fixed | draw | (0.3, 0.4] | 270 | 0.334252 | 0.300000 | -0.034252 |
| team_strength_v1_fixed | draw | (0.4, 0.5] | 42 | 0.438881 | 0.238095 | -0.200786 |
| team_strength_v1_fixed | draw | (0.5, 0.6] | 3 | 0.515292 | 0.666667 | 0.151374 |
| team_strength_v1_learned | draw | (-0.001, 0.1] | 521 | 0.046863 | 0.165067 | 0.118205 |
| team_strength_v1_learned | draw | (0.1, 0.2] | 480 | 0.152433 | 0.245833 | 0.093401 |
| team_strength_v1_learned | draw | (0.2, 0.3] | 708 | 0.249838 | 0.258475 | 0.008637 |
| team_strength_v1_learned | draw | (0.3, 0.4] | 245 | 0.334183 | 0.306122 | -0.028060 |
| team_strength_v1_learned | draw | (0.4, 0.5] | 40 | 0.437959 | 0.250000 | -0.187959 |
| team_strength_v1_learned | draw | (0.5, 0.6] | 3 | 0.510231 | 0.666667 | 0.156435 |
| baseline_v2 | upset | (-0.001, 0.1] | 749 | 0.048452 | 0.108144 | 0.059693 |
| baseline_v2 | upset | (0.1, 0.2] | 553 | 0.148052 | 0.180832 | 0.032779 |
| baseline_v2 | upset | (0.2, 0.3] | 464 | 0.247697 | 0.239224 | -0.008473 |
| baseline_v2 | upset | (0.3, 0.4] | 231 | 0.335984 | 0.311688 | -0.024296 |
| sportmonks_enriched_v1 | upset | (-0.001, 0.1] | 749 | 0.048452 | 0.108144 | 0.059693 |
| sportmonks_enriched_v1 | upset | (0.1, 0.2] | 553 | 0.148052 | 0.180832 | 0.032779 |
| sportmonks_enriched_v1 | upset | (0.2, 0.3] | 464 | 0.247697 | 0.239224 | -0.008473 |
| sportmonks_enriched_v1 | upset | (0.3, 0.4] | 231 | 0.335984 | 0.311688 | -0.024296 |
| team_strength_v1_fixed | upset | (-0.001, 0.1] | 950 | 0.040257 | 0.112632 | 0.072374 |
| team_strength_v1_fixed | upset | (0.1, 0.2] | 498 | 0.146405 | 0.192771 | 0.046366 |
| team_strength_v1_fixed | upset | (0.2, 0.3] | 352 | 0.246505 | 0.255682 | 0.009177 |
| team_strength_v1_fixed | upset | (0.3, 0.4] | 197 | 0.331814 | 0.365482 | 0.033668 |
| team_strength_v1_learned | upset | (-0.001, 0.1] | 1002 | 0.037144 | 0.119760 | 0.082617 |
| team_strength_v1_learned | upset | (0.1, 0.2] | 475 | 0.144025 | 0.225263 | 0.081238 |
| team_strength_v1_learned | upset | (0.2, 0.3] | 345 | 0.246124 | 0.255072 | 0.008948 |
| team_strength_v1_learned | upset | (0.3, 0.4] | 175 | 0.332518 | 0.365714 | 0.033196 |

## Implied Fair Odds Examples

| fixture_id | team_a | team_b | p_team_a_win | p_draw | p_team_b_win | fair_decimal_team_a | fair_decimal_draw | fair_decimal_team_b | fair_american_team_a | fair_american_draw | fair_american_team_b | with_margin_decimal_team_a | with_margin_decimal_draw | with_margin_decimal_team_b | model_variant | margin_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| m001_group_a | Mexico | South Africa | 0.332121 | 0.316359 | 0.351520 | 3.010949 | 3.160965 | 2.844791 | 201 | 216 | 184 | 2.840518 | 2.982043 | 2.683765 | baseline_v1 | 6.000000 |
| m002_group_a | South Korea | Czech Republic | 0.450316 | 0.255828 | 0.293856 | 2.220663 | 3.908872 | 3.403031 | 122 | 291 | 240 | 2.094965 | 3.687615 | 3.210406 | baseline_v1 | 6.000000 |
| m003_group_b | Canada | Bosnia and Herzegovina | 0.612340 | 0.216083 | 0.171577 | 1.633079 | 4.627858 | 5.828285 | -158 | 363 | 483 | 1.540641 | 4.365903 | 5.498382 | baseline_v1 | 6.000000 |
| m004_group_d | United States | Paraguay | 0.645686 | 0.223698 | 0.130615 | 1.548739 | 4.470305 | 7.656077 | -182 | 347 | 666 | 1.461075 | 4.217269 | 7.222714 | baseline_v1 | 6.000000 |
| m005_group_c | Haiti | Scotland | 0.509323 | 0.217211 | 0.273466 | 1.963392 | 4.603818 | 3.656757 | -104 | 360 | 266 | 1.852257 | 4.343224 | 3.449770 | baseline_v1 | 6.000000 |
| m006_group_d | Australia | Turkey | 0.511532 | 0.242734 | 0.245734 | 1.954911 | 4.119742 | 4.069441 | -105 | 312 | 307 | 1.844255 | 3.886549 | 3.839095 | baseline_v1 | 6.000000 |
| m007_group_c | Brazil | Morocco | 0.301964 | 0.351906 | 0.346130 | 3.311654 | 2.841669 | 2.889086 | 231 | 184 | 189 | 3.124202 | 2.680820 | 2.725553 | baseline_v1 | 6.000000 |
| m008_group_b | Qatar | Switzerland | 0.276410 | 0.243909 | 0.479681 | 3.617817 | 4.099887 | 2.084719 | 262 | 310 | 108 | 3.413035 | 3.867818 | 1.966716 | baseline_v1 | 6.000000 |
| m009_group_e | Ivory Coast | Ecuador | 0.472327 | 0.299002 | 0.228672 | 2.117179 | 3.344464 | 4.373080 | 112 | 234 | 337 | 1.997338 | 3.155155 | 4.125548 | baseline_v1 | 6.000000 |
| m010_group_e | Germany | Curaçao | 0.494345 | 0.218476 | 0.287179 | 2.022879 | 4.577166 | 3.482144 | 102 | 358 | 248 | 1.908377 | 4.318081 | 3.285042 | baseline_v1 | 6.000000 |

## Caveat

Bookmaker odds also include margin, market/liability movement, injury and news adjustments, and trader risk. This project estimates calibrated true probabilities and converts them to model-derived fair odds.
