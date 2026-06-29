# Simulated Path Analysis

## Executive Summary
- This is diagnostics only; no model, bracket, qualification, raw-data, odds, scraping, or weight tuning was performed.
- The trace sample contains `50` simulations per model variant for: dynamic_v1.
- Team strength uses `fixture_or_team_features:rating` from `data/processed/fixture_prediction_input_rated.csv`.
- High or surprising champion rates are interpreted as mixed effects from modeled team strength, group-slot paths, repeated opponents, elite-team exposure, and simulation noise.
- Simulation-noise check (dynamic_v1): Morocco vs Belgium: overlapping champion-rate CIs; Iran vs France: overlapping champion-rate CIs.

## Inputs And Methodology
- trace file: `data/processed/dynamic/simulated_path_traces.csv`
- config: `configs/final_pipeline_report_dynamic_fast.yaml`
- simulations per variant: `50`
- model variants present: dynamic_v1
- selected teams: Argentina, Morocco, Iran, Belgium, Portugal, Spain, Brazil, France, Germany, England
- difficulty index: opponent strength percentile, so higher means a harder opponent.
- caveat: these summaries explain simulated paths from the current model; they do not prove true team quality.

## Sanity Checks
| check | status | details |
| --- | --- | --- |
| required trace columns present | pass |  |
| trace row count | pass |  |
| one champion per sim/model | pass |  |
| no opponents after elimination | pass |  |
| valid qualified_as labels | pass |  |
| frequency denominators | pass |  |

- trace rows: `2400`
- unique sim ids per variant: `{'dynamic_v1': 50}`

## Champion Final Qualification Overview
### Selected Teams
| model_variant | team | qualification_rate | semi_final_rate | final_rate | champion_rate |
| --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Belgium | 0.94 | 0.36 | 0.2 | 0.12 |
| dynamic_v1 | Portugal | 0.88 | 0.26 | 0.16 | 0.12 |
| dynamic_v1 | France | 0.78 | 0.2 | 0.12 | 0.1 |
| dynamic_v1 | Iran | 0.88 | 0.28 | 0.16 | 0.1 |
| dynamic_v1 | Argentina | 0.82 | 0.22 | 0.14 | 0.06 |
| dynamic_v1 | Morocco | 0.88 | 0.18 | 0.08 | 0.06 |
| dynamic_v1 | Brazil | 0.9 | 0.24 | 0.14 | 0.04 |
| dynamic_v1 | England | 1.0 | 0.22 | 0.1 | 0.04 |
| dynamic_v1 | Spain | 0.96 | 0.22 | 0.08 | 0.04 |
| dynamic_v1 | Germany | 0.92 | 0.08 | 0.02 | 0.0 |

### Top 15 Champion Teams
| model_variant | team | qualification_rate | final_rate | champion_rate |
| --- | --- | --- | --- | --- |
| dynamic_v1 | Belgium | 0.94 | 0.2 | 0.12 |
| dynamic_v1 | Portugal | 0.88 | 0.16 | 0.12 |
| dynamic_v1 | France | 0.78 | 0.12 | 0.1 |
| dynamic_v1 | Iran | 0.88 | 0.16 | 0.1 |
| dynamic_v1 | Algeria | 0.78 | 0.08 | 0.06 |
| dynamic_v1 | Argentina | 0.82 | 0.14 | 0.06 |
| dynamic_v1 | Japan | 0.9 | 0.12 | 0.06 |
| dynamic_v1 | Morocco | 0.88 | 0.08 | 0.06 |
| dynamic_v1 | Switzerland | 0.82 | 0.08 | 0.06 |
| dynamic_v1 | Australia | 0.86 | 0.1 | 0.04 |
| dynamic_v1 | Brazil | 0.9 | 0.14 | 0.04 |
| dynamic_v1 | England | 1.0 | 0.1 | 0.04 |
| dynamic_v1 | Spain | 0.96 | 0.08 | 0.04 |
| dynamic_v1 | Colombia | 0.52 | 0.04 | 0.02 |
| dynamic_v1 | Czech Republic | 0.54 | 0.02 | 0.02 |


## Group And Slot Effects
### Group Finish Outcomes
| model_variant | team | group_finish_position | count | qualified_rate_from_position | champion_rate_from_position | final_rate_from_position | average_path_difficulty_from_position |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | 1 | 21 | 1.0 | 0.047619047619047616 | 0.09523809523809523 | 0.5292741402116402 |
| dynamic_v1 | Argentina | 2 | 10 | 1.0 | 0.0 | 0.2 | 0.8320833333333333 |
| dynamic_v1 | Argentina | 3 | 15 | 0.6666666666666666 | 0.13333333333333333 | 0.2 | 0.6025694444444445 |
| dynamic_v1 | Argentina | 4 | 4 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Belgium | 1 | 21 | 1.0 | 0.14285714285714285 | 0.23809523809523808 | 0.6059358465608466 |
| dynamic_v1 | Belgium | 2 | 13 | 1.0 | 0.07692307692307693 | 0.15384615384615385 | 0.5904647435897435 |
| dynamic_v1 | Belgium | 3 | 14 | 0.9285714285714286 | 0.14285714285714285 | 0.21428571428571427 | 0.6094284188034188 |
| dynamic_v1 | Belgium | 4 | 2 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Brazil | 1 | 21 | 1.0 | 0.047619047619047616 | 0.19047619047619047 | 0.7187582671957672 |
| dynamic_v1 | Brazil | 2 | 16 | 1.0 | 0.0625 | 0.125 | 0.6729817708333334 |
| dynamic_v1 | Brazil | 3 | 10 | 0.8 | 0.0 | 0.1 | 0.6381510416666667 |
| dynamic_v1 | Brazil | 4 | 3 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | England | 1 | 37 | 1.0 | 0.02702702702702703 | 0.10810810810810811 | 0.5489207957957957 |
| dynamic_v1 | England | 2 | 11 | 1.0 | 0.09090909090909091 | 0.09090909090909091 | 0.686931818181818 |
| dynamic_v1 | England | 3 | 2 | 1.0 | 0.0 | 0.0 | 0.6875 |
| dynamic_v1 | France | 1 | 21 | 1.0 | 0.047619047619047616 | 0.047619047619047616 | 0.5792741402116401 |
| dynamic_v1 | France | 2 | 13 | 1.0 | 0.23076923076923078 | 0.3076923076923077 | 0.6460470085470085 |
| dynamic_v1 | France | 3 | 7 | 0.7142857142857143 | 0.14285714285714285 | 0.14285714285714285 | 0.6799999999999999 |
| dynamic_v1 | France | 4 | 9 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Germany | 1 | 27 | 1.0 | 0.0 | 0.037037037037037035 | 0.6307227366255144 |
| dynamic_v1 | Germany | 2 | 12 | 1.0 | 0.0 | 0.0 | 0.6827256944444445 |
| dynamic_v1 | Germany | 3 | 8 | 0.875 | 0.0 | 0.0 | 0.5044642857142857 |
| dynamic_v1 | Germany | 4 | 3 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Iran | 1 | 21 | 1.0 | 0.14285714285714285 | 0.19047619047619047 | 0.5052000661375661 |
| dynamic_v1 | Iran | 2 | 17 | 1.0 | 0.058823529411764705 | 0.11764705882352941 | 0.6202716503267973 |
| dynamic_v1 | Iran | 3 | 11 | 0.5454545454545454 | 0.09090909090909091 | 0.18181818181818182 | 0.5908854166666667 |
| dynamic_v1 | Iran | 4 | 1 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Morocco | 1 | 20 | 1.0 | 0.15 | 0.2 | 0.7274913194444446 |
| dynamic_v1 | Morocco | 2 | 18 | 1.0 | 0.0 | 0.0 | 0.7726176697530864 |
| dynamic_v1 | Morocco | 3 | 9 | 0.6666666666666666 | 0.0 | 0.0 | 0.6707175925925927 |
| dynamic_v1 | Morocco | 4 | 3 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Portugal | 1 | 22 | 1.0 | 0.18181818181818182 | 0.2727272727272727 | 0.6056502525252525 |
| dynamic_v1 | Portugal | 2 | 11 | 1.0 | 0.0 | 0.0 | 0.6882891414141413 |
| dynamic_v1 | Portugal | 3 | 13 | 0.8461538461538461 | 0.15384615384615385 | 0.15384615384615385 | 0.709564393939394 |
| dynamic_v1 | Portugal | 4 | 4 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Spain | 1 | 35 | 1.0 | 0.05714285714285714 | 0.11428571428571428 | 0.608859126984127 |
| dynamic_v1 | Spain | 2 | 12 | 1.0 | 0.0 | 0.0 | 0.6182725694444444 |
| dynamic_v1 | Spain | 3 | 2 | 0.5 | 0.0 | 0.0 | 0.4583333333333333 |
| dynamic_v1 | Spain | 4 | 1 | 0.0 | 0.0 | 0.0 |  |

