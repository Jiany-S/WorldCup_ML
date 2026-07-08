# Training Universe Model Comparison

The final default is the filtered/weighted FIFA-relevant training universe. The broad historical model is retained as an opt-in comparison by setting `training_universe.enabled: false` and rerunning the same config.

## Metrics

| model                                   | model_variant                       | log_loss           | brier              | rps                |
|:----------------------------------------|:------------------------------------|:-------------------|:-------------------|:-------------------|
| broad historical model                  | regularized_poisson_v1_broad_opt_in |                    |                    |                    |
| filtered/weighted FIFA senior men model | regularized_poisson_v1              | 0.7812921629464121 | 0.4535803210827775 | 0.1437691786567212 |
| baseline_v2                             | baseline_v2                         | 0.901576427266844  | 0.532588340408104  | 0.1805290923243795 |
| baseline_v1                             | baseline_v1                         | 0.9332289964170452 | 0.5523210622897639 | 0.1899814183971406 |

## Champion Top 15 by Model

| model_variant          |   rank | team                   |   champion_rate |
|:-----------------------|-------:|:-----------------------|----------------:|
| baseline_v1            |      1 | Morocco                |         0.08375 |
| baseline_v1            |      2 | England                |         0.079   |
| baseline_v1            |      3 | Iran                   |         0.07585 |
| baseline_v1            |      4 | Spain                  |         0.0748  |
| baseline_v1            |      5 | Argentina              |         0.0714  |
| baseline_v1            |      6 | Portugal               |         0.0701  |
| baseline_v1            |      7 | Brazil                 |         0.06925 |
| baseline_v1            |      8 | Belgium                |         0.0547  |
| baseline_v1            |      9 | Senegal                |         0.04675 |
| baseline_v1            |     10 | Algeria                |         0.04485 |
| baseline_v1            |     11 | Japan                  |         0.0389  |
| baseline_v1            |     12 | France                 |         0.03425 |
| baseline_v1            |     13 | Australia              |         0.022   |
| baseline_v1            |     14 | Germany                |         0.0199  |
| baseline_v1            |     15 | Netherlands            |         0.0179  |
| baseline_v2            |      1 | Argentina              |         0.181   |
| baseline_v2            |      2 | Morocco                |         0.11695 |
| baseline_v2            |      3 | Belgium                |         0.09075 |
| baseline_v2            |      4 | Portugal               |         0.08475 |
| baseline_v2            |      5 | Spain                  |         0.08195 |
| baseline_v2            |      6 | Brazil                 |         0.06545 |
| baseline_v2            |      7 | England                |         0.05435 |
| baseline_v2            |      8 | Iran                   |         0.05155 |
| baseline_v2            |      9 | Germany                |         0.05125 |
| baseline_v2            |     10 | France                 |         0.04425 |
| baseline_v2            |     11 | Japan                  |         0.0297  |
| baseline_v2            |     12 | Algeria                |         0.02885 |
| baseline_v2            |     13 | Senegal                |         0.0207  |
| baseline_v2            |     14 | Ivory Coast            |         0.01755 |
| baseline_v2            |     15 | Norway                 |         0.0096  |
| regularized_poisson_v1 |      1 | Norway                 |         0.0847  |
| regularized_poisson_v1 |      2 | Japan                  |         0.0666  |
| regularized_poisson_v1 |      3 | Ecuador                |         0.0473  |
| regularized_poisson_v1 |      4 | Canada                 |         0.0452  |
| regularized_poisson_v1 |      5 | Paraguay               |         0.0449  |
| regularized_poisson_v1 |      6 | New Zealand            |         0.0414  |
| regularized_poisson_v1 |      7 | Morocco                |         0.0398  |
| regularized_poisson_v1 |      8 | Switzerland            |         0.03275 |
| regularized_poisson_v1 |      9 | Ivory Coast            |         0.0321  |
| regularized_poisson_v1 |     10 | England                |         0.0318  |
| regularized_poisson_v1 |     11 | Australia              |         0.03025 |
| regularized_poisson_v1 |     12 | Bosnia and Herzegovina |         0.028   |
| regularized_poisson_v1 |     13 | Colombia               |         0.02635 |
| regularized_poisson_v1 |     14 | Argentina              |         0.02535 |
| regularized_poisson_v1 |     15 | Germany                |         0.02505 |

