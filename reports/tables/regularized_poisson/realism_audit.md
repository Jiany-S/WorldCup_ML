# Regularized Poisson Realism Audit

Diagnostic only. No bookmaker, betting-market, implied-odds, or odds-derived data is used.

## Top Champion vs Pairwise Strength Gaps

| team        |   champion_rate |   champion_rank |   pairwise_strength_score |   pairwise_strength_rank |   champion_minus_pairwise_rank |   attack_param |   defense_param |   combined_strength_param |   attack_z |   defense_z |   combined_z |   path_advantage_score |   average_knockout_path_difficulty |   feature_coverage_score | flags             | likely_driver       |
|:------------|----------------:|----------------:|--------------------------:|-------------------------:|-------------------------------:|---------------:|----------------:|--------------------------:|-----------:|------------:|-------------:|-----------------------:|-----------------------------------:|-------------------------:|:------------------|:--------------------|
| France      |         0.0108  |              34 |                   1.57992 |                        5 |                             29 |    -0.172268   |     -0.197199   |                -0.369467  | -0.90193   |  -0.70163   |   -1.04386   |              0.103371  |                           0.747073 |                  1.57992 |                   | model_strength      |
| Argentina   |         0.01925 |              24 |                   1.84891 |                        3 |                             21 |    -0.209093   |      0.0182202  |                -0.190873  | -1.09473   |   0.0648272 |   -0.539274  |             -0.0748367 |                           0.925281 |                  1.84891 |                   | model_strength      |
| Mexico      |         0.0094  |              36 |                   1.13638 |                       17 |                             19 |    -0.210306   |     -0.1734     |                -0.383706  | -1.10108   |  -0.616956  |   -1.08408   |              0.158799  |                           0.691645 |                  1.13638 |                   | path_advantage      |
| Uruguay     |         0.01605 |              28 |                   1.24439 |                       13 |                             15 |    -0.21214    |     -0.0340766  |                -0.246217  | -1.11068   |  -0.121244  |   -0.695637  |             -0.221617  |                           1.07206  |                  1.24439 |                   | not_high_champion   |
| Spain       |         0.02435 |              14 |                   2.18889 |                        1 |                             13 |    -0.0159899  |     -0.0842194  |                -0.100209  | -0.083717  |  -0.299651  |   -0.283121  |             -0.143895  |                           0.994339 |                  2.18889 |                   | model_strength      |
| Colombia    |         0.0228  |              18 |                   1.55395 |                        7 |                             11 |    -0.122916   |     -0.035021   |                -0.157937  | -0.64354   |  -0.124604  |   -0.446219  |             -0.0449819 |                           0.895426 |                  1.55395 |                   | model_strength      |
| Netherlands |         0.0209  |              20 |                   1.44168 |                       10 |                             10 |     0.0112058  |     -0.131999   |                -0.120793  |  0.0586694 |  -0.469651  |   -0.341278  |             -0.263701  |                           1.11415  |                  1.44168 |                   | model_strength      |
| Iran        |         0.0154  |              30 |                   0.95955 |                       20 |                             10 |    -0.196091   |     -0.00912365 |                -0.205215  | -1.02666   |  -0.0324618 |   -0.579793  |              0.141757  |                           0.708687 |                  0.95955 |                   | path_advantage      |
| Croatia     |         0.01805 |              25 |                   1.19037 |                       15 |                             10 |    -0.113802   |     -0.113934   |                -0.227736  | -0.595822  |  -0.405376  |   -0.643422  |             -0.0933959 |                           0.94384  |                  1.19037 |                   | not_high_champion   |
| Germany     |         0.0176  |              26 |                   1.1786  |                       16 |                             10 |     0.0462629  |     -0.237416   |                -0.191153  |  0.242215  |  -0.844724  |   -0.540065  |              0.0722319 |                           0.778212 |                  1.1786  |                   | path_advantage      |
| Ecuador     |         0.02335 |              16 |                   1.5065  |                        9 |                              7 |    -0.160098   |      0.0193456  |                -0.140753  | -0.838213  |   0.0688312 |   -0.397669  |              0.103267  |                           0.747177 |                  1.5065  |                   | model_strength      |
| Brazil      |         0.02695 |              11 |                   1.57251 |                        6 |                              5 |    -0.124763   |      0.0234803  |                -0.101282  | -0.653209  |   0.0835427 |   -0.286153  |             -0.177201  |                           1.02764  |                  1.57251 |                   | model_strength      |
| Portugal    |         0.02685 |              12 |                   1.53129 |                        8 |                              4 |    -0.0665554  |     -0.0639976  |                -0.130553  | -0.348458  |  -0.227703  |   -0.368851  |              0.0480645 |                           0.80238  |                  1.53129 |                   | model_strength      |
| England     |         0.04415 |               4 |                   1.87083 |                        2 |                              2 |    -0.0740054  |      0.121666   |                 0.0476607 | -0.387464  |   0.432886  |    0.134656  |              0.0462618 |                           0.804182 |                  1.87083 |                   | model_strength      |
| Japan       |         0.0295  |              10 |                   1.41132 |                       12 |                             -2 |     0.0219669  |     -0.0704692  |                -0.0485023 |  0.11501   |  -0.250728  |   -0.137034  |             -0.252253  |                           1.1027   |                  1.41132 |                   | mixed_or_suspicious |
| Norway      |         0.10185 |               1 |                   1.70073 |                        4 |                             -3 |     0.218373   |      0.149541   |                 0.367914  |  1.14332   |   0.532065  |    1.03947   |              0.114716  |                           0.735728 |                  1.70073 | watched_high_team | model_strength      |
| Algeria     |         0.02665 |              13 |                   1.06867 |                       19 |                             -6 |     0.0681758  |     -0.0792424  |                -0.0110666 |  0.356942  |  -0.281943  |   -0.0312664 |             -0.173782  |                           1.02423  |                  1.06867 |                   | mixed_or_suspicious |
| Morocco     |         0.05    |               2 |                   1.4233  |                       11 |                             -9 |    -0.188123   |      0.329837   |                 0.141714  | -0.984937  |   1.17356   |    0.400386  |             -0.192615  |                           1.04306  |                  1.4233  | watched_high_team | mixed_or_suspicious |
| Canada      |         0.0462  |               3 |                   1.22103 |                       14 |                            -11 |     0.0562533  |     -0.0207378  |                 0.0355155 |  0.294521  |  -0.0737847 |    0.100342  |              0.130962  |                           0.719482 |                  1.22103 | watched_high_team | path_advantage      |
| Austria     |         0.0375  |               5 |                   1.13481 |                       18 |                            -13 |     0.00836095 |      0.0594371  |                 0.0677981 |  0.0437747 |   0.211477  |    0.19155   |             -0.194459  |                           1.0449   |                  1.13481 | watched_high_team | mixed_or_suspicious |