### Slot Distribution And Outcomes
| model_variant | team | qualified_as | frequency_over_all_sims | frequency_given_qualified | champion_rate_from_slot | final_rate_from_slot | semi_final_rate_from_slot |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | J1 | 0.42 | 0.5121951219512195 | 0.047619047619047616 | 0.09523809523809523 | 0.23809523809523808 |
| dynamic_v1 | Argentina | J2 | 0.2 | 0.24390243902439024 | 0.0 | 0.2 | 0.3 |
| dynamic_v1 | Argentina | J3 | 0.2 | 0.24390243902439024 | 0.2 | 0.3 | 0.3 |
| dynamic_v1 | Belgium | G1 | 0.42 | 0.44680851063829785 | 0.14285714285714285 | 0.23809523809523808 | 0.42857142857142855 |
| dynamic_v1 | Belgium | G2 | 0.26 | 0.2765957446808511 | 0.07692307692307693 | 0.15384615384615385 | 0.3076923076923077 |
| dynamic_v1 | Belgium | G3 | 0.26 | 0.2765957446808511 | 0.15384615384615385 | 0.23076923076923078 | 0.38461538461538464 |
| dynamic_v1 | Brazil | C1 | 0.42 | 0.4666666666666667 | 0.047619047619047616 | 0.19047619047619047 | 0.23809523809523808 |
| dynamic_v1 | Brazil | C2 | 0.32 | 0.35555555555555557 | 0.0625 | 0.125 | 0.25 |
| dynamic_v1 | Brazil | C3 | 0.16 | 0.17777777777777778 | 0.0 | 0.125 | 0.375 |
| dynamic_v1 | England | L1 | 0.74 | 0.74 | 0.02702702702702703 | 0.10810810810810811 | 0.21621621621621623 |
| dynamic_v1 | England | L2 | 0.22 | 0.22 | 0.09090909090909091 | 0.09090909090909091 | 0.2727272727272727 |
| dynamic_v1 | England | L3 | 0.04 | 0.04 | 0.0 | 0.0 | 0.0 |
| dynamic_v1 | France | I1 | 0.42 | 0.5384615384615384 | 0.047619047619047616 | 0.047619047619047616 | 0.14285714285714285 |
| dynamic_v1 | France | I2 | 0.26 | 0.3333333333333333 | 0.23076923076923078 | 0.3076923076923077 | 0.46153846153846156 |
| dynamic_v1 | France | I3 | 0.1 | 0.1282051282051282 | 0.2 | 0.2 | 0.2 |
| dynamic_v1 | Germany | E1 | 0.54 | 0.5869565217391305 | 0.0 | 0.037037037037037035 | 0.07407407407407407 |
| dynamic_v1 | Germany | E2 | 0.24 | 0.2608695652173913 | 0.0 | 0.0 | 0.16666666666666666 |
| dynamic_v1 | Germany | E3 | 0.14 | 0.15217391304347827 | 0.0 | 0.0 | 0.0 |
| dynamic_v1 | Iran | G1 | 0.42 | 0.4772727272727273 | 0.14285714285714285 | 0.19047619047619047 | 0.3333333333333333 |
| dynamic_v1 | Iran | G2 | 0.34 | 0.38636363636363635 | 0.058823529411764705 | 0.11764705882352941 | 0.23529411764705882 |
| dynamic_v1 | Iran | G3 | 0.12 | 0.13636363636363635 | 0.16666666666666666 | 0.3333333333333333 | 0.5 |
| dynamic_v1 | Morocco | C1 | 0.4 | 0.45454545454545453 | 0.15 | 0.2 | 0.25 |
| dynamic_v1 | Morocco | C2 | 0.36 | 0.4090909090909091 | 0.0 | 0.0 | 0.16666666666666666 |
| dynamic_v1 | Morocco | C3 | 0.12 | 0.13636363636363635 | 0.0 | 0.0 | 0.16666666666666666 |
| dynamic_v1 | Portugal | K1 | 0.44 | 0.5 | 0.18181818181818182 | 0.2727272727272727 | 0.36363636363636365 |
| dynamic_v1 | Portugal | K2 | 0.22 | 0.25 | 0.0 | 0.0 | 0.09090909090909091 |
| dynamic_v1 | Portugal | K3 | 0.22 | 0.25 | 0.18181818181818182 | 0.18181818181818182 | 0.36363636363636365 |
| dynamic_v1 | Spain | H1 | 0.7 | 0.7291666666666666 | 0.05714285714285714 | 0.11428571428571428 | 0.2857142857142857 |
| dynamic_v1 | Spain | H2 | 0.24 | 0.25 | 0.0 | 0.0 | 0.08333333333333333 |
| dynamic_v1 | Spain | H3 | 0.02 | 0.020833333333333332 | 0.0 | 0.0 | 0.0 |


