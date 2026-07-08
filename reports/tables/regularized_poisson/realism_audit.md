# Regularized Poisson Realism Audit

Diagnostic only. No bookmaker, betting-market, implied-odds, or odds-derived data is used.

## Top Champion vs Pairwise Strength Gaps

| team           |   champion_rate |   champion_rank |   pairwise_strength_score |   pairwise_strength_rank |   champion_minus_pairwise_rank |   attack_param |   defense_param |   combined_strength_param |   attack_z |   defense_z |   combined_z |   path_advantage_score |   average_knockout_path_difficulty |   feature_coverage_score | flags             | likely_driver       |
|:---------------|----------------:|----------------:|--------------------------:|-------------------------:|-------------------------------:|---------------:|----------------:|--------------------------:|-----------:|------------:|-------------:|-----------------------:|-----------------------------------:|-------------------------:|:------------------|:--------------------|
| France         |         0.00565 |              44 |                  1.5099   |                        9 |                             35 |    -0.201302   |      -0.256763  |               -0.458065   | -1.44492   |   -1.34965  |   -2.00224   |               -95.3137 |                            846.304 |                 1.5099   |                   | model_strength      |
| Portugal       |         0.0101  |              36 |                  1.38963  |                       10 |                             26 |    -0.0438338  |      -0.248545  |               -0.292378   | -0.314634  |   -1.30645  |   -1.27801   |               -61.3063 |                            812.297 |                 1.38963  |                   | model_strength      |
| Spain          |         0.0168  |              23 |                  2.13025  |                        1 |                             22 |    -0.0356317  |      -0.155293  |               -0.190925   | -0.255761  |   -0.81628  |   -0.834547  |               226.45   |                            524.54  |                 2.13025  |                   | model_strength      |
| Brazil         |         0.0149  |              25 |                  1.53692  |                        8 |                             17 |    -0.0474136  |      -0.115283  |               -0.162696   | -0.34033   |   -0.605972 |   -0.711159  |               251.234  |                            499.757 |                 1.53692  |                   | model_strength      |
| Iran           |         0.01005 |              37 |                  0.894363 |                       20 |                             17 |    -0.127793   |      -0.120558  |               -0.248351   | -0.917284  |   -0.6337   |   -1.08556   |              -177.102  |                            928.093 |                 0.894363 |                   | not_high_champion   |
| Croatia        |         0.01025 |              34 |                  1.14338  |                       17 |                             17 |    -0.149935   |      -0.167772  |               -0.317707   | -1.07622   |   -0.881875 |   -1.38872   |                43.4111 |                            707.58  |                 1.14338  |                   | path_advantage      |
| Netherlands    |         0.0118  |              28 |                  1.35681  |                       13 |                             15 |    -0.00199328 |      -0.214687  |               -0.21668    | -0.0143075 |   -1.12848  |   -0.947128  |               310.22   |                            440.771 |                 1.35681  |                   | path_advantage      |
| Argentina      |         0.02535 |              14 |                  1.86292  |                        2 |                             12 |    -0.198921   |       0.0963243 |               -0.102596   | -1.42783   |    0.506318 |   -0.448457  |                65.8929 |                            685.098 |                 1.86292  |                   | model_strength      |
| Mexico         |         0.01535 |              24 |                  1.28977  |                       14 |                             10 |    -0.125307   |      -0.03081   |               -0.156117   | -0.899442  |   -0.161949 |   -0.682401  |              -142.692  |                            893.683 |                 1.28977  |                   | not_high_champion   |
| Czech Republic |         0.01155 |              29 |                  0.615851 |                       21 |                              8 |    -0.00792513 |      -0.151493  |               -0.159418   | -0.0568857 |   -0.796307 |   -0.69683   |              -169.938  |                            920.929 |                 0.615851 |                   | not_high_champion   |
| Colombia       |         0.02635 |              13 |                  1.66539  |                        6 |                              7 |     0.0324298  |      -0.0965217 |               -0.0640919  |  0.232778  |   -0.507356 |   -0.280151  |               -24.8697 |                            775.86  |                 1.66539  |                   | model_strength      |
| England        |         0.0318  |              10 |                  1.8182   |                        3 |                              7 |    -0.139648   |       0.152976  |                0.0133287  | -1.00238   |    0.804104 |    0.0582607 |               -64.4788 |                            815.469 |                 1.8182   |                   | model_strength      |
| Uruguay        |         0.02135 |              19 |                  1.37957  |                       12 |                              7 |    -0.198551   |       0.107774  |               -0.0907767  | -1.42518   |    0.566504 |   -0.396792  |               240.771  |                            510.219 |                 1.37957  |                   | path_advantage      |
| Austria        |         0.01845 |              21 |                  1.00726  |                       19 |                              2 |    -0.02965    |      -0.0266525 |               -0.0563026  | -0.212825  |   -0.140096 |   -0.246103  |                89.4903 |                            661.5   |                 1.00726  |                   | path_advantage      |
| Algeria        |         0.02285 |              17 |                  1.03542  |                       18 |                             -1 |     0.0668799  |      -0.0720181 |               -0.00513822 |  0.480057  |   -0.378555 |   -0.0224596 |                79.0626 |                            671.928 |                 1.03542  |                   | path_advantage      |
| Germany        |         0.02505 |              15 |                  1.24863  |                       16 |                             -1 |     0.15199    |      -0.207766  |               -0.0557768  |  1.09097   |   -1.0921   |   -0.243805  |              -124.712  |                            875.703 |                 1.24863  |                   | mixed_or_suspicious |
| Ecuador        |         0.0473  |               3 |                  1.68315  |                        5 |                             -2 |    -0.209884   |       0.381767  |                0.171883   | -1.50652   |    2.00671  |    0.751314  |              -146.352  |                            897.343 |                 1.68315  |                   | model_strength      |
| Norway         |         0.0847  |               1 |                  1.68543  |                        4 |                             -3 |     0.328487   |       0.0276806 |                0.356167   |  2.35784   |    0.1455   |    1.55684   |              -113.579  |                            864.57  |                 1.68543  | watched_high_team | model_strength      |
| Morocco        |         0.0398  |               7 |                  1.38667  |                       11 |                             -4 |    -0.14477    |       0.29878   |                0.15401    | -1.03914   |    1.5705   |    0.673189  |               233.362  |                            517.628 |                 1.38667  | watched_high_team | path_advantage      |
| Japan          |         0.0666  |               2 |                  1.63857  |                        7 |                             -5 |     0.142155   |       0.135732  |                0.277887   |  1.02037   |    0.713459 |    1.21467   |               247.988  |                            503.003 |                 1.63857  |                   | model_strength      |