## Watched Surprising Teams

| team                   |   champion_rate |   champion_rank |   pairwise_strength_score |   pairwise_strength_rank |   champion_minus_pairwise_rank |   attack_param |   defense_param |   combined_strength_param |   attack_z |   defense_z |   combined_z |   path_advantage_score |   average_knockout_path_difficulty |   feature_coverage_score | flags             | likely_driver       |
|:-----------------------|----------------:|----------------:|--------------------------:|-------------------------:|-------------------------------:|---------------:|----------------:|--------------------------:|-----------:|------------:|-------------:|-----------------------:|-----------------------------------:|-------------------------:|:------------------|:--------------------|
| Norway                 |         0.10185 |               1 |                  1.70073  |                        4 |                             -3 |     0.218373   |       0.149541  |                 0.367914  |  1.14332   |   0.532065  |    1.03947   |               0.114716 |                           0.735728 |                 1.70073  | watched_high_team | model_strength      |
| Morocco                |         0.05    |               2 |                  1.4233   |                       11 |                             -9 |    -0.188123   |       0.329837  |                 0.141714  | -0.984937  |   1.17356   |    0.400386  |              -0.192615 |                           1.04306  |                 1.4233   | watched_high_team | mixed_or_suspicious |
| Canada                 |         0.0462  |               3 |                  1.22103  |                       14 |                            -11 |     0.0562533  |      -0.0207378 |                 0.0355155 |  0.294521  |  -0.0737847 |    0.100342  |               0.130962 |                           0.719482 |                 1.22103  | watched_high_team | path_advantage      |
| Austria                |         0.0375  |               5 |                  1.13481  |                       18 |                            -13 |     0.00836095 |       0.0594371 |                 0.0677981 |  0.0437747 |   0.211477  |    0.19155   |              -0.194459 |                           1.0449   |                 1.13481  | watched_high_team | mixed_or_suspicious |
| Czech Republic         |         0.0323  |               7 |                  0.785808 |                       21 |                            -14 |     0.0361339  |      -0.0056028 |                 0.0305311 |  0.189183  |  -0.0199347 |    0.0862595 |               0.164245 |                           0.686199 |                 0.785808 | watched_high_team | path_advantage      |
| Bosnia and Herzegovina |         0.032   |               8 |                  0.529128 |                       22 |                            -14 |    -0.0389234  |       0.144271  |                 0.105348  | -0.203788  |   0.513314  |    0.297639  |               0.363627 |                           0.486817 |                 0.529128 | watched_high_team | path_advantage      |