## Opponent Frequency By Round
| model_variant | team | round | opponent | count | frequency_over_all_sims | frequency_given_reached_round |
| --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | final | Brazil | 2 | 0.04 | 0.2857142857142857 |
| dynamic_v1 | Argentina | final | Japan | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Argentina | final | Belgium | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Argentina | final | Iran | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Argentina | final | France | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Argentina | final | Algeria | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Argentina | quarter_final | Portugal | 8 | 0.16 | 0.4 |
| dynamic_v1 | Argentina | quarter_final | Australia | 6 | 0.12 | 0.3 |
| dynamic_v1 | Argentina | quarter_final | Iran | 2 | 0.04 | 0.1 |
| dynamic_v1 | Argentina | quarter_final | United States | 1 | 0.02 | 0.05 |
| dynamic_v1 | Argentina | quarter_final | Bosnia and Herzegovina | 1 | 0.02 | 0.05 |
| dynamic_v1 | Argentina | quarter_final | England | 1 | 0.02 | 0.05 |
| dynamic_v1 | Argentina | quarter_final | Egypt | 1 | 0.02 | 0.05 |
| dynamic_v1 | Argentina | round_of_16 | Belgium | 6 | 0.12 | 0.2068965517241379 |
| dynamic_v1 | Argentina | round_of_16 | Algeria | 4 | 0.08 | 0.1379310344827586 |
| dynamic_v1 | Argentina | round_of_16 | Austria | 3 | 0.06 | 0.1034482758620689 |
| dynamic_v1 | Argentina | round_of_16 | Egypt | 2 | 0.04 | 0.0689655172413793 |
| dynamic_v1 | Argentina | round_of_16 | Croatia | 2 | 0.04 | 0.0689655172413793 |
| dynamic_v1 | Argentina | round_of_16 | Switzerland | 2 | 0.04 | 0.0689655172413793 |
| dynamic_v1 | Argentina | round_of_16 | Colombia | 2 | 0.04 | 0.0689655172413793 |
| dynamic_v1 | Argentina | round_of_16 | Uzbekistan | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Argentina | round_of_16 | United States | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Argentina | round_of_16 | Jordan | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Argentina | round_of_16 | Canada | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Argentina | round_of_16 | Australia | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Argentina | round_of_16 | Saudi Arabia | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Argentina | round_of_16 | Qatar | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Argentina | round_of_16 | Bosnia and Herzegovina | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Argentina | round_of_32 | Spain | 10 | 0.2 | 0.2439024390243902 |
| dynamic_v1 | Argentina | round_of_32 | Cape Verde | 9 | 0.18 | 0.2195121951219512 |
| dynamic_v1 | Argentina | round_of_32 | Uruguay | 8 | 0.16 | 0.1951219512195122 |
| dynamic_v1 | Argentina | round_of_32 | Canada | 5 | 0.1 | 0.1219512195121951 |
| dynamic_v1 | Argentina | round_of_32 | Saudi Arabia | 4 | 0.08 | 0.0975609756097561 |
| dynamic_v1 | Argentina | round_of_32 | Iran | 1 | 0.02 | 0.024390243902439 |
| dynamic_v1 | Argentina | round_of_32 | New Zealand | 1 | 0.02 | 0.024390243902439 |
| dynamic_v1 | Argentina | round_of_32 | Paraguay | 1 | 0.02 | 0.024390243902439 |
| dynamic_v1 | Argentina | round_of_32 | Belgium | 1 | 0.02 | 0.024390243902439 |
| dynamic_v1 | Argentina | round_of_32 | England | 1 | 0.02 | 0.024390243902439 |
| dynamic_v1 | Argentina | semi_final | Germany | 2 | 0.04 | 0.1818181818181818 |
| dynamic_v1 | Argentina | semi_final | Norway | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Argentina | semi_final | Switzerland | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Argentina | semi_final | Portugal | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Argentina | semi_final | Japan | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Argentina | semi_final | Curaçao | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Argentina | semi_final | France | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Argentina | semi_final | Brazil | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Argentina | semi_final | Senegal | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Argentina | semi_final | England | 1 | 0.02 | 0.0909090909090909 |
| dynamic_v1 | Belgium | final | France | 2 | 0.04 | 0.2 |
| dynamic_v1 | Belgium | final | Iran | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | final | Norway | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | final | Netherlands | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | final | Argentina | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | final | Portugal | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | final | Austria | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | final | Morocco | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | final | Australia | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | quarter_final | Spain | 7 | 0.14 | 0.2592592592592592 |
| dynamic_v1 | Belgium | quarter_final | Portugal | 5 | 0.1 | 0.1851851851851851 |
| dynamic_v1 | Belgium | quarter_final | Egypt | 2 | 0.04 | 0.074074074074074 |
| dynamic_v1 | Belgium | quarter_final | Iran | 2 | 0.04 | 0.074074074074074 |
| dynamic_v1 | Belgium | quarter_final | Colombia | 2 | 0.04 | 0.074074074074074 |
| dynamic_v1 | Belgium | quarter_final | Algeria | 2 | 0.04 | 0.074074074074074 |
| dynamic_v1 | Belgium | quarter_final | England | 1 | 0.02 | 0.037037037037037 |
| dynamic_v1 | Belgium | quarter_final | Croatia | 1 | 0.02 | 0.037037037037037 |
| dynamic_v1 | Belgium | quarter_final | Switzerland | 1 | 0.02 | 0.037037037037037 |
| dynamic_v1 | Belgium | quarter_final | Canada | 1 | 0.02 | 0.037037037037037 |
| dynamic_v1 | Belgium | quarter_final | Senegal | 1 | 0.02 | 0.037037037037037 |
| dynamic_v1 | Belgium | quarter_final | Curaçao | 1 | 0.02 | 0.037037037037037 |
| dynamic_v1 | Belgium | quarter_final | Morocco | 1 | 0.02 | 0.037037037037037 |
| dynamic_v1 | Belgium | round_of_16 | Australia | 8 | 0.16 | 0.2285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Argentina | 6 | 0.12 | 0.1714285714285714 |
| dynamic_v1 | Belgium | round_of_16 | Portugal | 3 | 0.06 | 0.0857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | United States | 2 | 0.04 | 0.0571428571428571 |
| dynamic_v1 | Belgium | round_of_16 | Algeria | 2 | 0.04 | 0.0571428571428571 |
| dynamic_v1 | Belgium | round_of_16 | Democratic Republic of the Congo | 2 | 0.04 | 0.0571428571428571 |
| dynamic_v1 | Belgium | round_of_16 | Cape Verde | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Turkey | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Panama | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Ecuador | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | England | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Uzbekistan | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Senegal | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Bosnia and Herzegovina | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Paraguay | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Colombia | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Ghana | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_16 | Jordan | 1 | 0.02 | 0.0285714285714285 |
| dynamic_v1 | Belgium | round_of_32 | Mexico | 6 | 0.12 | 0.1276595744680851 |
| dynamic_v1 | Belgium | round_of_32 | Turkey | 4 | 0.08 | 0.0851063829787234 |
| dynamic_v1 | Belgium | round_of_32 | Australia | 4 | 0.08 | 0.0851063829787234 |
| dynamic_v1 | Belgium | round_of_32 | Switzerland | 4 | 0.08 | 0.0851063829787234 |
| dynamic_v1 | Belgium | round_of_32 | South Africa | 3 | 0.06 | 0.0638297872340425 |
| dynamic_v1 | Belgium | round_of_32 | Bosnia and Herzegovina | 3 | 0.06 | 0.0638297872340425 |
| dynamic_v1 | Belgium | round_of_32 | Paraguay | 3 | 0.06 | 0.0638297872340425 |
| dynamic_v1 | Belgium | round_of_32 | Canada | 3 | 0.06 | 0.0638297872340425 |
| dynamic_v1 | Belgium | round_of_32 | Czech Republic | 2 | 0.04 | 0.0425531914893617 |
| dynamic_v1 | Belgium | round_of_32 | Senegal | 2 | 0.04 | 0.0425531914893617 |
| dynamic_v1 | Belgium | round_of_32 | South Korea | 2 | 0.04 | 0.0425531914893617 |
| dynamic_v1 | Belgium | round_of_32 | United States | 2 | 0.04 | 0.0425531914893617 |
| dynamic_v1 | Belgium | round_of_32 | Austria | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | round_of_32 | Ecuador | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | round_of_32 | Iraq | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | round_of_32 | Cape Verde | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | round_of_32 | Argentina | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | round_of_32 | Jordan | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | round_of_32 | Uruguay | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | round_of_32 | France | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | round_of_32 | Norway | 1 | 0.02 | 0.0212765957446808 |
| dynamic_v1 | Belgium | semi_final | Japan | 3 | 0.06 | 0.1666666666666666 |
| dynamic_v1 | Belgium | semi_final | South Africa | 2 | 0.04 | 0.1111111111111111 |
| dynamic_v1 | Belgium | semi_final | Brazil | 2 | 0.04 | 0.1111111111111111 |
| dynamic_v1 | Belgium | semi_final | Senegal | 2 | 0.04 | 0.1111111111111111 |
| dynamic_v1 | Belgium | semi_final | Morocco | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Belgium | semi_final | Colombia | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Belgium | semi_final | Mexico | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Belgium | semi_final | France | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Belgium | semi_final | Portugal | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Belgium | semi_final | South Korea | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Belgium | semi_final | Netherlands | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Belgium | semi_final | Iran | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Belgium | semi_final | England | 1 | 0.02 | 0.0555555555555555 |
| dynamic_v1 | Brazil | final | Argentina | 2 | 0.04 | 0.2857142857142857 |
| dynamic_v1 | Brazil | final | South Korea | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Brazil | final | Switzerland | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Brazil | final | Portugal | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Brazil | final | Iran | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Brazil | final | Algeria | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Brazil | quarter_final | Morocco | 5 | 0.1 | 0.2941176470588235 |
| dynamic_v1 | Brazil | quarter_final | France | 4 | 0.08 | 0.2352941176470588 |
| dynamic_v1 | Brazil | quarter_final | Netherlands | 2 | 0.04 | 0.1176470588235294 |
| dynamic_v1 | Brazil | quarter_final | Germany | 1 | 0.02 | 0.0588235294117647 |
| dynamic_v1 | Brazil | quarter_final | Mexico | 1 | 0.02 | 0.0588235294117647 |
| dynamic_v1 | Brazil | quarter_final | Tunisia | 1 | 0.02 | 0.0588235294117647 |
| dynamic_v1 | Brazil | quarter_final | Sweden | 1 | 0.02 | 0.0588235294117647 |
| dynamic_v1 | Brazil | quarter_final | Norway | 1 | 0.02 | 0.0588235294117647 |
| dynamic_v1 | Brazil | quarter_final | Japan | 1 | 0.02 | 0.0588235294117647 |
| dynamic_v1 | Brazil | round_of_16 | Morocco | 11 | 0.22 | 0.3793103448275862 |
| dynamic_v1 | Brazil | round_of_16 | Japan | 5 | 0.1 | 0.1724137931034483 |
| dynamic_v1 | Brazil | round_of_16 | Haiti | 3 | 0.06 | 0.1034482758620689 |
| dynamic_v1 | Brazil | round_of_16 | Netherlands | 2 | 0.04 | 0.0689655172413793 |
| dynamic_v1 | Brazil | round_of_16 | Norway | 2 | 0.04 | 0.0689655172413793 |
| dynamic_v1 | Brazil | round_of_16 | Tunisia | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Brazil | round_of_16 | Senegal | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Brazil | round_of_16 | Panama | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Brazil | round_of_16 | Australia | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Brazil | round_of_16 | Sweden | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Brazil | round_of_16 | Scotland | 1 | 0.02 | 0.0344827586206896 |
| dynamic_v1 | Brazil | round_of_32 | Netherlands | 15 | 0.3 | 0.3333333333333333 |
| dynamic_v1 | Brazil | round_of_32 | Japan | 14 | 0.28 | 0.3111111111111111 |
| dynamic_v1 | Brazil | round_of_32 | Sweden | 4 | 0.08 | 0.0888888888888888 |
| dynamic_v1 | Brazil | round_of_32 | Tunisia | 4 | 0.08 | 0.0888888888888888 |
| dynamic_v1 | Brazil | round_of_32 | Ivory Coast | 2 | 0.04 | 0.0444444444444444 |
| dynamic_v1 | Brazil | round_of_32 | Germany | 2 | 0.04 | 0.0444444444444444 |
| dynamic_v1 | Brazil | round_of_32 | South Korea | 1 | 0.02 | 0.0222222222222222 |
| dynamic_v1 | Brazil | round_of_32 | Ecuador | 1 | 0.02 | 0.0222222222222222 |
| dynamic_v1 | Brazil | round_of_32 | Czech Republic | 1 | 0.02 | 0.0222222222222222 |
| dynamic_v1 | Brazil | round_of_32 | Mexico | 1 | 0.02 | 0.0222222222222222 |
| dynamic_v1 | Brazil | semi_final | Belgium | 2 | 0.04 | 0.1666666666666666 |
| dynamic_v1 | Brazil | semi_final | Iran | 2 | 0.04 | 0.1666666666666666 |