## Watched Surprising Teams

| team                   |   champion_rate |   champion_rank |   pairwise_strength_score |   pairwise_strength_rank |   champion_minus_pairwise_rank |   attack_param |   defense_param |   combined_strength_param |   attack_z |   defense_z |   combined_z |   path_advantage_score |   average_knockout_path_difficulty |   feature_coverage_score | flags             | likely_driver       |
|:-----------------------|----------------:|----------------:|--------------------------:|-------------------------:|-------------------------------:|---------------:|----------------:|--------------------------:|-----------:|------------:|-------------:|-----------------------:|-----------------------------------:|-------------------------:|:------------------|:--------------------|
| Norway                 |         0.0847  |               1 |                  1.68543  |                        4 |                             -3 |     0.328487   |       0.0276806 |                 0.356167  |  2.35784   |    0.1455   |     1.55684  |              -113.579  |                            864.57  |                 1.68543  | watched_high_team | model_strength      |
| Canada                 |         0.0452  |               4 |                  1.26512  |                       15 |                            -11 |     0.0776031  |       0.0485358 |                 0.126139  |  0.557027  |    0.255123 |     0.551363 |              -104.59   |                            855.581 |                 1.26512  | watched_high_team | mixed_or_suspicious |
| Morocco                |         0.0398  |               7 |                  1.38667  |                       11 |                             -4 |    -0.14477    |       0.29878   |                 0.15401   | -1.03914   |    1.5705   |     0.673189 |               233.362  |                            517.628 |                 1.38667  | watched_high_team | path_advantage      |
| Bosnia and Herzegovina |         0.028   |              12 |                  0.511521 |                       22 |                            -10 |     0.0538345  |       0.103589  |                 0.157423  |  0.386418  |    0.544504 |     0.688111 |              -439.521  |                           1190.51  |                 0.511521 | watched_high_team | mixed_or_suspicious |
| Austria                |         0.01845 |              21 |                  1.00726  |                       19 |                              2 |    -0.02965    |      -0.0266525 |                -0.0563026 | -0.212825  |   -0.140096 |    -0.246103 |                89.4903 |                            661.5   |                 1.00726  |                   | path_advantage      |
| Czech Republic         |         0.01155 |              29 |                  0.615851 |                       21 |                              8 |    -0.00792513 |      -0.151493  |                -0.159418  | -0.0568857 |   -0.796307 |    -0.69683  |              -169.938  |                            920.929 |                 0.615851 |                   | not_high_champion   |