## Selected Model Champion vs Pairwise Top 15

| team                   |   qualify_rate |   reach_round_of_16_rate |   reach_quarter_final_rate |   reach_semi_final_rate |   reach_final_rate |   champion_rate |   champion_given_final |   final_given_semifinal |   semifinal_given_quarterfinal |   average_opponent_strength_faced |   average_knockout_path_difficulty |   pairwise_strength_rank |   pairwise_strength_score |   strength_value |   champion_rank |   champion_minus_pairwise_rank |   path_difficulty_rank |   path_advantage_score |   tournament_path_advantage_score |
|:-----------------------|---------------:|-------------------------:|---------------------------:|------------------------:|-------------------:|----------------:|-----------------------:|------------------------:|-------------------------------:|----------------------------------:|-----------------------------------:|-------------------------:|--------------------------:|-----------------:|----------------:|-------------------------------:|-----------------------:|-----------------------:|----------------------------------:|
| Norway                 |        0.95215 |                  0.58835 |                    0.35905 |                 0.22055 |            0.13795 |         0.0847  |               0.613991 |                0.625482 |                       0.61426  |                          1218.84  |                            864.57  |                        4 |                  1.68543  |         1.68543  |               1 |                             -3 |                     15 |              -113.579  |                         -113.579  |
| Japan                  |        0.96885 |                  0.5707  |                    0.345   |                 0.19555 |            0.11455 |         0.0666  |               0.581405 |                0.585784 |                       0.566812 |                          1171.79  |                            503.003 |                        7 |                  1.63857  |         1.63857  |               2 |                             -5 |                     43 |               247.988  |                          247.988  |
| Ecuador                |        0.957   |                  0.53625 |                    0.29135 |                 0.15785 |            0.0889  |         0.0473  |               0.532058 |                0.563193 |                       0.541788 |                          1142.75  |                            897.343 |                        5 |                  1.68315  |         1.68315  |               3 |                             -2 |                      8 |              -146.352  |                         -146.352  |
| Canada                 |        0.98095 |                  0.5532  |                    0.29925 |                 0.1654  |            0.0875  |         0.0452  |               0.516571 |                0.529021 |                       0.552715 |                          1172.84  |                            855.581 |                       15 |                  1.26512  |         1.26512  |               4 |                            -11 |                     17 |              -104.59   |                         -104.59   |
| Paraguay               |        0.7983  |                  0.44165 |                    0.2577  |                 0.14615 |            0.0826  |         0.0449  |               0.543584 |                0.565173 |                       0.567132 |                          1903     |                            774.032 |                       20 |               1919        |      1919        |               5 |                            -15 |                     27 |               -23.0412 |                          -23.0412 |
| New Zealand            |        0.56565 |                  0.32865 |                    0.19865 |                 0.1188  |            0.06955 |         0.0414  |               0.595255 |                0.585438 |                       0.598037 |                          1252.3   |                            971.183 |                       40 |               1733        |      1733        |               6 |                            -34 |                      3 |              -220.192  |                         -220.192  |
| Morocco                |        0.9229  |                  0.49655 |                    0.2691  |                 0.1401  |            0.07665 |         0.0398  |               0.519243 |                0.547109 |                       0.520624 |                          1190.85  |                            517.628 |                       11 |                  1.38667  |         1.38667  |               7 |                             -4 |                     41 |               233.362  |                          233.362  |
| Switzerland            |        0.9882  |                  0.51715 |                    0.26045 |                 0.13495 |            0.0675  |         0.03275 |               0.485185 |                0.500185 |                       0.518142 |                           522.259 |                            865.741 |                       18 |               1953        |      1953        |               8 |                            -10 |                     14 |              -114.75   |                         -114.75   |
| Ivory Coast            |        0.67185 |                  0.3756  |                    0.2032  |                 0.1107  |            0.06025 |         0.0321  |               0.53278  |                0.544264 |                       0.544783 |                           538.311 |                            837.157 |                       32 |               1815        |      1815        |               9 |                            -23 |                     19 |               -86.1667 |                          -86.1667 |
| England                |        0.98535 |                  0.52    |                    0.2705  |                 0.13175 |            0.0653  |         0.0318  |               0.486983 |                0.495636 |                       0.487061 |                          1162.38  |                            815.469 |                        3 |                  1.8182   |         1.8182   |              10 |                              7 |                     21 |               -64.4788 |                          -64.4788 |
| Australia              |        0.7196  |                  0.37615 |                    0.20565 |                 0.10895 |            0.05785 |         0.03025 |               0.522904 |                0.530978 |                       0.529784 |                          1908     |                            790.804 |                       23 |               1904        |      1904        |              11 |                            -12 |                     25 |               -39.8134 |                          -39.8134 |
| Bosnia and Herzegovina |        0.5976  |                  0.3265  |                    0.18335 |                 0.10415 |            0.05225 |         0.028   |               0.535885 |                0.50168  |                       0.568039 |                          1173.09  |                           1190.51  |                       22 |                  0.511521 |         0.511521 |              12 |                            -10 |                      1 |              -439.521  |                         -439.521  |
| Colombia               |        0.9358  |                  0.4985  |                    0.24075 |                 0.1173  |            0.05505 |         0.02635 |               0.478656 |                0.469309 |                       0.487227 |                          1196.13  |                            775.86  |                        6 |                  1.66539  |         1.66539  |              13 |                              7 |                     26 |               -24.8697 |                          -24.8697 |
| Argentina              |        0.9856  |                  0.5001  |                    0.23945 |                 0.1162  |            0.0536  |         0.02535 |               0.472948 |                0.461274 |                       0.485279 |                           593.014 |                            685.098 |                        2 |                  1.86292  |         1.86292  |              14 |                             12 |                     31 |                65.8929 |                           65.8929 |
| Germany                |        0.94    |                  0.4696  |                    0.2272  |                 0.10845 |            0.05385 |         0.02505 |               0.465181 |                0.496542 |                       0.477333 |                          1142.89  |                            875.703 |                       16 |                  1.24863  |         1.24863  |              15 |                             -1 |                     12 |              -124.712  |                         -124.712  |