## Opponent Strength And Path Difficulty
### Average Opponent Strength By Round
| model_variant | team | round | reached_round_rate | avg_opponent_strength_rank | difficulty_index_mean | top_10_opponent_rate | bottom_16_opponent_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | round_of_32 | 0.82 | 20.609756097560975 | 0.5579268292682927 | 0.2682926829268293 | 0.34146341463414637 |
| dynamic_v1 | Argentina | round_of_16 | 0.58 | 22.448275862068964 | 0.5068247126436782 | 0.06896551724137931 | 0.10344827586206896 |
| dynamic_v1 | Argentina | quarter_final | 0.4 | 16.45 | 0.6520833333333332 | 0.45 | 0.05 |
| dynamic_v1 | Argentina | semi_final | 0.22 | 12.818181818181818 | 0.7405303030303031 | 0.5454545454545454 | 0.09090909090909091 |
| dynamic_v1 | Argentina | final | 0.14 | 12.285714285714286 | 0.7455357142857142 | 0.42857142857142855 | 0.0 |
| dynamic_v1 | Morocco | round_of_32 | 0.88 | 14.045454545454545 | 0.7180397727272727 | 0.3409090909090909 | 0.13636363636363635 |
| dynamic_v1 | Morocco | round_of_16 | 0.58 | 13.586206896551724 | 0.7219827586206897 | 0.6206896551724138 | 0.1724137931034483 |
| dynamic_v1 | Morocco | quarter_final | 0.38 | 9.789473684210526 | 0.8053728070175439 | 0.6842105263157895 | 0.0 |
| dynamic_v1 | Morocco | semi_final | 0.18 | 12.333333333333334 | 0.7418981481481483 | 0.4444444444444444 | 0.0 |
| dynamic_v1 | Morocco | final | 0.08 | 11.75 | 0.7552083333333334 | 0.5 | 0.0 |
| dynamic_v1 | Iran | round_of_32 | 0.88 | 23.272727272727273 | 0.4912405303030303 | 0.045454545454545456 | 0.18181818181818182 |
| dynamic_v1 | Iran | round_of_16 | 0.6 | 21.3 | 0.5371527777777777 | 0.16666666666666666 | 0.1 |
| dynamic_v1 | Iran | quarter_final | 0.4 | 14.9 | 0.6807291666666667 | 0.4 | 0.1 |
| dynamic_v1 | Iran | semi_final | 0.28 | 12.785714285714286 | 0.7343749999999999 | 0.42857142857142855 | 0.0 |
| dynamic_v1 | Iran | final | 0.16 | 11.0 | 0.7734375 | 0.625 | 0.0 |
| dynamic_v1 | Belgium | round_of_32 | 0.94 | 21.659574468085108 | 0.5299202127659574 | 0.06382978723404255 | 0.1702127659574468 |
| dynamic_v1 | Belgium | round_of_16 | 0.7 | 18.571428571428573 | 0.600297619047619 | 0.34285714285714286 | 0.14285714285714285 |
| dynamic_v1 | Belgium | quarter_final | 0.54 | 12.407407407407407 | 0.742283950617284 | 0.5555555555555556 | 0.037037037037037035 |
| dynamic_v1 | Belgium | semi_final | 0.36 | 14.555555555555555 | 0.6990740740740741 | 0.3888888888888889 | 0.1111111111111111 |
| dynamic_v1 | Belgium | final | 0.2 | 11.5 | 0.7666666666666666 | 0.5 | 0.0 |
| dynamic_v1 | Portugal | round_of_32 | 0.88 | 16.681818181818183 | 0.6434659090909091 | 0.36363636363636365 | 0.13636363636363635 |
| dynamic_v1 | Portugal | round_of_16 | 0.6 | 24.366666666666667 | 0.46354166666666674 | 0.03333333333333333 | 0.1 |
| dynamic_v1 | Portugal | quarter_final | 0.48 | 12.541666666666666 | 0.7356770833333334 | 0.4166666666666667 | 0.041666666666666664 |
| dynamic_v1 | Portugal | semi_final | 0.26 | 14.23076923076923 | 0.7003205128205128 | 0.38461538461538464 | 0.0 |
| dynamic_v1 | Portugal | final | 0.16 | 15.375 | 0.6770833333333334 | 0.25 | 0.0 |
| dynamic_v1 | Spain | round_of_32 | 0.96 | 20.333333333333332 | 0.5538194444444445 | 0.20833333333333334 | 0.0 |
| dynamic_v1 | Spain | round_of_16 | 0.68 | 17.058823529411764 | 0.6357230392156863 | 0.38235294117647056 | 0.14705882352941177 |
| dynamic_v1 | Spain | quarter_final | 0.44 | 19.545454545454547 | 0.5710227272727273 | 0.09090909090909091 | 0.0 |
| dynamic_v1 | Spain | semi_final | 0.22 | 12.454545454545455 | 0.7481060606060606 | 0.36363636363636365 | 0.0 |
| dynamic_v1 | Spain | final | 0.08 | 13.0 | 0.7265625 | 0.5 | 0.0 |
| dynamic_v1 | Brazil | round_of_32 | 0.9 | 15.977777777777778 | 0.6710648148148147 | 0.4 | 0.17777777777777778 |
| dynamic_v1 | Brazil | round_of_16 | 0.58 | 17.724137931034484 | 0.629669540229885 | 0.06896551724137931 | 0.1724137931034483 |
| dynamic_v1 | Brazil | quarter_final | 0.34 | 12.352941176470589 | 0.752450980392157 | 0.4117647058823529 | 0.11764705882352941 |
| dynamic_v1 | Brazil | semi_final | 0.24 | 14.416666666666666 | 0.6918402777777778 | 0.3333333333333333 | 0.0 |
| dynamic_v1 | Brazil | final | 0.14 | 13.714285714285714 | 0.706845238095238 | 0.42857142857142855 | 0.0 |
| dynamic_v1 | France | round_of_32 | 0.78 | 22.71794871794872 | 0.5112179487179487 | 0.3076923076923077 | 0.358974358974359 |
| dynamic_v1 | France | round_of_16 | 0.54 | 19.703703703703702 | 0.5794753086419753 | 0.3333333333333333 | 0.1111111111111111 |
| dynamic_v1 | France | quarter_final | 0.38 | 12.894736842105264 | 0.7395833333333334 | 0.47368421052631576 | 0.10526315789473684 |
| dynamic_v1 | France | semi_final | 0.2 | 17.4 | 0.6239583333333333 | 0.1 | 0.0 |
| dynamic_v1 | France | final | 0.12 | 12.833333333333334 | 0.7256944444444443 | 0.3333333333333333 | 0.0 |
| dynamic_v1 | Germany | round_of_32 | 0.92 | 20.41304347826087 | 0.560461956521739 | 0.1956521739130435 | 0.21739130434782608 |
| dynamic_v1 | Germany | round_of_16 | 0.56 | 15.428571428571429 | 0.6744791666666667 | 0.35714285714285715 | 0.10714285714285714 |
| dynamic_v1 | Germany | quarter_final | 0.24 | 16.5 | 0.6545138888888888 | 0.3333333333333333 | 0.16666666666666666 |
| dynamic_v1 | Germany | semi_final | 0.08 | 4.5 | 0.9270833333333333 | 1.0 | 0.0 |
| dynamic_v1 | Germany | final | 0.02 | 7.0 | 0.875 | 1.0 | 0.0 |
| dynamic_v1 | England | round_of_32 | 1.0 | 19.84 | 0.5741666666666667 | 0.38 | 0.24 |
| dynamic_v1 | England | round_of_16 | 0.72 | 21.916666666666668 | 0.5251736111111112 | 0.1388888888888889 | 0.2222222222222222 |
| dynamic_v1 | England | quarter_final | 0.44 | 17.545454545454547 | 0.6245265151515151 | 0.3181818181818182 | 0.09090909090909091 |
| dynamic_v1 | England | semi_final | 0.22 | 19.818181818181817 | 0.5729166666666665 | 0.2727272727272727 | 0.09090909090909091 |
| dynamic_v1 | England | final | 0.1 | 14.2 | 0.7104166666666667 | 0.4 | 0.2 |