## Top Attack Parameters

| team                             |   attack_param |   attack_z |   champion_rate |   pairwise_strength_rank |
|:---------------------------------|---------------:|-----------:|----------------:|-------------------------:|
| Yemen                            |       0.339004 |    2.43334 |          0      |                      nan |
| Niger                            |       0.330044 |    2.36902 |          0      |                      nan |
| Norway                           |       0.328487 |    2.35784 |          0.0847 |                        4 |
| Israel                           |       0.324565 |    2.32969 |          0      |                      nan |
| Gambia                           |       0.323056 |    2.31886 |          0      |                      nan |
| Bermuda                          |       0.319317 |    2.29203 |          0      |                      nan |
| Madagascar                       |       0.30199  |    2.16765 |          0      |                      nan |
| Cambodia                         |       0.299908 |    2.15271 |          0      |                      nan |
| Saint Martin                     |       0.298609 |    2.14338 |          0      |                      nan |
| Iceland                          |       0.29118  |    2.09006 |          0      |                      nan |
| Dominican Republic               |       0.281311 |    2.01922 |          0      |                      nan |
| Cyprus                           |       0.279339 |    2.00507 |          0      |                      nan |
| Saint Vincent and the Grenadines |       0.251188 |    1.803   |          0      |                      nan |
| Taiwan                           |       0.247396 |    1.77578 |          0      |                      nan |
| Aruba                            |       0.232924 |    1.6719  |          0      |                      nan |

## Top Defense Parameters

| team             |   defense_param |   defense_z |   champion_rate |   pairwise_strength_rank |
|:-----------------|----------------:|------------:|----------------:|-------------------------:|
| Andorra          |        0.766502 |     4.02904 |          0      |                      nan |
| Somalia          |        0.641555 |     3.37226 |          0      |                      nan |
| Faroe Islands    |        0.511045 |     2.68625 |          0      |                      nan |
| Liechtenstein    |        0.476878 |     2.50666 |          0      |                      nan |
| San Marino       |        0.434195 |     2.2823  |          0      |                      nan |
| Lithuania        |        0.421295 |     2.21449 |          0      |                      nan |
| Latvia           |        0.392256 |     2.06185 |          0      |                      nan |
| Ecuador          |        0.381767 |     2.00671 |          0.0473 |                        5 |
| Rwanda           |        0.37773  |     1.9855  |          0      |                      nan |
| Sri Lanka        |        0.340958 |     1.79221 |          0      |                      nan |
| Malta            |        0.334091 |     1.75611 |          0      |                      nan |
| Tanzania         |        0.301243 |     1.58345 |          0      |                      nan |
| Morocco          |        0.29878  |     1.5705  |          0.0398 |                       11 |
| Albania          |        0.274147 |     1.44102 |          0      |                      nan |
| Northern Ireland |        0.26378  |     1.38653 |          0      |                      nan |

## Coefficient Diagnostics

| feature                    |   coefficient |   expected_sign | sign_warning             | interpretation                                                         |
|:---------------------------|--------------:|----------------:|:-------------------------|:-----------------------------------------------------------------------|
| rating_diff                |     0.616448  |               1 |                          | positive coefficient should favor team_a after direction normalization |
| rating_rank_diff           |     0.0602205 |               1 |                          | positive coefficient should favor team_a after direction normalization |
| rolling_goals_for_diff     |    -0.0628161 |               1 | unexpected_negative_edge | positive coefficient should favor team_a after direction normalization |
| rolling_goals_against_diff |    -0.0160156 |               1 | unexpected_negative_edge | positive coefficient should favor team_a after direction normalization |