## Top Attack Parameters

| team            |   attack_param |   attack_z |   champion_rate |   pairwise_strength_rank |
|:----------------|---------------:|-----------:|----------------:|-------------------------:|
| Székely Land    |       0.640771 |    3.35483 |               0 |                      nan |
| Yorkshire       |       0.558817 |    2.92575 |               0 |                      nan |
| Isle of Man     |       0.523872 |    2.74279 |               0 |                      nan |
| Raetia          |       0.519347 |    2.7191  |               0 |                      nan |
| Gotland         |       0.504179 |    2.63969 |               0 |                      nan |
| Cascadia        |       0.480673 |    2.51662 |               0 |                      nan |
| Shetland        |       0.478768 |    2.50664 |               0 |                      nan |
| Hitra           |       0.476075 |    2.49254 |               0 |                      nan |
| Panjab          |       0.468374 |    2.45222 |               0 |                      nan |
| Kárpátalja      |       0.45399  |    2.37692 |               0 |                      nan |
| Tibet           |       0.422713 |    2.21316 |               0 |                      nan |
| Western Armenia |       0.40817  |    2.13702 |               0 |                      nan |
| East Turkestan  |       0.406427 |    2.1279  |               0 |                      nan |
| Cambodia        |       0.370317 |    1.93884 |               0 |                      nan |
| Djibouti        |       0.352247 |    1.84423 |               0 |                      nan |

## Top Defense Parameters

| team             |   defense_param |   defense_z |   champion_rate |   pairwise_strength_rank |
|:-----------------|----------------:|------------:|----------------:|-------------------------:|
| Andorra          |        1.02028  |     3.63013 |               0 |                      nan |
| Somalia          |        0.746174 |     2.65488 |               0 |                      nan |
| San Marino       |        0.654912 |     2.33017 |               0 |                      nan |
| Faroe Islands    |        0.63791  |     2.26968 |               0 |                      nan |
| Malta            |        0.57147  |     2.03328 |               0 |                      nan |
| Liechtenstein    |        0.542505 |     1.93022 |               0 |                      nan |
| Lithuania        |        0.511557 |     1.82011 |               0 |                      nan |
| Alderney         |        0.501021 |     1.78263 |               0 |                      nan |
| Latvia           |        0.491802 |     1.74983 |               0 |                      nan |
| Luxembourg       |        0.472769 |     1.68211 |               0 |                      nan |
| Moldova          |        0.45482  |     1.61824 |               0 |                      nan |
| Rwanda           |        0.450973 |     1.60456 |               0 |                      nan |
| Abkhazia         |        0.367748 |     1.30844 |               0 |                      nan |
| Cyprus           |        0.362715 |     1.29054 |               0 |                      nan |
| Northern Ireland |        0.355147 |     1.26361 |               0 |                      nan |

## Coefficient Diagnostics

| feature                    |   coefficient |   expected_sign | sign_warning             | interpretation                                                         |
|:---------------------------|--------------:|----------------:|:-------------------------|:-----------------------------------------------------------------------|
| rating_diff                |    0.577599   |               1 |                          | positive coefficient should favor team_a after direction normalization |
| rating_rank_diff           |    0.12734    |               1 |                          | positive coefficient should favor team_a after direction normalization |
| rolling_goals_for_diff     |   -0.0498253  |               1 | unexpected_negative_edge | positive coefficient should favor team_a after direction normalization |
| rolling_goals_against_diff |    0.00804533 |               1 |                          | positive coefficient should favor team_a after direction normalization |