### Full-Path Difficulty
| model_variant | team | avg_path_difficulty_when_qualified | avg_path_difficulty_when_champion | avg_top_10_opponents_when_champion | avoided_top_10_until_final_rate | first_top_10_round_mode |
| --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | 0.6210069444444445 | 0.6243055555555556 | 1.3333333333333333 | 0.52 | R32 |
| dynamic_v1 | Belgium | 0.6026226359338062 | 0.6836805555555556 | 2.0 | 0.46 | R16 |
| dynamic_v1 | Brazil | 0.6881520061728396 | 0.721875 | 2.0 | 0.5 | R32 |
| dynamic_v1 | England | 0.584826388888889 | 0.5979166666666667 | 1.0 | 0.5 | R32 |
| dynamic_v1 | France | 0.6144453347578348 | 0.5825 | 1.2 | 0.44 | R32 |
| dynamic_v1 | Germany | 0.6250754830917874 |  |  | 0.54 | R16 |
| dynamic_v1 | Iran | 0.5613439078282829 | 0.6445833333333334 | 1.4 | 0.66 | QF |
| dynamic_v1 | Morocco | 0.7382102272727273 | 0.7687499999999999 | 2.6666666666666665 | 0.32 | R16 |
| dynamic_v1 | Portugal | 0.65228851010101 | 0.6711805555555556 | 1.8333333333333333 | 0.46 | R32 |
| dynamic_v1 | Spain | 0.6080765335648148 | 0.5145833333333334 | 0.5 | 0.48 | R16 |

### Notable Pair Comparison
| comparison | model_variant | team | qualification_rate | final_rate | champion_rate | average_path_difficulty | top_10_exposure_before_final_rate | most_common_r32 | most_common_r16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Argentina vs Brazil | dynamic_v1 | Argentina | 0.82 | 0.14 | 0.06 | 0.6210069444444445 | 0.48 | Spain | Belgium |
| Argentina vs Brazil | dynamic_v1 | Brazil | 0.9 | 0.14 | 0.04 | 0.6881520061728396 | 0.5 | Netherlands | Morocco |
| Morocco vs France | dynamic_v1 | Morocco | 0.88 | 0.08 | 0.06 | 0.7382102272727273 | 0.6799999999999999 | Japan | Brazil |
| Morocco vs France | dynamic_v1 | France | 0.78 | 0.12 | 0.1 | 0.6144453347578348 | 0.56 | Sweden | Germany |
| Iran vs Germany | dynamic_v1 | Iran | 0.88 | 0.16 | 0.1 | 0.5613439078282829 | 0.33999999999999997 | Turkey | Algeria |
| Iran vs Germany | dynamic_v1 | Germany | 0.92 | 0.02 | 0.0 | 0.6250754830917874 | 0.45999999999999996 | Turkey | France |
| Belgium vs England | dynamic_v1 | Belgium | 0.94 | 0.2 | 0.12 | 0.6026226359338062 | 0.54 | Mexico | Australia |
| Belgium vs England | dynamic_v1 | England | 1.0 | 0.1 | 0.04 | 0.584826388888889 | 0.5 | Portugal | Spain |
| Portugal vs Spain | dynamic_v1 | Portugal | 0.88 | 0.16 | 0.12 | 0.65228851010101 | 0.54 | England | Australia |
| Portugal vs Spain | dynamic_v1 | Spain | 0.96 | 0.08 | 0.04 | 0.6080765335648148 | 0.52 | Algeria | Croatia |


