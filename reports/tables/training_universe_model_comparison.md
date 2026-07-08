# Training Universe Model Comparison

The final default is the filtered/weighted FIFA-relevant training universe. The broad historical model is retained as an opt-in comparison by setting `training_universe.enabled: false` and rerunning the same config.

## Metrics

| model                                   | model_variant                       | log_loss           | brier              | rps                 |
|:----------------------------------------|:------------------------------------|:-------------------|:-------------------|:--------------------|
| broad historical model                  | regularized_poisson_v1_broad_opt_in |                    |                    |                     |
| filtered/weighted FIFA senior men model | regularized_poisson_v1              | 0.7794002698083341 | 0.4529950523308828 | 0.14302470325805414 |
| baseline_v2                             | baseline_v2                         | 0.901576427266844  | 0.532588340408104  | 0.18052909232437955 |
| baseline_v1                             | baseline_v1                         | 0.9332289964170452 | 0.5523210622897639 | 0.18998141839714067 |

## Champion Top 15 by Model

| model_variant          |   rank | team        |   champion_rate |
|:-----------------------|-------:|:------------|----------------:|
| baseline_v1            |      1 | Morocco     |         0.0748  |
| baseline_v1            |      2 | Spain       |         0.06645 |
| baseline_v1            |      3 | Iran        |         0.06545 |
| baseline_v1            |      4 | England     |         0.0633  |
| baseline_v1            |      5 | Argentina   |         0.06315 |
| baseline_v1            |      6 | Portugal    |         0.06255 |
| baseline_v1            |      7 | Brazil      |         0.06125 |
| baseline_v1            |      8 | Belgium     |         0.05065 |
| baseline_v1            |      9 | Algeria     |         0.0438  |
| baseline_v1            |     10 | Senegal     |         0.0429  |
| baseline_v1            |     11 | Japan       |         0.0397  |
| baseline_v1            |     12 | France      |         0.033   |
| baseline_v1            |     13 | Australia   |         0.0259  |
| baseline_v1            |     14 | Germany     |         0.02235 |
| baseline_v1            |     15 | Egypt       |         0.0218  |
| baseline_v2            |      1 | Argentina   |         0.14575 |
| baseline_v2            |      2 | Morocco     |         0.10505 |
| baseline_v2            |      3 | Belgium     |         0.082   |
| baseline_v2            |      4 | Portugal    |         0.08075 |
| baseline_v2            |      5 | Spain       |         0.07345 |
| baseline_v2            |      6 | Brazil      |         0.06325 |
| baseline_v2            |      7 | Iran        |         0.05295 |
| baseline_v2            |      8 | Germany     |         0.05185 |
| baseline_v2            |      9 | England     |         0.0509  |
| baseline_v2            |     10 | France      |         0.0457  |
| baseline_v2            |     11 | Japan       |         0.0346  |
| baseline_v2            |     12 | Algeria     |         0.0335  |
| baseline_v2            |     13 | Senegal     |         0.0247  |
| baseline_v2            |     14 | Ivory Coast |         0.0175  |
| baseline_v2            |     15 | Norway      |         0.01435 |
| regularized_poisson_v1 |      1 | Spain       |         0.1917  |
| regularized_poisson_v1 |      2 | Argentina   |         0.134   |
| regularized_poisson_v1 |      3 | France      |         0.0684  |
| regularized_poisson_v1 |      4 | England     |         0.0673  |
| regularized_poisson_v1 |      5 | Colombia    |         0.05625 |
| regularized_poisson_v1 |      6 | Brazil      |         0.05    |
| regularized_poisson_v1 |      7 | Ecuador     |         0.04575 |
| regularized_poisson_v1 |      8 | Portugal    |         0.03925 |
| regularized_poisson_v1 |      9 | Norway      |         0.03885 |
| regularized_poisson_v1 |     10 | Japan       |         0.032   |
| regularized_poisson_v1 |     11 | Germany     |         0.02905 |
| regularized_poisson_v1 |     12 | Mexico      |         0.02515 |
| regularized_poisson_v1 |     13 | Morocco     |         0.02205 |
| regularized_poisson_v1 |     14 | Netherlands |         0.02175 |
| regularized_poisson_v1 |     15 | Switzerland |         0.0207  |

## Selected Model Champion vs Pairwise Top 15