## Suspicion Flags

| flag                                 | team                             | severity   | details                                |
|:-------------------------------------|:---------------------------------|:-----------|:---------------------------------------|
| low_champion_pairwise_top10_overlap  | nan                              | warning    | overlap=4/10                           |
| high_champion_outside_top25_strength | New Zealand                      | warning    | champion_rate=0.0414; strength_rank=40 |
| high_champion_outside_top25_strength | Ivory Coast                      | warning    | champion_rate=0.0321; strength_rank=32 |
| high_champion_outside_top30_strength | New Zealand                      | warning    | champion_rate=0.0414; strength_rank=40 |
| high_champion_outside_top30_strength | Ivory Coast                      | warning    | champion_rate=0.0321; strength_rank=32 |
| high_champion_outside_top30_strength | Democratic Republic of the Congo | warning    | champion_rate=0.0218; strength_rank=37 |
| high_champion_given_final_non_elite  | New Zealand                      | warning    | champion_given_final=0.5953            |
| large_model_disagreement             | Argentina                        | info       | champion_rate_spread=0.1556            |
| large_model_disagreement             | Morocco                          | info       | champion_rate_spread=0.0771            |
| large_model_disagreement             | Norway                           | info       | champion_rate_spread=0.0751            |
| large_model_disagreement             | Portugal                         | info       | champion_rate_spread=0.0747            |
| large_model_disagreement             | Belgium                          | info       | champion_rate_spread=0.0735            |