## Elite Exposure
| model_variant | team | round | reached_round_count | top_5_opponent_rate | top_10_opponent_rate | top_16_opponent_rate | bottom_16_opponent_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | final | 7 | 0.42857142857142855 | 0.42857142857142855 | 0.5714285714285714 | 0.0 |
| dynamic_v1 | Argentina | quarter_final | 20 | 0.05 | 0.45 | 0.45 | 0.05 |
| dynamic_v1 | Argentina | round_of_16 | 29 | 0.0 | 0.06896551724137931 | 0.20689655172413793 | 0.10344827586206896 |
| dynamic_v1 | Argentina | round_of_32 | 41 | 0.2682926829268293 | 0.2682926829268293 | 0.4634146341463415 | 0.34146341463414637 |
| dynamic_v1 | Argentina | semi_final | 11 | 0.2727272727272727 | 0.5454545454545454 | 0.8181818181818182 | 0.09090909090909091 |
| dynamic_v1 | Belgium | final | 10 | 0.3 | 0.5 | 0.7 | 0.0 |
| dynamic_v1 | Belgium | quarter_final | 27 | 0.2962962962962963 | 0.5555555555555556 | 0.6666666666666666 | 0.037037037037037035 |
| dynamic_v1 | Belgium | round_of_16 | 35 | 0.2 | 0.34285714285714286 | 0.37142857142857144 | 0.14285714285714285 |
| dynamic_v1 | Belgium | round_of_32 | 47 | 0.0425531914893617 | 0.06382978723404255 | 0.40425531914893614 | 0.1702127659574468 |
| dynamic_v1 | Belgium | semi_final | 18 | 0.2222222222222222 | 0.3888888888888889 | 0.6666666666666666 | 0.1111111111111111 |
| dynamic_v1 | Brazil | final | 7 | 0.2857142857142857 | 0.42857142857142855 | 0.5714285714285714 | 0.0 |
| dynamic_v1 | Brazil | quarter_final | 17 | 0.23529411764705882 | 0.4117647058823529 | 0.8823529411764706 | 0.11764705882352941 |
| dynamic_v1 | Brazil | round_of_16 | 29 | 0.0 | 0.06896551724137931 | 0.6896551724137931 | 0.1724137931034483 |
| dynamic_v1 | Brazil | round_of_32 | 45 | 0.0 | 0.4 | 0.7333333333333333 | 0.17777777777777778 |
| dynamic_v1 | Brazil | semi_final | 12 | 0.25 | 0.3333333333333333 | 0.4166666666666667 | 0.0 |
| dynamic_v1 | England | final | 5 | 0.2 | 0.4 | 0.8 | 0.2 |
| dynamic_v1 | England | quarter_final | 22 | 0.18181818181818182 | 0.3181818181818182 | 0.5 | 0.09090909090909091 |
| dynamic_v1 | England | round_of_16 | 36 | 0.1388888888888889 | 0.1388888888888889 | 0.3888888888888889 | 0.2222222222222222 |
| dynamic_v1 | England | round_of_32 | 50 | 0.04 | 0.38 | 0.44 | 0.24 |
| dynamic_v1 | England | semi_final | 11 | 0.09090909090909091 | 0.2727272727272727 | 0.36363636363636365 | 0.09090909090909091 |
| dynamic_v1 | France | final | 6 | 0.3333333333333333 | 0.3333333333333333 | 0.3333333333333333 | 0.0 |
| dynamic_v1 | France | quarter_final | 19 | 0.3684210526315789 | 0.47368421052631576 | 0.8421052631578947 | 0.10526315789473684 |
| dynamic_v1 | France | round_of_16 | 27 | 0.0 | 0.3333333333333333 | 0.48148148148148145 | 0.1111111111111111 |
| dynamic_v1 | France | round_of_32 | 39 | 0.02564102564102564 | 0.3076923076923077 | 0.46153846153846156 | 0.358974358974359 |
| dynamic_v1 | France | semi_final | 10 | 0.1 | 0.1 | 0.3 | 0.0 |
| dynamic_v1 | Germany | final | 1 | 0.0 | 1.0 | 1.0 | 0.0 |
| dynamic_v1 | Germany | quarter_final | 12 | 0.3333333333333333 | 0.3333333333333333 | 0.6666666666666666 | 0.16666666666666666 |
| dynamic_v1 | Germany | round_of_16 | 28 | 0.2857142857142857 | 0.35714285714285715 | 0.5714285714285714 | 0.10714285714285714 |
| dynamic_v1 | Germany | round_of_32 | 46 | 0.15217391304347827 | 0.1956521739130435 | 0.4782608695652174 | 0.21739130434782608 |
| dynamic_v1 | Germany | semi_final | 4 | 0.5 | 1.0 | 1.0 | 0.0 |
| dynamic_v1 | Iran | final | 8 | 0.375 | 0.625 | 0.625 | 0.0 |
| dynamic_v1 | Iran | quarter_final | 20 | 0.35 | 0.4 | 0.45 | 0.1 |
| dynamic_v1 | Iran | round_of_16 | 30 | 0.0 | 0.16666666666666666 | 0.26666666666666666 | 0.1 |
| dynamic_v1 | Iran | round_of_32 | 44 | 0.022727272727272728 | 0.045454545454545456 | 0.38636363636363635 | 0.18181818181818182 |
| dynamic_v1 | Iran | semi_final | 14 | 0.35714285714285715 | 0.42857142857142855 | 0.6428571428571429 | 0.0 |
| dynamic_v1 | Morocco | final | 4 | 0.25 | 0.5 | 0.5 | 0.0 |
| dynamic_v1 | Morocco | quarter_final | 19 | 0.47368421052631576 | 0.6842105263157895 | 0.7894736842105263 | 0.0 |
| dynamic_v1 | Morocco | round_of_16 | 29 | 0.41379310344827586 | 0.6206896551724138 | 0.7241379310344828 | 0.1724137931034483 |
| dynamic_v1 | Morocco | round_of_32 | 44 | 0.0 | 0.3409090909090909 | 0.8409090909090909 | 0.13636363636363635 |
| dynamic_v1 | Morocco | semi_final | 9 | 0.1111111111111111 | 0.4444444444444444 | 0.6666666666666666 | 0.0 |
| dynamic_v1 | Portugal | final | 8 | 0.125 | 0.25 | 0.5 | 0.0 |
| dynamic_v1 | Portugal | quarter_final | 24 | 0.4166666666666667 | 0.4166666666666667 | 0.5416666666666666 | 0.041666666666666664 |
| dynamic_v1 | Portugal | round_of_16 | 30 | 0.03333333333333333 | 0.03333333333333333 | 0.13333333333333333 | 0.1 |
| dynamic_v1 | Portugal | round_of_32 | 44 | 0.3181818181818182 | 0.36363636363636365 | 0.6363636363636364 | 0.13636363636363635 |
| dynamic_v1 | Portugal | semi_final | 13 | 0.23076923076923078 | 0.38461538461538464 | 0.5384615384615384 | 0.0 |
| dynamic_v1 | Spain | final | 4 | 0.5 | 0.5 | 0.5 | 0.0 |
| dynamic_v1 | Spain | quarter_final | 22 | 0.0 | 0.09090909090909091 | 0.13636363636363635 | 0.0 |
| dynamic_v1 | Spain | round_of_16 | 34 | 0.14705882352941177 | 0.38235294117647056 | 0.6470588235294118 | 0.14705882352941177 |
| dynamic_v1 | Spain | round_of_32 | 48 | 0.20833333333333334 | 0.20833333333333334 | 0.20833333333333334 | 0.0 |
| dynamic_v1 | Spain | semi_final | 11 | 0.18181818181818182 | 0.36363636363636365 | 0.8181818181818182 | 0.0 |