| team        |   qualify_rate |   reach_round_of_16_rate |   reach_quarter_final_rate |   reach_semi_final_rate |   reach_final_rate |   champion_rate |   champion_given_final |   final_given_semifinal |   semifinal_given_quarterfinal |   average_opponent_strength_faced |   average_knockout_path_difficulty |   pairwise_strength_rank |   pairwise_strength_score |   strength_value |   champion_rank |   champion_minus_pairwise_rank |   path_difficulty_rank |   path_advantage_score |   tournament_path_advantage_score |
|:------------|---------------:|-------------------------:|---------------------------:|------------------------:|-------------------:|----------------:|-----------------------:|------------------------:|-------------------------------:|----------------------------------:|-----------------------------------:|-------------------------:|--------------------------:|-----------------:|----------------:|-------------------------------:|-----------------------:|-----------------------:|----------------------------------:|
| Spain       |        0.99115 |                  0.7321  |                    0.5345  |                 0.4108  |            0.28295 |         0.1917  |               0.677505 |                0.688778 |                       0.768569 |                          1117.43  |                            554.899 |                        1 |                   2.07169 |          2.07169 |               1 |                              0 |                     40 |               196.542  |                          196.542  |
| Argentina   |        0.96085 |                  0.6326  |                    0.46855 |                 0.32785 |            0.2163  |         0.134   |               0.61951  |                0.659753 |                       0.699712 |                           593.018 |                            696.41  |                        2 |                   1.93214 |          1.93214 |               2 |                              0 |                     30 |                55.0309 |                           55.0309 |
| France      |        0.9052  |                  0.6128  |                    0.39275 |                 0.23015 |            0.1258  |         0.0684  |               0.54372  |                0.5466   |                       0.585996 |                          1218.83  |                            798.605 |                        3 |                   1.68216 |          1.68216 |               3 |                              0 |                     22 |               -47.1638 |                          -47.1638 |
| England     |        0.94795 |                  0.6053  |                    0.3748  |                 0.2314  |            0.1259  |         0.0673  |               0.534551 |                0.54408  |                       0.617396 |                          1162.41  |                            759.525 |                        4 |                   1.65662 |          1.65662 |               4 |                              0 |                     25 |                -8.0847 |                           -8.0847 |
| Colombia    |        0.89395 |                  0.57635 |                    0.3391  |                 0.19445 |            0.1076  |         0.05625 |               0.52277  |                0.553356 |                       0.57343  |                          1196.18  |                            735.569 |                        5 |                   1.61773 |          1.61773 |               5 |                              0 |                     27 |                15.8722 |                           15.8722 |
| Brazil      |        0.91095 |                  0.5596  |                    0.32915 |                 0.1874  |            0.09665 |         0.05    |               0.517331 |                0.515742 |                       0.569345 |                          1190.79  |                            546.893 |                        6 |                   1.59812 |          1.59812 |               6 |                              0 |                     42 |               204.548  |                          204.548  |
| Ecuador     |        0.9152  |                  0.54605 |                    0.31955 |                 0.17805 |            0.0916  |         0.04575 |               0.499454 |                0.514462 |                       0.55719  |                          1142.81  |                            827.064 |                        8 |                   1.52125 |          1.52125 |               7 |                             -1 |                     17 |               -75.6228 |                          -75.6228 |
| Portugal    |        0.86585 |                  0.53345 |                    0.29405 |                 0.16155 |            0.086   |         0.03925 |               0.456395 |                0.532343 |                       0.549396 |                          1196.21  |                            801.608 |                        7 |                   1.52794 |          1.52794 |               8 |                              1 |                     21 |               -50.1672 |                          -50.1672 |
| Norway      |        0.84745 |                  0.51605 |                    0.3073  |                 0.1612  |            0.0788  |         0.03885 |               0.49302  |                0.488834 |                       0.524569 |                          1218.89  |                            805.907 |                        9 |                   1.48453 |          1.48453 |               9 |                              0 |                     20 |               -54.4664 |                          -54.4664 |
| Japan       |        0.899   |                  0.49265 |                    0.2669  |                 0.1395  |            0.06715 |         0.032   |               0.476545 |                0.481362 |                       0.522668 |                          1171.79  |                            521.895 |                       10 |                   1.47629 |          1.47629 |              10 |                              0 |                     43 |               229.546  |                          229.546  |
| Germany     |        0.8938  |                  0.50325 |                    0.28285 |                 0.14305 |            0.06525 |         0.02905 |               0.445211 |                0.456134 |                       0.505745 |                          1142.84  |                            851.729 |                       11 |                   1.41911 |          1.41911 |              11 |                              0 |                     12 |              -100.288  |                         -100.288  |
| Mexico      |        0.90405 |                  0.55115 |                    0.27455 |                 0.138   |            0.062   |         0.02515 |               0.405645 |                0.449275 |                       0.502641 |                          1182.25  |                            829.132 |                       14 |                   1.32878 |          1.32878 |              12 |                             -2 |                     16 |               -77.6913 |                          -77.6913 |
| Morocco     |        0.8342  |                  0.45475 |                    0.2304  |                 0.11495 |            0.05055 |         0.02205 |               0.436202 |                0.439756 |                       0.498915 |                          1190.87  |                            556.52  |                       12 |                   1.36933 |          1.36933 |              13 |                              1 |                     38 |               194.921  |                          194.921  |
| Netherlands |        0.86635 |                  0.4438  |                    0.225   |                 0.1111  |            0.047   |         0.02175 |               0.462766 |                0.423042 |                       0.493778 |                          1171.83  |                            507.12  |                       13 |                   1.36678 |          1.36678 |              14 |                              1 |                     47 |               244.321  |                          244.321  |
| Switzerland |        0.9463  |                  0.55845 |                    0.2451  |                 0.1155  |            0.0514  |         0.0207  |               0.402724 |                0.445022 |                       0.471236 |                           522.216 |                            830.493 |                       18 |                1953       |       1953       |              15 |                             -3 |                     15 |               -79.0525 |                          -79.0525 |

## Suspicion Flags

| flag                     | team      | severity   | details                     |
|:-------------------------|:----------|:-----------|:----------------------------|
| large_model_disagreement | Spain     | info       | champion_rate_spread=0.1253 |
| large_model_disagreement | Morocco   | info       | champion_rate_spread=0.0830 |
| large_model_disagreement | Argentina | info       | champion_rate_spread=0.0826 |
| large_model_disagreement | Belgium   | info       | champion_rate_spread=0.0675 |
| large_model_disagreement | Iran      | info       | champion_rate_spread=0.0594 |