## Model Variant Comparison
Only one model variant is present. Generate both with: `python scripts/diagnose_simulated_paths.py --config configs/final_pipeline_report_rated_fast.yaml --num-sims 2000 --seed 42 --model-variant all`.
| team | metric | baseline_v1 | baseline_v2 | delta_v2_minus_v1 | relative_delta_v2_vs_v1 |
| --- | --- | --- | --- | --- | --- |
| Argentina | champion_rate |  |  |  |  |
| Argentina | final_rate |  |  |  |  |
| Argentina | semi_final_rate |  |  |  |  |
| Argentina | qualification_rate |  |  |  |  |
| Argentina | avg_path_difficulty_when_qualified |  |  |  |  |
| Argentina | avg_path_difficulty_when_champion |  |  |  |  |
| Argentina | avoided_top_10_until_final_rate |  |  |  |  |
| Belgium | champion_rate |  |  |  |  |
| Belgium | final_rate |  |  |  |  |
| Belgium | semi_final_rate |  |  |  |  |
| Belgium | qualification_rate |  |  |  |  |
| Belgium | avg_path_difficulty_when_qualified |  |  |  |  |
| Belgium | avg_path_difficulty_when_champion |  |  |  |  |
| Belgium | avoided_top_10_until_final_rate |  |  |  |  |
| Brazil | champion_rate |  |  |  |  |
| Brazil | final_rate |  |  |  |  |
| Brazil | semi_final_rate |  |  |  |  |
| Brazil | qualification_rate |  |  |  |  |
| Brazil | avg_path_difficulty_when_qualified |  |  |  |  |
| Brazil | avg_path_difficulty_when_champion |  |  |  |  |
| Brazil | avoided_top_10_until_final_rate |  |  |  |  |
| England | champion_rate |  |  |  |  |
| England | final_rate |  |  |  |  |
| England | semi_final_rate |  |  |  |  |
| England | qualification_rate |  |  |  |  |
| England | avg_path_difficulty_when_qualified |  |  |  |  |
| England | avg_path_difficulty_when_champion |  |  |  |  |
| England | avoided_top_10_until_final_rate |  |  |  |  |
| France | champion_rate |  |  |  |  |
| France | final_rate |  |  |  |  |
| France | semi_final_rate |  |  |  |  |
| France | qualification_rate |  |  |  |  |
| France | avg_path_difficulty_when_qualified |  |  |  |  |
| France | avg_path_difficulty_when_champion |  |  |  |  |
| France | avoided_top_10_until_final_rate |  |  |  |  |
| Germany | champion_rate |  |  |  |  |
| Germany | final_rate |  |  |  |  |
| Germany | semi_final_rate |  |  |  |  |
| Germany | qualification_rate |  |  |  |  |
| Germany | avg_path_difficulty_when_qualified |  |  |  |  |
| Germany | avg_path_difficulty_when_champion |  |  |  |  |
| Germany | avoided_top_10_until_final_rate |  |  |  |  |
| Iran | champion_rate |  |  |  |  |
| Iran | final_rate |  |  |  |  |
| Iran | semi_final_rate |  |  |  |  |
| Iran | qualification_rate |  |  |  |  |
| Iran | avg_path_difficulty_when_qualified |  |  |  |  |
| Iran | avg_path_difficulty_when_champion |  |  |  |  |
| Iran | avoided_top_10_until_final_rate |  |  |  |  |
| Morocco | champion_rate |  |  |  |  |
| Morocco | final_rate |  |  |  |  |
| Morocco | semi_final_rate |  |  |  |  |
| Morocco | qualification_rate |  |  |  |  |
| Morocco | avg_path_difficulty_when_qualified |  |  |  |  |
| Morocco | avg_path_difficulty_when_champion |  |  |  |  |
| Morocco | avoided_top_10_until_final_rate |  |  |  |  |
| Portugal | champion_rate |  |  |  |  |
| Portugal | final_rate |  |  |  |  |
| Portugal | semi_final_rate |  |  |  |  |
| Portugal | qualification_rate |  |  |  |  |
| Portugal | avg_path_difficulty_when_qualified |  |  |  |  |
| Portugal | avg_path_difficulty_when_champion |  |  |  |  |
| Portugal | avoided_top_10_until_final_rate |  |  |  |  |
| Spain | champion_rate |  |  |  |  |
| Spain | final_rate |  |  |  |  |
| Spain | semi_final_rate |  |  |  |  |
| Spain | qualification_rate |  |  |  |  |
| Spain | avg_path_difficulty_when_qualified |  |  |  |  |
| Spain | avg_path_difficulty_when_champion |  |  |  |  |
| Spain | avoided_top_10_until_final_rate |  |  |  |  |
| Argentina | top_10_pre_final_exposure_rate |  |  |  |  |
| Belgium | top_10_pre_final_exposure_rate |  |  |  |  |
| Brazil | top_10_pre_final_exposure_rate |  |  |  |  |
| England | top_10_pre_final_exposure_rate |  |  |  |  |
| France | top_10_pre_final_exposure_rate |  |  |  |  |
| Germany | top_10_pre_final_exposure_rate |  |  |  |  |
| Iran | top_10_pre_final_exposure_rate |  |  |  |  |
| Morocco | top_10_pre_final_exposure_rate |  |  |  |  |
| Portugal | top_10_pre_final_exposure_rate |  |  |  |  |
| Spain | top_10_pre_final_exposure_rate |  |  |  |  |
| Argentina | most_common_r32_opponent |  |  |  |  |
| Belgium | most_common_r32_opponent |  |  |  |  |
| Brazil | most_common_r32_opponent |  |  |  |  |
| England | most_common_r32_opponent |  |  |  |  |
| France | most_common_r32_opponent |  |  |  |  |
| Germany | most_common_r32_opponent |  |  |  |  |
| Iran | most_common_r32_opponent |  |  |  |  |
| Morocco | most_common_r32_opponent |  |  |  |  |
| Portugal | most_common_r32_opponent |  |  |  |  |
| Spain | most_common_r32_opponent |  |  |  |  |
| Argentina | most_common_r16_opponent |  |  |  |  |
| Belgium | most_common_r16_opponent |  |  |  |  |
| Brazil | most_common_r16_opponent |  |  |  |  |
| England | most_common_r16_opponent |  |  |  |  |
| France | most_common_r16_opponent |  |  |  |  |
| Germany | most_common_r16_opponent |  |  |  |  |
| Iran | most_common_r16_opponent |  |  |  |  |
| Morocco | most_common_r16_opponent |  |  |  |  |
| Portugal | most_common_r16_opponent |  |  |  |  |
| Spain | most_common_r16_opponent |  |  |  |  |


## Interpretation For Surprising Teams
### Argentina
- model variant: dynamic_v1
- qualification rate: 82.0%
- champion/final/semi rates: 6.0% / 14.0% / 22.0%
- most common slots: J1 (42.0%), J2 (20.0%), J3 (20.0%)
- common opponents: R32: Spain (rank avg 20.6); R16: Belgium (rank avg 22.4); QF: Portugal (rank avg 16.4); SF: Germany (rank avg 12.8); Final: Brazil (rank avg 12.3)
- strength rank: 2
- average qualified-path difficulty: 0.621
- avoided top-10 until final rate: 52.0%
- interpretation: mostly strength-driven, with path still relevant.

### Morocco
- model variant: dynamic_v1
- qualification rate: 88.0%
- champion/final/semi rates: 6.0% / 8.0% / 18.0%
- most common slots: C1 (40.0%), C2 (36.0%), C3 (12.0%)
- common opponents: R32: Japan (rank avg 14.0); R16: Brazil (rank avg 13.6); QF: Brazil (rank avg 9.8); SF: Croatia (rank avg 12.3); Final: Senegal (rank avg 11.8)
- strength rank: 13
- average qualified-path difficulty: 0.738
- avoided top-10 until final rate: 32.0%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Iran
- model variant: dynamic_v1
- qualification rate: 88.0%
- champion/final/semi rates: 10.0% / 16.0% / 28.0%
- most common slots: G1 (42.0%), G2 (34.0%), G3 (12.0%)
- common opponents: R32: Turkey (rank avg 23.3); R16: Algeria (rank avg 21.3); QF: Spain (rank avg 14.9); SF: France (rank avg 12.8); Final: Portugal (rank avg 11.0)
- strength rank: 22
- average qualified-path difficulty: 0.561
- avoided top-10 until final rate: 66.0%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Belgium
- model variant: dynamic_v1
- qualification rate: 94.0%
- champion/final/semi rates: 12.0% / 20.0% / 36.0%
- most common slots: G1 (42.0%), G2 (26.0%), G3 (26.0%)
- common opponents: R32: Mexico (rank avg 21.7); R16: Australia (rank avg 18.6); QF: Spain (rank avg 12.4); SF: Japan (rank avg 14.6); Final: France (rank avg 11.5)
- strength rank: 17
- average qualified-path difficulty: 0.603
- avoided top-10 until final rate: 46.0%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Portugal
- model variant: dynamic_v1
- qualification rate: 88.0%
- champion/final/semi rates: 12.0% / 16.0% / 26.0%
- most common slots: K1 (44.0%), K2 (22.0%), K3 (22.0%)
- common opponents: R32: England (rank avg 16.7); R16: Australia (rank avg 24.4); QF: Argentina (rank avg 12.5); SF: South Korea (rank avg 14.2); Final: Iran (rank avg 15.4)
- strength rank: 7
- average qualified-path difficulty: 0.652
- avoided top-10 until final rate: 46.0%
- interpretation: mostly strength-driven, with path still relevant.

### Spain
- model variant: dynamic_v1
- qualification rate: 96.0%
- champion/final/semi rates: 4.0% / 8.0% / 22.0%
- most common slots: H1 (70.0%), H2 (24.0%), H3 (2.0%)
- common opponents: R32: Algeria (rank avg 20.3); R16: Croatia (rank avg 17.1); QF: Belgium (rank avg 19.5); SF: Japan (rank avg 12.5); Final: Algeria (rank avg 13.0)
- strength rank: 1
- average qualified-path difficulty: 0.608
- avoided top-10 until final rate: 48.0%
- interpretation: mostly strength-driven, with path still relevant.

### Brazil
- model variant: dynamic_v1
- qualification rate: 90.0%
- champion/final/semi rates: 4.0% / 14.0% / 24.0%
- most common slots: C1 (42.0%), C2 (32.0%), C3 (16.0%)
- common opponents: R32: Netherlands (rank avg 16.0); R16: Morocco (rank avg 17.7); QF: Morocco (rank avg 12.4); SF: Belgium (rank avg 14.4); Final: Argentina (rank avg 13.7)
- strength rank: 5
- average qualified-path difficulty: 0.688
- avoided top-10 until final rate: 50.0%
- interpretation: mostly strength-driven, with path still relevant.

### France
- model variant: dynamic_v1
- qualification rate: 78.0%
- champion/final/semi rates: 10.0% / 12.0% / 20.0%
- most common slots: I1 (42.0%), I2 (26.0%), I3 (10.0%)
- common opponents: R32: Sweden (rank avg 22.7); R16: Germany (rank avg 19.7); QF: Morocco (rank avg 12.9); SF: Iran (rank avg 17.4); Final: Belgium (rank avg 12.8)
- strength rank: 3
- average qualified-path difficulty: 0.614
- avoided top-10 until final rate: 44.0%
- interpretation: mostly strength-driven, with path still relevant.

### Germany
- model variant: dynamic_v1
- qualification rate: 92.0%
- champion/final/semi rates: 0.0% / 2.0% / 8.0%
- most common slots: E1 (54.0%), E2 (24.0%), E3 (14.0%)
- common opponents: R32: Turkey (rank avg 20.4); R16: France (rank avg 15.4); QF: Morocco (rank avg 16.5); SF: Argentina (rank avg 4.5); Final: Portugal (rank avg 7.0)
- strength rank: 10
- average qualified-path difficulty: 0.625
- avoided top-10 until final rate: 54.0%
- interpretation: mostly strength-driven, with path still relevant.

### England
- model variant: dynamic_v1
- qualification rate: 100.0%
- champion/final/semi rates: 4.0% / 10.0% / 22.0%
- most common slots: L1 (74.0%), L2 (22.0%), L3 (4.0%)
- common opponents: R32: Portugal (rank avg 19.8); R16: Spain (rank avg 21.9); QF: France (rank avg 17.5); SF: Algeria (rank avg 19.8); Final: Japan (rank avg 14.2)
- strength rank: 4
- average qualified-path difficulty: 0.585
- avoided top-10 until final rate: 50.0%
- interpretation: mostly strength-driven, with path still relevant.

## Rate Intervals
| model_variant | team | metric | count | denominator | rate | ci_lower_95 | ci_upper_95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | champion_rate | 3 | 50 | 0.06 | 0.020614596364630478 | 0.16217343370877002 |
| dynamic_v1 | Argentina | final_rate | 7 | 50 | 0.14 | 0.06950745262022862 | 0.2618645719852809 |
| dynamic_v1 | Argentina | qualification_rate | 41 | 50 | 0.82 | 0.6920368054529739 | 0.902299172675462 |
| dynamic_v1 | Argentina | top_10_pre_final_exposure_rate | 24 | 41 | 0.5853658536585366 | 0.433668353568366 | 0.7224366917466984 |
| dynamic_v1 | Belgium | champion_rate | 6 | 50 | 0.12 | 0.05617523710624647 | 0.2380507888662358 |
| dynamic_v1 | Belgium | final_rate | 10 | 50 | 0.2 | 0.11243629945973886 | 0.3303737210448524 |
| dynamic_v1 | Belgium | qualification_rate | 47 | 50 | 0.94 | 0.8378265662912299 | 0.9793854036353695 |
| dynamic_v1 | Belgium | top_10_pre_final_exposure_rate | 27 | 47 | 0.574468085106383 | 0.43281668771211546 | 0.7048658399817417 |
| dynamic_v1 | Brazil | champion_rate | 2 | 50 | 0.04 | 0.011038652660826577 | 0.13460337877954667 |
| dynamic_v1 | Brazil | final_rate | 7 | 50 | 0.14 | 0.06950745262022862 | 0.2618645719852809 |
| dynamic_v1 | Brazil | qualification_rate | 45 | 50 | 0.9 | 0.7863950966521162 | 0.956524876008429 |
| dynamic_v1 | Brazil | top_10_pre_final_exposure_rate | 25 | 45 | 0.5555555555555556 | 0.4117588341636533 | 0.6906129145096089 |
| dynamic_v1 | England | champion_rate | 2 | 50 | 0.04 | 0.011038652660826577 | 0.13460337877954667 |
| dynamic_v1 | England | final_rate | 5 | 50 | 0.1 | 0.04347512399157111 | 0.2136049033478839 |
| dynamic_v1 | England | qualification_rate | 50 | 50 | 1.0 | 0.9286499658256813 | 1.0 |
| dynamic_v1 | England | top_10_pre_final_exposure_rate | 25 | 50 | 0.5 | 0.36644286412332855 | 0.6335571358766714 |
| dynamic_v1 | France | champion_rate | 5 | 50 | 0.1 | 0.04347512399157111 | 0.2136049033478839 |
| dynamic_v1 | France | final_rate | 6 | 50 | 0.12 | 0.05617523710624647 | 0.2380507888662358 |
| dynamic_v1 | France | qualification_rate | 39 | 50 | 0.78 | 0.6475818431054045 | 0.8724621377569771 |
| dynamic_v1 | France | top_10_pre_final_exposure_rate | 28 | 39 | 0.717948717948718 | 0.5622438267752261 | 0.8345667498605671 |
| dynamic_v1 | Germany | champion_rate | 0 | 50 | 0.0 | 0.0 | 0.07135003417431873 |
| dynamic_v1 | Germany | final_rate | 1 | 50 | 0.02 | 0.0035391680889764604 | 0.10495686471836953 |
| dynamic_v1 | Germany | qualification_rate | 46 | 50 | 0.92 | 0.8116149745493629 | 0.9684509967442093 |
| dynamic_v1 | Germany | top_10_pre_final_exposure_rate | 23 | 46 | 0.5 | 0.3611870167007236 | 0.6388129832992764 |
| dynamic_v1 | Iran | champion_rate | 5 | 50 | 0.1 | 0.04347512399157111 | 0.2136049033478839 |
| dynamic_v1 | Iran | final_rate | 8 | 50 | 0.16 | 0.08337321362087696 | 0.2851448096176598 |
| dynamic_v1 | Iran | qualification_rate | 44 | 50 | 0.88 | 0.7619492111337642 | 0.9438247628937535 |
| dynamic_v1 | Iran | top_10_pre_final_exposure_rate | 17 | 44 | 0.38636363636363635 | 0.25720998886701985 | 0.5337669015379832 |
| dynamic_v1 | Morocco | champion_rate | 3 | 50 | 0.06 | 0.020614596364630478 | 0.16217343370877002 |
| dynamic_v1 | Morocco | final_rate | 4 | 50 | 0.08 | 0.031549003255790686 | 0.18838502545063704 |
| dynamic_v1 | Morocco | qualification_rate | 44 | 50 | 0.88 | 0.7619492111337642 | 0.9438247628937535 |
| dynamic_v1 | Morocco | top_10_pre_final_exposure_rate | 34 | 44 | 0.7727272727272727 | 0.6300735713298432 | 0.8715818916981491 |
| dynamic_v1 | Portugal | champion_rate | 6 | 50 | 0.12 | 0.05617523710624647 | 0.2380507888662358 |
| dynamic_v1 | Portugal | final_rate | 8 | 50 | 0.16 | 0.08337321362087696 | 0.2851448096176598 |
| dynamic_v1 | Portugal | qualification_rate | 44 | 50 | 0.88 | 0.7619492111337642 | 0.9438247628937535 |
| dynamic_v1 | Portugal | top_10_pre_final_exposure_rate | 27 | 44 | 0.6136363636363636 | 0.46623309846201666 | 0.7427900111329802 |
| dynamic_v1 | Spain | champion_rate | 2 | 50 | 0.04 | 0.011038652660826577 | 0.13460337877954667 |
| dynamic_v1 | Spain | final_rate | 4 | 50 | 0.08 | 0.031549003255790686 | 0.18838502545063704 |
| dynamic_v1 | Spain | qualification_rate | 48 | 50 | 0.96 | 0.8653966212204534 | 0.9889613473391734 |
| dynamic_v1 | Spain | top_10_pre_final_exposure_rate | 26 | 48 | 0.5416666666666666 | 0.4029083309494732 | 0.6742497814544648 |


## Recommendations For Next Modeling Step
- Recalibrate team baseline goal rates using out-of-sample validation.
- Compare baseline_v1 and baseline_v2 path-adjusted outcomes before tuning weights.
- Add a path-neutral team strength metric to separate team quality from bracket opportunity.
- Use larger simulation counts for final narrative claims.
- Only then consider model-weight tuning.
