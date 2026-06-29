# Simulated Path Analysis

## Executive Summary
- This is diagnostics only; no model, bracket, qualification, raw-data, odds, scraping, or weight tuning was performed.
- The trace sample contains `50` simulations per model variant for: dynamic_v1.
- Team strength uses `fixture_or_team_features:rating` from `data/processed/fixture_prediction_input_rated.csv`.
- High or surprising champion rates are interpreted as mixed effects from modeled team strength, group-slot paths, repeated opponents, elite-team exposure, and simulation noise.
- Simulation-noise check (dynamic_v1): Morocco vs Belgium: overlapping champion-rate CIs; Iran vs France: overlapping champion-rate CIs.

## Inputs And Methodology
- trace file: `data/processed/simulated_path_traces.csv`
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
| dynamic_v1 | Portugal | 0.88 | 0.38 | 0.26 | 0.14 |
| dynamic_v1 | Morocco | 0.86 | 0.28 | 0.2 | 0.12 |
| dynamic_v1 | Argentina | 0.92 | 0.2 | 0.12 | 0.1 |
| dynamic_v1 | England | 1.0 | 0.38 | 0.14 | 0.1 |
| dynamic_v1 | Spain | 1.0 | 0.24 | 0.16 | 0.08 |
| dynamic_v1 | Belgium | 0.98 | 0.24 | 0.1 | 0.06 |
| dynamic_v1 | Iran | 0.92 | 0.28 | 0.14 | 0.06 |
| dynamic_v1 | Brazil | 0.96 | 0.14 | 0.06 | 0.04 |
| dynamic_v1 | France | 0.84 | 0.26 | 0.1 | 0.02 |
| dynamic_v1 | Germany | 0.84 | 0.06 | 0.02 | 0.0 |

### Top 15 Champion Teams
| model_variant | team | qualification_rate | final_rate | champion_rate |
| --- | --- | --- | --- | --- |
| dynamic_v1 | Portugal | 0.88 | 0.26 | 0.14 |
| dynamic_v1 | Algeria | 0.84 | 0.16 | 0.12 |
| dynamic_v1 | Morocco | 0.86 | 0.2 | 0.12 |
| dynamic_v1 | Argentina | 0.92 | 0.12 | 0.1 |
| dynamic_v1 | England | 1.0 | 0.14 | 0.1 |
| dynamic_v1 | Spain | 1.0 | 0.16 | 0.08 |
| dynamic_v1 | Belgium | 0.98 | 0.1 | 0.06 |
| dynamic_v1 | Iran | 0.92 | 0.14 | 0.06 |
| dynamic_v1 | Australia | 0.88 | 0.06 | 0.04 |
| dynamic_v1 | Brazil | 0.96 | 0.06 | 0.04 |
| dynamic_v1 | Senegal | 0.86 | 0.08 | 0.04 |
| dynamic_v1 | France | 0.84 | 0.1 | 0.02 |
| dynamic_v1 | Ivory Coast | 0.82 | 0.04 | 0.02 |
| dynamic_v1 | Japan | 0.96 | 0.04 | 0.02 |
| dynamic_v1 | Netherlands | 0.9 | 0.02 | 0.02 |


## Group And Slot Effects
### Group Finish Outcomes
| model_variant | team | group_finish_position | count | qualified_rate_from_position | champion_rate_from_position | final_rate_from_position | average_path_difficulty_from_position |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | 1 | 22 | 1.0 | 0.13636363636363635 | 0.18181818181818182 | 0.5242503156565657 |
| dynamic_v1 | Argentina | 2 | 17 | 1.0 | 0.058823529411764705 | 0.058823529411764705 | 0.8226919934640523 |
| dynamic_v1 | Argentina | 3 | 10 | 0.7 | 0.1 | 0.1 | 0.6172371031746032 |
| dynamic_v1 | Argentina | 4 | 1 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Belgium | 1 | 20 | 1.0 | 0.05 | 0.05 | 0.5421267361111111 |
| dynamic_v1 | Belgium | 2 | 20 | 1.0 | 0.1 | 0.2 | 0.6392795138888887 |
| dynamic_v1 | Belgium | 3 | 9 | 1.0 | 0.0 | 0.0 | 0.6610725308641975 |
| dynamic_v1 | Belgium | 4 | 1 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Brazil | 1 | 18 | 1.0 | 0.0 | 0.05555555555555555 | 0.6956211419753087 |
| dynamic_v1 | Brazil | 2 | 25 | 1.0 | 0.08 | 0.08 | 0.7464097222222221 |
| dynamic_v1 | Brazil | 3 | 5 | 1.0 | 0.0 | 0.0 | 0.3166666666666667 |
| dynamic_v1 | Brazil | 4 | 2 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | England | 1 | 40 | 1.0 | 0.1 | 0.15 | 0.5675086805555556 |
| dynamic_v1 | England | 2 | 8 | 1.0 | 0.0 | 0.0 | 0.767795138888889 |
| dynamic_v1 | England | 3 | 2 | 1.0 | 0.5 | 0.5 | 0.7381944444444444 |
| dynamic_v1 | France | 1 | 22 | 1.0 | 0.045454545454545456 | 0.13636363636363635 | 0.6376104797979799 |
| dynamic_v1 | France | 2 | 14 | 1.0 | 0.0 | 0.14285714285714285 | 0.659610615079365 |
| dynamic_v1 | France | 3 | 7 | 0.8571428571428571 | 0.0 | 0.0 | 0.7847222222222223 |
| dynamic_v1 | France | 4 | 7 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Germany | 1 | 24 | 1.0 | 0.0 | 0.0 | 0.6157769097222223 |
| dynamic_v1 | Germany | 2 | 11 | 1.0 | 0.0 | 0.09090909090909091 | 0.754419191919192 |
| dynamic_v1 | Germany | 3 | 8 | 0.875 | 0.0 | 0.0 | 0.6561259920634921 |
| dynamic_v1 | Germany | 4 | 7 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Iran | 1 | 23 | 1.0 | 0.08695652173913043 | 0.13043478260869565 | 0.5557291666666667 |
| dynamic_v1 | Iran | 2 | 18 | 1.0 | 0.0 | 0.0 | 0.5834780092592592 |
| dynamic_v1 | Iran | 3 | 6 | 0.8333333333333334 | 0.16666666666666666 | 0.6666666666666666 | 0.7104166666666667 |
| dynamic_v1 | Iran | 4 | 3 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Morocco | 1 | 25 | 1.0 | 0.2 | 0.24 | 0.7456111111111112 |
| dynamic_v1 | Morocco | 2 | 14 | 1.0 | 0.07142857142857142 | 0.21428571428571427 | 0.6825892857142858 |
| dynamic_v1 | Morocco | 3 | 7 | 0.5714285714285714 | 0.0 | 0.14285714285714285 | 0.6890625 |
| dynamic_v1 | Morocco | 4 | 4 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Portugal | 1 | 30 | 1.0 | 0.06666666666666667 | 0.23333333333333334 | 0.6342534722222222 |
| dynamic_v1 | Portugal | 2 | 12 | 1.0 | 0.3333333333333333 | 0.4166666666666667 | 0.6678530092592592 |
| dynamic_v1 | Portugal | 3 | 5 | 0.4 | 0.2 | 0.2 | 0.54921875 |
| dynamic_v1 | Portugal | 4 | 3 | 0.0 | 0.0 | 0.0 |  |
| dynamic_v1 | Spain | 1 | 45 | 1.0 | 0.08888888888888889 | 0.17777777777777778 | 0.6799228395061728 |
| dynamic_v1 | Spain | 2 | 3 | 1.0 | 0.0 | 0.0 | 0.6527777777777778 |
| dynamic_v1 | Spain | 3 | 2 | 1.0 | 0.0 | 0.0 | 0.5703125 |

### Slot Distribution And Outcomes
| model_variant | team | qualified_as | frequency_over_all_sims | frequency_given_qualified | champion_rate_from_slot | final_rate_from_slot | semi_final_rate_from_slot |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | J1 | 0.44 | 0.4782608695652174 | 0.13636363636363635 | 0.18181818181818182 | 0.2727272727272727 |
| dynamic_v1 | Argentina | J2 | 0.34 | 0.3695652173913043 | 0.058823529411764705 | 0.058823529411764705 | 0.11764705882352941 |
| dynamic_v1 | Argentina | J3 | 0.14 | 0.15217391304347827 | 0.14285714285714285 | 0.14285714285714285 | 0.2857142857142857 |
| dynamic_v1 | Belgium | G1 | 0.4 | 0.40816326530612246 | 0.05 | 0.05 | 0.35 |
| dynamic_v1 | Belgium | G2 | 0.4 | 0.40816326530612246 | 0.1 | 0.2 | 0.25 |
| dynamic_v1 | Belgium | G3 | 0.18 | 0.1836734693877551 | 0.0 | 0.0 | 0.0 |
| dynamic_v1 | Brazil | C1 | 0.36 | 0.375 | 0.0 | 0.05555555555555555 | 0.1111111111111111 |
| dynamic_v1 | Brazil | C2 | 0.5 | 0.5208333333333334 | 0.08 | 0.08 | 0.2 |
| dynamic_v1 | Brazil | C3 | 0.1 | 0.10416666666666667 | 0.0 | 0.0 | 0.0 |
| dynamic_v1 | England | L1 | 0.8 | 0.8 | 0.1 | 0.15 | 0.425 |
| dynamic_v1 | England | L2 | 0.16 | 0.16 | 0.0 | 0.0 | 0.125 |
| dynamic_v1 | England | L3 | 0.04 | 0.04 | 0.5 | 0.5 | 0.5 |
| dynamic_v1 | France | I1 | 0.44 | 0.5238095238095238 | 0.045454545454545456 | 0.13636363636363635 | 0.36363636363636365 |
| dynamic_v1 | France | I2 | 0.28 | 0.3333333333333333 | 0.0 | 0.14285714285714285 | 0.35714285714285715 |
| dynamic_v1 | France | I3 | 0.12 | 0.14285714285714285 | 0.0 | 0.0 | 0.0 |
| dynamic_v1 | Germany | E1 | 0.48 | 0.5714285714285714 | 0.0 | 0.0 | 0.041666666666666664 |
| dynamic_v1 | Germany | E2 | 0.22 | 0.2619047619047619 | 0.0 | 0.09090909090909091 | 0.09090909090909091 |
| dynamic_v1 | Germany | E3 | 0.14 | 0.16666666666666666 | 0.0 | 0.0 | 0.14285714285714285 |
| dynamic_v1 | Iran | G1 | 0.46 | 0.5 | 0.08695652173913043 | 0.13043478260869565 | 0.30434782608695654 |
| dynamic_v1 | Iran | G2 | 0.36 | 0.391304347826087 | 0.0 | 0.0 | 0.16666666666666666 |
| dynamic_v1 | Iran | G3 | 0.1 | 0.10869565217391304 | 0.2 | 0.8 | 0.8 |
| dynamic_v1 | Morocco | C1 | 0.5 | 0.5813953488372093 | 0.2 | 0.24 | 0.36 |
| dynamic_v1 | Morocco | C2 | 0.28 | 0.32558139534883723 | 0.07142857142857142 | 0.21428571428571427 | 0.2857142857142857 |
| dynamic_v1 | Morocco | C3 | 0.08 | 0.09302325581395349 | 0.0 | 0.25 | 0.25 |
| dynamic_v1 | Portugal | K1 | 0.6 | 0.6818181818181818 | 0.06666666666666667 | 0.23333333333333334 | 0.4 |
| dynamic_v1 | Portugal | K2 | 0.24 | 0.2727272727272727 | 0.3333333333333333 | 0.4166666666666667 | 0.4166666666666667 |
| dynamic_v1 | Portugal | K3 | 0.04 | 0.045454545454545456 | 0.5 | 0.5 | 1.0 |
| dynamic_v1 | Spain | H1 | 0.9 | 0.9 | 0.08888888888888889 | 0.17777777777777778 | 0.26666666666666666 |
| dynamic_v1 | Spain | H2 | 0.06 | 0.06 | 0.0 | 0.0 | 0.0 |
| dynamic_v1 | Spain | H3 | 0.04 | 0.04 | 0.0 | 0.0 | 0.0 |


## Opponent Frequency By Round
| model_variant | team | round | opponent | count | frequency_over_all_sims | frequency_given_reached_round |
| --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | final | Algeria | 2 | 0.04 | 0.3333333333333333 |
| dynamic_v1 | Argentina | final | Belgium | 1 | 0.02 | 0.1666666666666666 |
| dynamic_v1 | Argentina | final | Spain | 1 | 0.02 | 0.1666666666666666 |
| dynamic_v1 | Argentina | final | Morocco | 1 | 0.02 | 0.1666666666666666 |
| dynamic_v1 | Argentina | final | Senegal | 1 | 0.02 | 0.1666666666666666 |
| dynamic_v1 | Argentina | quarter_final | Portugal | 8 | 0.16 | 0.3478260869565217 |
| dynamic_v1 | Argentina | quarter_final | Belgium | 4 | 0.08 | 0.1739130434782608 |
| dynamic_v1 | Argentina | quarter_final | Iran | 2 | 0.04 | 0.0869565217391304 |
| dynamic_v1 | Argentina | quarter_final | Turkey | 2 | 0.04 | 0.0869565217391304 |
| dynamic_v1 | Argentina | quarter_final | Spain | 1 | 0.02 | 0.0434782608695652 |
| dynamic_v1 | Argentina | quarter_final | Canada | 1 | 0.02 | 0.0434782608695652 |
| dynamic_v1 | Argentina | quarter_final | England | 1 | 0.02 | 0.0434782608695652 |
| dynamic_v1 | Argentina | quarter_final | Uzbekistan | 1 | 0.02 | 0.0434782608695652 |
| dynamic_v1 | Argentina | quarter_final | South Korea | 1 | 0.02 | 0.0434782608695652 |
| dynamic_v1 | Argentina | quarter_final | Australia | 1 | 0.02 | 0.0434782608695652 |
| dynamic_v1 | Argentina | quarter_final | United States | 1 | 0.02 | 0.0434782608695652 |
| dynamic_v1 | Argentina | round_of_16 | Canada | 5 | 0.1 | 0.1351351351351351 |
| dynamic_v1 | Argentina | round_of_16 | Algeria | 3 | 0.06 | 0.081081081081081 |
| dynamic_v1 | Argentina | round_of_16 | Iran | 3 | 0.06 | 0.081081081081081 |
| dynamic_v1 | Argentina | round_of_16 | Colombia | 3 | 0.06 | 0.081081081081081 |
| dynamic_v1 | Argentina | round_of_16 | Democratic Republic of the Congo | 3 | 0.06 | 0.081081081081081 |
| dynamic_v1 | Argentina | round_of_16 | Austria | 2 | 0.04 | 0.054054054054054 |
| dynamic_v1 | Argentina | round_of_16 | Jordan | 2 | 0.04 | 0.054054054054054 |
| dynamic_v1 | Argentina | round_of_16 | Portugal | 2 | 0.04 | 0.054054054054054 |
| dynamic_v1 | Argentina | round_of_16 | New Zealand | 2 | 0.04 | 0.054054054054054 |
| dynamic_v1 | Argentina | round_of_16 | Croatia | 2 | 0.04 | 0.054054054054054 |
| dynamic_v1 | Argentina | round_of_16 | Egypt | 2 | 0.04 | 0.054054054054054 |
| dynamic_v1 | Argentina | round_of_16 | Cape Verde | 1 | 0.02 | 0.027027027027027 |
| dynamic_v1 | Argentina | round_of_16 | Uruguay | 1 | 0.02 | 0.027027027027027 |
| dynamic_v1 | Argentina | round_of_16 | Mexico | 1 | 0.02 | 0.027027027027027 |
| dynamic_v1 | Argentina | round_of_16 | Uzbekistan | 1 | 0.02 | 0.027027027027027 |
| dynamic_v1 | Argentina | round_of_16 | Switzerland | 1 | 0.02 | 0.027027027027027 |
| dynamic_v1 | Argentina | round_of_16 | Senegal | 1 | 0.02 | 0.027027027027027 |
| dynamic_v1 | Argentina | round_of_16 | Belgium | 1 | 0.02 | 0.027027027027027 |
| dynamic_v1 | Argentina | round_of_16 | Bosnia and Herzegovina | 1 | 0.02 | 0.027027027027027 |
| dynamic_v1 | Argentina | round_of_32 | Spain | 17 | 0.34 | 0.3695652173913043 |
| dynamic_v1 | Argentina | round_of_32 | Uruguay | 12 | 0.24 | 0.2608695652173913 |
| dynamic_v1 | Argentina | round_of_32 | Saudi Arabia | 7 | 0.14 | 0.1521739130434782 |
| dynamic_v1 | Argentina | round_of_32 | Switzerland | 5 | 0.1 | 0.108695652173913 |
| dynamic_v1 | Argentina | round_of_32 | Cape Verde | 3 | 0.06 | 0.0652173913043478 |
| dynamic_v1 | Argentina | round_of_32 | United States | 1 | 0.02 | 0.0217391304347826 |
| dynamic_v1 | Argentina | round_of_32 | Australia | 1 | 0.02 | 0.0217391304347826 |
| dynamic_v1 | Argentina | semi_final | England | 2 | 0.04 | 0.2 |
| dynamic_v1 | Argentina | semi_final | France | 2 | 0.04 | 0.2 |
| dynamic_v1 | Argentina | semi_final | Canada | 1 | 0.02 | 0.1 |
| dynamic_v1 | Argentina | semi_final | Switzerland | 1 | 0.02 | 0.1 |
| dynamic_v1 | Argentina | semi_final | Senegal | 1 | 0.02 | 0.1 |
| dynamic_v1 | Argentina | semi_final | South Korea | 1 | 0.02 | 0.1 |
| dynamic_v1 | Argentina | semi_final | Norway | 1 | 0.02 | 0.1 |
| dynamic_v1 | Argentina | semi_final | Morocco | 1 | 0.02 | 0.1 |
| dynamic_v1 | Belgium | final | France | 2 | 0.04 | 0.4 |
| dynamic_v1 | Belgium | final | Morocco | 1 | 0.02 | 0.2 |
| dynamic_v1 | Belgium | final | Argentina | 1 | 0.02 | 0.2 |
| dynamic_v1 | Belgium | final | Spain | 1 | 0.02 | 0.2 |
| dynamic_v1 | Belgium | quarter_final | Argentina | 4 | 0.08 | 0.1818181818181818 |
| dynamic_v1 | Belgium | quarter_final | Algeria | 4 | 0.08 | 0.1818181818181818 |
| dynamic_v1 | Belgium | quarter_final | Spain | 3 | 0.06 | 0.1363636363636363 |
| dynamic_v1 | Belgium | quarter_final | Portugal | 2 | 0.04 | 0.0909090909090909 |
| dynamic_v1 | Belgium | quarter_final | Canada | 2 | 0.04 | 0.0909090909090909 |
| dynamic_v1 | Belgium | quarter_final | Austria | 2 | 0.04 | 0.0909090909090909 |
| dynamic_v1 | Belgium | quarter_final | Croatia | 2 | 0.04 | 0.0909090909090909 |
| dynamic_v1 | Belgium | quarter_final | Turkey | 1 | 0.02 | 0.0454545454545454 |
| dynamic_v1 | Belgium | quarter_final | Brazil | 1 | 0.02 | 0.0454545454545454 |
| dynamic_v1 | Belgium | quarter_final | England | 1 | 0.02 | 0.0454545454545454 |
| dynamic_v1 | Belgium | round_of_16 | Australia | 6 | 0.12 | 0.1935483870967742 |
| dynamic_v1 | Belgium | round_of_16 | Portugal | 4 | 0.08 | 0.1290322580645161 |
| dynamic_v1 | Belgium | round_of_16 | United States | 3 | 0.06 | 0.0967741935483871 |
| dynamic_v1 | Belgium | round_of_16 | Algeria | 3 | 0.06 | 0.0967741935483871 |
| dynamic_v1 | Belgium | round_of_16 | Colombia | 2 | 0.04 | 0.064516129032258 |
| dynamic_v1 | Belgium | round_of_16 | Turkey | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Democratic Republic of the Congo | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Uruguay | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Germany | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Switzerland | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | England | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Qatar | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | France | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Senegal | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Panama | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Uzbekistan | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Ivory Coast | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_16 | Argentina | 1 | 0.02 | 0.032258064516129 |
| dynamic_v1 | Belgium | round_of_32 | Turkey | 7 | 0.14 | 0.1428571428571428 |
| dynamic_v1 | Belgium | round_of_32 | Australia | 6 | 0.12 | 0.1224489795918367 |
| dynamic_v1 | Belgium | round_of_32 | United States | 5 | 0.1 | 0.1020408163265306 |
| dynamic_v1 | Belgium | round_of_32 | Czech Republic | 5 | 0.1 | 0.1020408163265306 |
| dynamic_v1 | Belgium | round_of_32 | South Korea | 4 | 0.08 | 0.0816326530612244 |
| dynamic_v1 | Belgium | round_of_32 | South Africa | 4 | 0.08 | 0.0816326530612244 |
| dynamic_v1 | Belgium | round_of_32 | Canada | 3 | 0.06 | 0.0612244897959183 |
| dynamic_v1 | Belgium | round_of_32 | Switzerland | 3 | 0.06 | 0.0612244897959183 |
| dynamic_v1 | Belgium | round_of_32 | Senegal | 2 | 0.04 | 0.0408163265306122 |
| dynamic_v1 | Belgium | round_of_32 | Cape Verde | 2 | 0.04 | 0.0408163265306122 |
| dynamic_v1 | Belgium | round_of_32 | France | 2 | 0.04 | 0.0408163265306122 |
| dynamic_v1 | Belgium | round_of_32 | Paraguay | 2 | 0.04 | 0.0408163265306122 |
| dynamic_v1 | Belgium | round_of_32 | Ivory Coast | 1 | 0.02 | 0.0204081632653061 |
| dynamic_v1 | Belgium | round_of_32 | Norway | 1 | 0.02 | 0.0204081632653061 |
| dynamic_v1 | Belgium | round_of_32 | Spain | 1 | 0.02 | 0.0204081632653061 |
| dynamic_v1 | Belgium | round_of_32 | Jordan | 1 | 0.02 | 0.0204081632653061 |
| dynamic_v1 | Belgium | semi_final | Morocco | 5 | 0.1 | 0.4166666666666667 |
| dynamic_v1 | Belgium | semi_final | England | 2 | 0.04 | 0.1666666666666666 |
| dynamic_v1 | Belgium | semi_final | Portugal | 1 | 0.02 | 0.0833333333333333 |
| dynamic_v1 | Belgium | semi_final | Norway | 1 | 0.02 | 0.0833333333333333 |
| dynamic_v1 | Belgium | semi_final | Netherlands | 1 | 0.02 | 0.0833333333333333 |
| dynamic_v1 | Belgium | semi_final | Senegal | 1 | 0.02 | 0.0833333333333333 |
| dynamic_v1 | Belgium | semi_final | Ivory Coast | 1 | 0.02 | 0.0833333333333333 |
| dynamic_v1 | Brazil | final | Portugal | 2 | 0.04 | 0.6666666666666666 |
| dynamic_v1 | Brazil | final | Egypt | 1 | 0.02 | 0.3333333333333333 |
| dynamic_v1 | Brazil | quarter_final | France | 6 | 0.12 | 0.375 |
| dynamic_v1 | Brazil | quarter_final | Netherlands | 3 | 0.06 | 0.1875 |
| dynamic_v1 | Brazil | quarter_final | Australia | 2 | 0.04 | 0.125 |
| dynamic_v1 | Brazil | quarter_final | Norway | 1 | 0.02 | 0.0625 |
| dynamic_v1 | Brazil | quarter_final | Ivory Coast | 1 | 0.02 | 0.0625 |
| dynamic_v1 | Brazil | quarter_final | Belgium | 1 | 0.02 | 0.0625 |
| dynamic_v1 | Brazil | quarter_final | Japan | 1 | 0.02 | 0.0625 |
| dynamic_v1 | Brazil | quarter_final | Germany | 1 | 0.02 | 0.0625 |
| dynamic_v1 | Brazil | round_of_16 | Morocco | 14 | 0.28 | 0.4375 |
| dynamic_v1 | Brazil | round_of_16 | Japan | 7 | 0.14 | 0.21875 |
| dynamic_v1 | Brazil | round_of_16 | Netherlands | 5 | 0.1 | 0.15625 |
| dynamic_v1 | Brazil | round_of_16 | Tunisia | 2 | 0.04 | 0.0625 |
| dynamic_v1 | Brazil | round_of_16 | France | 1 | 0.02 | 0.03125 |
| dynamic_v1 | Brazil | round_of_16 | Haiti | 1 | 0.02 | 0.03125 |
| dynamic_v1 | Brazil | round_of_16 | Sweden | 1 | 0.02 | 0.03125 |
| dynamic_v1 | Brazil | round_of_16 | Norway | 1 | 0.02 | 0.03125 |
| dynamic_v1 | Brazil | round_of_32 | Japan | 21 | 0.42 | 0.4375 |
| dynamic_v1 | Brazil | round_of_32 | Netherlands | 13 | 0.26 | 0.2708333333333333 |
| dynamic_v1 | Brazil | round_of_32 | Tunisia | 6 | 0.12 | 0.125 |
| dynamic_v1 | Brazil | round_of_32 | Sweden | 3 | 0.06 | 0.0625 |
| dynamic_v1 | Brazil | round_of_32 | Ivory Coast | 2 | 0.04 | 0.0416666666666666 |
| dynamic_v1 | Brazil | round_of_32 | Curaçao | 2 | 0.04 | 0.0416666666666666 |
| dynamic_v1 | Brazil | round_of_32 | South Africa | 1 | 0.02 | 0.0208333333333333 |
| dynamic_v1 | Brazil | semi_final | Spain | 3 | 0.06 | 0.4285714285714285 |
| dynamic_v1 | Brazil | semi_final | Croatia | 2 | 0.04 | 0.2857142857142857 |
| dynamic_v1 | Brazil | semi_final | Iran | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | Brazil | semi_final | Algeria | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | England | final | Morocco | 3 | 0.06 | 0.4285714285714285 |
| dynamic_v1 | England | final | France | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | England | final | Australia | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | England | final | Iran | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | England | final | Algeria | 1 | 0.02 | 0.1428571428571428 |
| dynamic_v1 | England | quarter_final | Senegal | 6 | 0.12 | 0.2142857142857142 |
| dynamic_v1 | England | quarter_final | France | 3 | 0.06 | 0.1071428571428571 |
| dynamic_v1 | England | quarter_final | Germany | 3 | 0.06 | 0.1071428571428571 |
| dynamic_v1 | England | quarter_final | South Korea | 2 | 0.04 | 0.0714285714285714 |
| dynamic_v1 | England | quarter_final | Switzerland | 2 | 0.04 | 0.0714285714285714 |
| dynamic_v1 | England | quarter_final | Norway | 2 | 0.04 | 0.0714285714285714 |
| dynamic_v1 | England | quarter_final | Canada | 2 | 0.04 | 0.0714285714285714 |
| dynamic_v1 | England | quarter_final | Ecuador | 1 | 0.02 | 0.0357142857142857 |
| dynamic_v1 | England | quarter_final | South Africa | 1 | 0.02 | 0.0357142857142857 |
| dynamic_v1 | England | quarter_final | Australia | 1 | 0.02 | 0.0357142857142857 |
| dynamic_v1 | England | quarter_final | Ivory Coast | 1 | 0.02 | 0.0357142857142857 |
| dynamic_v1 | England | quarter_final | Argentina | 1 | 0.02 | 0.0357142857142857 |
| dynamic_v1 | England | quarter_final | Mexico | 1 | 0.02 | 0.0357142857142857 |
| dynamic_v1 | England | quarter_final | Curaçao | 1 | 0.02 | 0.0357142857142857 |
| dynamic_v1 | England | quarter_final | Belgium | 1 | 0.02 | 0.0357142857142857 |
| dynamic_v1 | England | round_of_16 | Mexico | 7 | 0.14 | 0.1842105263157894 |
| dynamic_v1 | England | round_of_16 | Czech Republic | 4 | 0.08 | 0.1052631578947368 |
| dynamic_v1 | England | round_of_16 | Germany | 3 | 0.06 | 0.0789473684210526 |
| dynamic_v1 | England | round_of_16 | Uruguay | 3 | 0.06 | 0.0789473684210526 |
| dynamic_v1 | England | round_of_16 | South Africa | 3 | 0.06 | 0.0789473684210526 |
| dynamic_v1 | England | round_of_16 | South Korea | 3 | 0.06 | 0.0789473684210526 |


## Opponent Strength And Path Difficulty
### Average Opponent Strength By Round
| model_variant | team | round | reached_round_rate | avg_opponent_strength_rank | difficulty_index_mean | top_10_opponent_rate | bottom_16_opponent_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | round_of_32 | 0.92 | 15.41304347826087 | 0.6739130434782609 | 0.3695652173913043 | 0.21739130434782608 |
| dynamic_v1 | Argentina | round_of_16 | 0.74 | 22.513513513513512 | 0.509572072072072 | 0.13513513513513514 | 0.1891891891891892 |
| dynamic_v1 | Argentina | quarter_final | 0.46 | 14.043478260869565 | 0.7028985507246377 | 0.43478260869565216 | 0.0 |
| dynamic_v1 | Argentina | semi_final | 0.2 | 11.8 | 0.7552083333333333 | 0.4 | 0.0 |
| dynamic_v1 | Argentina | final | 0.12 | 16.0 | 0.654513888888889 | 0.16666666666666666 | 0.0 |
| dynamic_v1 | Morocco | round_of_32 | 0.86 | 15.720930232558139 | 0.6787790697674417 | 0.3953488372093023 | 0.20930232558139536 |
| dynamic_v1 | Morocco | round_of_16 | 0.62 | 11.870967741935484 | 0.7620967741935486 | 0.6129032258064516 | 0.12903225806451613 |
| dynamic_v1 | Morocco | quarter_final | 0.34 | 13.470588235294118 | 0.7230392156862745 | 0.5882352941176471 | 0.11764705882352941 |
| dynamic_v1 | Morocco | semi_final | 0.28 | 11.642857142857142 | 0.7529761904761905 | 0.42857142857142855 | 0.0 |
| dynamic_v1 | Morocco | final | 0.2 | 12.5 | 0.7375 | 0.5 | 0.0 |
| dynamic_v1 | Iran | round_of_32 | 0.92 | 21.5 | 0.5314764492753622 | 0.021739130434782608 | 0.10869565217391304 |
| dynamic_v1 | Iran | round_of_16 | 0.64 | 17.5 | 0.6266276041666666 | 0.375 | 0.09375 |
| dynamic_v1 | Iran | quarter_final | 0.4 | 18.7 | 0.5958333333333334 | 0.35 | 0.2 |
| dynamic_v1 | Iran | semi_final | 0.28 | 14.071428571428571 | 0.7113095238095238 | 0.35714285714285715 | 0.07142857142857142 |
| dynamic_v1 | Iran | final | 0.14 | 11.142857142857142 | 0.7752976190476192 | 0.5714285714285714 | 0.0 |
| dynamic_v1 | Belgium | round_of_32 | 0.98 | 22.877551020408163 | 0.4980867346938776 | 0.061224489795918366 | 0.12244897959183673 |
| dynamic_v1 | Belgium | round_of_16 | 0.62 | 18.06451612903226 | 0.6108870967741935 | 0.3225806451612903 | 0.06451612903225806 |
| dynamic_v1 | Belgium | quarter_final | 0.44 | 11.681818181818182 | 0.7552083333333333 | 0.5 | 0.0 |
| dynamic_v1 | Belgium | semi_final | 0.24 | 12.416666666666666 | 0.7491319444444445 | 0.3333333333333333 | 0.0 |
| dynamic_v1 | Belgium | final | 0.1 | 4.4 | 0.9270833333333334 | 0.8 | 0.0 |
| dynamic_v1 | Portugal | round_of_32 | 0.88 | 20.977272727272727 | 0.5449810606060606 | 0.20454545454545456 | 0.20454545454545456 |
| dynamic_v1 | Portugal | round_of_16 | 0.72 | 17.88888888888889 | 0.6125578703703702 | 0.2222222222222222 | 0.05555555555555555 |
| dynamic_v1 | Portugal | quarter_final | 0.44 | 13.636363636363637 | 0.7083333333333333 | 0.36363636363636365 | 0.0 |
| dynamic_v1 | Portugal | semi_final | 0.38 | 11.31578947368421 | 0.7664473684210528 | 0.5263157894736842 | 0.05263157894736842 |
| dynamic_v1 | Portugal | final | 0.26 | 13.615384615384615 | 0.7139423076923077 | 0.46153846153846156 | 0.0 |
| dynamic_v1 | Spain | round_of_32 | 1.0 | 16.74 | 0.636875 | 0.34 | 0.0 |
| dynamic_v1 | Spain | round_of_16 | 0.54 | 15.185185185185185 | 0.6782407407407407 | 0.4444444444444444 | 0.07407407407407407 |
| dynamic_v1 | Spain | quarter_final | 0.38 | 22.473684210526315 | 0.506030701754386 | 0.05263157894736842 | 0.05263157894736842 |
| dynamic_v1 | Spain | semi_final | 0.24 | 9.5 | 0.8159722222222222 | 0.5 | 0.0 |
| dynamic_v1 | Spain | final | 0.16 | 15.0 | 0.6783854166666667 | 0.375 | 0.0 |
| dynamic_v1 | Brazil | round_of_32 | 0.96 | 17.6875 | 0.6341145833333334 | 0.2708333333333333 | 0.25 |
| dynamic_v1 | Brazil | round_of_16 | 0.64 | 14.4375 | 0.7076822916666667 | 0.1875 | 0.125 |
| dynamic_v1 | Brazil | quarter_final | 0.32 | 10.375 | 0.79296875 | 0.625 | 0.0 |
| dynamic_v1 | Brazil | semi_final | 0.14 | 11.142857142857142 | 0.7663690476190477 | 0.42857142857142855 | 0.0 |
| dynamic_v1 | Brazil | final | 0.06 | 14.666666666666666 | 0.6944444444444445 | 0.6666666666666666 | 0.0 |
| dynamic_v1 | France | round_of_32 | 0.84 | 18.452380952380953 | 0.6088789682539683 | 0.40476190476190477 | 0.23809523809523808 |
| dynamic_v1 | France | round_of_16 | 0.52 | 22.96153846153846 | 0.5028044871794872 | 0.23076923076923078 | 0.19230769230769232 |
| dynamic_v1 | France | quarter_final | 0.42 | 10.285714285714286 | 0.7976190476190477 | 0.5238095238095238 | 0.047619047619047616 |
| dynamic_v1 | France | semi_final | 0.26 | 12.461538461538462 | 0.7411858974358974 | 0.6153846153846154 | 0.07692307692307693 |
| dynamic_v1 | France | final | 0.1 | 11.6 | 0.7604166666666667 | 0.4 | 0.0 |
| dynamic_v1 | Germany | round_of_32 | 0.84 | 18.095238095238095 | 0.6106150793650793 | 0.16666666666666666 | 0.09523809523809523 |
| dynamic_v1 | Germany | round_of_16 | 0.52 | 14.961538461538462 | 0.6875 | 0.38461538461538464 | 0.15384615384615385 |
| dynamic_v1 | Germany | quarter_final | 0.2 | 13.2 | 0.7270833333333334 | 0.4 | 0.1 |
| dynamic_v1 | Germany | semi_final | 0.06 | 14.666666666666666 | 0.6875 | 0.3333333333333333 | 0.0 |
| dynamic_v1 | Germany | final | 0.02 | 7.0 | 0.875 | 1.0 | 0.0 |
| dynamic_v1 | England | round_of_32 | 1.0 | 18.94 | 0.595 | 0.42 | 0.22 |
| dynamic_v1 | England | round_of_16 | 0.76 | 22.789473684210527 | 0.5074013157894736 | 0.15789473684210525 | 0.21052631578947367 |
| dynamic_v1 | England | quarter_final | 0.56 | 16.821428571428573 | 0.6409970238095237 | 0.2857142857142857 | 0.07142857142857142 |
| dynamic_v1 | England | semi_final | 0.38 | 13.789473684210526 | 0.7105263157894737 | 0.47368421052631576 | 0.0 |
| dynamic_v1 | England | final | 0.14 | 15.428571428571429 | 0.675595238095238 | 0.14285714285714285 | 0.0 |

### Full-Path Difficulty
| model_variant | team | avg_path_difficulty_when_qualified | avg_path_difficulty_when_champion | avg_top_10_opponents_when_champion | avoided_top_10_until_final_rate | first_top_10_round_mode |
| --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | 0.6486941425120772 | 0.6762500000000001 | 1.4 | 0.44 | R32 |
| dynamic_v1 | Belgium | 0.6036281179138322 | 0.7666666666666666 | 2.6666666666666665 | 0.58 | R16 |
| dynamic_v1 | Brazil | 0.6825991030092592 | 0.6083333333333334 | 1.0 | 0.52 | R32 |
| dynamic_v1 | England | 0.6063819444444445 | 0.6079166666666668 | 2.0 | 0.34 | R32 |
| dynamic_v1 | France | 0.6659598214285715 | 0.775 | 3.0 | 0.42 | R32 |
| dynamic_v1 | Germany | 0.6588128306878307 |  |  | 0.62 | R16 |
| dynamic_v1 | Iran | 0.5834012681159421 | 0.6951388888888889 | 2.0 | 0.56 | R16 |
| dynamic_v1 | Morocco | 0.7198320413436693 | 0.703125 | 2.5 | 0.34 | R32 |
| dynamic_v1 | Portugal | 0.6395517676767677 | 0.643452380952381 | 1.5714285714285714 | 0.46 | R32 |
| dynamic_v1 | Spain | 0.6739097222222221 | 0.5463541666666666 | 1.25 | 0.4 | R32 |

### Notable Pair Comparison
| comparison | model_variant | team | qualification_rate | final_rate | champion_rate | average_path_difficulty | top_10_exposure_before_final_rate | most_common_r32 | most_common_r16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Argentina vs Brazil | dynamic_v1 | Argentina | 0.92 | 0.12 | 0.1 | 0.6486941425120772 | 0.56 | Spain | Canada |
| Argentina vs Brazil | dynamic_v1 | Brazil | 0.96 | 0.06 | 0.04 | 0.6825991030092592 | 0.48 | Japan | Morocco |
| Morocco vs France | dynamic_v1 | Morocco | 0.86 | 0.2 | 0.12 | 0.7198320413436693 | 0.6599999999999999 | Japan | Brazil |
| Morocco vs France | dynamic_v1 | France | 0.84 | 0.1 | 0.02 | 0.6659598214285715 | 0.5800000000000001 | Tunisia | Germany |
| Iran vs Germany | dynamic_v1 | Iran | 0.92 | 0.14 | 0.06 | 0.5834012681159421 | 0.43999999999999995 | Mexico | Portugal |
| Iran vs Germany | dynamic_v1 | Germany | 0.84 | 0.02 | 0.0 | 0.6588128306878307 | 0.38 | Turkey | France |
| Belgium vs England | dynamic_v1 | Belgium | 0.98 | 0.1 | 0.06 | 0.6036281179138322 | 0.42000000000000004 | Turkey | Australia |
| Belgium vs England | dynamic_v1 | England | 1.0 | 0.14 | 0.1 | 0.6063819444444445 | 0.6599999999999999 | Colombia | Mexico |
| Portugal vs Spain | dynamic_v1 | Portugal | 0.88 | 0.26 | 0.14 | 0.6395517676767677 | 0.54 | Croatia | Iran |
| Portugal vs Spain | dynamic_v1 | Spain | 1.0 | 0.16 | 0.08 | 0.6739097222222221 | 0.6 | Argentina | Croatia |


## Elite Exposure
| model_variant | team | round | reached_round_count | top_5_opponent_rate | top_10_opponent_rate | top_16_opponent_rate | bottom_16_opponent_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | final | 6 | 0.16666666666666666 | 0.16666666666666666 | 0.3333333333333333 | 0.0 |
| dynamic_v1 | Argentina | quarter_final | 23 | 0.08695652173913043 | 0.43478260869565216 | 0.5217391304347826 | 0.0 |
| dynamic_v1 | Argentina | round_of_16 | 37 | 0.0 | 0.13513513513513514 | 0.2702702702702703 | 0.1891891891891892 |
| dynamic_v1 | Argentina | round_of_32 | 46 | 0.3695652173913043 | 0.3695652173913043 | 0.7391304347826086 | 0.21739130434782608 |
| dynamic_v1 | Argentina | semi_final | 10 | 0.4 | 0.4 | 0.7 | 0.0 |
| dynamic_v1 | Belgium | final | 5 | 0.8 | 0.8 | 1.0 | 0.0 |
| dynamic_v1 | Belgium | quarter_final | 22 | 0.4090909090909091 | 0.5 | 0.6363636363636364 | 0.0 |
| dynamic_v1 | Belgium | round_of_16 | 31 | 0.0967741935483871 | 0.3225806451612903 | 0.41935483870967744 | 0.06451612903225806 |
| dynamic_v1 | Belgium | round_of_32 | 49 | 0.061224489795918366 | 0.061224489795918366 | 0.2857142857142857 | 0.12244897959183673 |
| dynamic_v1 | Belgium | semi_final | 12 | 0.16666666666666666 | 0.3333333333333333 | 0.8333333333333334 | 0.0 |
| dynamic_v1 | Brazil | final | 3 | 0.0 | 0.6666666666666666 | 0.6666666666666666 | 0.0 |
| dynamic_v1 | Brazil | quarter_final | 16 | 0.375 | 0.625 | 0.75 | 0.0 |
| dynamic_v1 | Brazil | round_of_16 | 32 | 0.03125 | 0.1875 | 0.875 | 0.125 |
| dynamic_v1 | Brazil | round_of_32 | 48 | 0.0 | 0.2708333333333333 | 0.7083333333333334 | 0.25 |
| dynamic_v1 | Brazil | semi_final | 7 | 0.42857142857142855 | 0.42857142857142855 | 0.7142857142857143 | 0.0 |
| dynamic_v1 | England | final | 7 | 0.14285714285714285 | 0.14285714285714285 | 0.5714285714285714 | 0.0 |
| dynamic_v1 | England | quarter_final | 28 | 0.14285714285714285 | 0.2857142857142857 | 0.4642857142857143 | 0.07142857142857142 |
| dynamic_v1 | England | round_of_16 | 38 | 0.05263157894736842 | 0.15789473684210525 | 0.42105263157894735 | 0.21052631578947367 |
| dynamic_v1 | England | round_of_32 | 50 | 0.06 | 0.42 | 0.48 | 0.22 |
| dynamic_v1 | England | semi_final | 19 | 0.10526315789473684 | 0.47368421052631576 | 0.631578947368421 | 0.0 |
| dynamic_v1 | France | final | 5 | 0.2 | 0.4 | 0.6 | 0.0 |
| dynamic_v1 | France | quarter_final | 21 | 0.42857142857142855 | 0.5238095238095238 | 0.9523809523809523 | 0.047619047619047616 |
| dynamic_v1 | France | round_of_16 | 26 | 0.038461538461538464 | 0.23076923076923078 | 0.38461538461538464 | 0.19230769230769232 |
| dynamic_v1 | France | round_of_32 | 42 | 0.07142857142857142 | 0.40476190476190477 | 0.5476190476190477 | 0.23809523809523808 |
| dynamic_v1 | France | semi_final | 13 | 0.3076923076923077 | 0.6153846153846154 | 0.6153846153846154 | 0.07692307692307693 |
| dynamic_v1 | Germany | final | 1 | 0.0 | 1.0 | 1.0 | 0.0 |
| dynamic_v1 | Germany | quarter_final | 10 | 0.4 | 0.4 | 0.7 | 0.1 |
| dynamic_v1 | Germany | round_of_16 | 26 | 0.3076923076923077 | 0.38461538461538464 | 0.6153846153846154 | 0.15384615384615385 |
| dynamic_v1 | Germany | round_of_32 | 42 | 0.14285714285714285 | 0.16666666666666666 | 0.5 | 0.09523809523809523 |
| dynamic_v1 | Germany | semi_final | 3 | 0.3333333333333333 | 0.3333333333333333 | 0.3333333333333333 | 0.0 |
| dynamic_v1 | Iran | final | 7 | 0.14285714285714285 | 0.5714285714285714 | 0.7142857142857143 | 0.0 |
| dynamic_v1 | Iran | quarter_final | 20 | 0.3 | 0.35 | 0.5 | 0.2 |
| dynamic_v1 | Iran | round_of_16 | 32 | 0.09375 | 0.375 | 0.5 | 0.09375 |
| dynamic_v1 | Iran | round_of_32 | 46 | 0.021739130434782608 | 0.021739130434782608 | 0.391304347826087 | 0.10869565217391304 |
| dynamic_v1 | Iran | semi_final | 14 | 0.14285714285714285 | 0.35714285714285715 | 0.7142857142857143 | 0.07142857142857142 |
| dynamic_v1 | Morocco | final | 10 | 0.5 | 0.5 | 0.5 | 0.0 |
| dynamic_v1 | Morocco | quarter_final | 17 | 0.35294117647058826 | 0.5882352941176471 | 0.7058823529411765 | 0.11764705882352941 |
| dynamic_v1 | Morocco | round_of_16 | 31 | 0.4838709677419355 | 0.6129032258064516 | 0.8064516129032258 | 0.12903225806451613 |
| dynamic_v1 | Morocco | round_of_32 | 43 | 0.0 | 0.3953488372093023 | 0.7674418604651163 | 0.20930232558139536 |
| dynamic_v1 | Morocco | semi_final | 14 | 0.42857142857142855 | 0.42857142857142855 | 0.42857142857142855 | 0.0 |
| dynamic_v1 | Portugal | final | 13 | 0.38461538461538464 | 0.46153846153846156 | 0.5384615384615384 | 0.0 |
| dynamic_v1 | Portugal | quarter_final | 22 | 0.36363636363636365 | 0.36363636363636365 | 0.5 | 0.0 |
| dynamic_v1 | Portugal | round_of_16 | 36 | 0.2222222222222222 | 0.2222222222222222 | 0.3055555555555556 | 0.05555555555555555 |
| dynamic_v1 | Portugal | round_of_32 | 44 | 0.1590909090909091 | 0.20454545454545456 | 0.4772727272727273 | 0.20454545454545456 |
| dynamic_v1 | Portugal | semi_final | 19 | 0.5263157894736842 | 0.5263157894736842 | 0.5789473684210527 | 0.05263157894736842 |
| dynamic_v1 | Spain | final | 8 | 0.125 | 0.375 | 0.5 | 0.0 |
| dynamic_v1 | Spain | quarter_final | 19 | 0.05263157894736842 | 0.05263157894736842 | 0.15789473684210525 | 0.05263157894736842 |
| dynamic_v1 | Spain | round_of_16 | 27 | 0.07407407407407407 | 0.4444444444444444 | 0.7037037037037037 | 0.07407407407407407 |
| dynamic_v1 | Spain | round_of_32 | 50 | 0.34 | 0.34 | 0.34 | 0.0 |
| dynamic_v1 | Spain | semi_final | 12 | 0.4166666666666667 | 0.5 | 0.9166666666666666 | 0.0 |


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
- qualification rate: 92.0%
- champion/final/semi rates: 10.0% / 12.0% / 20.0%
- most common slots: J1 (44.0%), J2 (34.0%), J3 (14.0%)
- common opponents: R32: Spain (rank avg 15.4); R16: Canada (rank avg 22.5); QF: Portugal (rank avg 14.0); SF: England (rank avg 11.8); Final: Algeria (rank avg 16.0)
- strength rank: 2
- average qualified-path difficulty: 0.649
- avoided top-10 until final rate: 44.0%
- interpretation: mostly strength-driven, with path still relevant.

### Morocco
- model variant: dynamic_v1
- qualification rate: 86.0%
- champion/final/semi rates: 12.0% / 20.0% / 28.0%
- most common slots: C1 (50.0%), C2 (28.0%), C3 (8.0%)
- common opponents: R32: Japan (rank avg 15.7); R16: Brazil (rank avg 11.9); QF: France (rank avg 13.5); SF: Belgium (rank avg 11.6); Final: England (rank avg 12.5)
- strength rank: 13
- average qualified-path difficulty: 0.720
- avoided top-10 until final rate: 34.0%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Iran
- model variant: dynamic_v1
- qualification rate: 92.0%
- champion/final/semi rates: 6.0% / 14.0% / 28.0%
- most common slots: G1 (46.0%), G2 (36.0%), G3 (10.0%)
- common opponents: R32: Mexico (rank avg 21.5); R16: Portugal (rank avg 17.5); QF: Spain (rank avg 18.7); SF: Norway (rank avg 14.1); Final: Portugal (rank avg 11.1)
- strength rank: 22
- average qualified-path difficulty: 0.583
- avoided top-10 until final rate: 56.0%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Belgium
- model variant: dynamic_v1
- qualification rate: 98.0%
- champion/final/semi rates: 6.0% / 10.0% / 24.0%
- most common slots: G1 (40.0%), G2 (40.0%), G3 (18.0%)
- common opponents: R32: Turkey (rank avg 22.9); R16: Australia (rank avg 18.1); QF: Argentina (rank avg 11.7); SF: Morocco (rank avg 12.4); Final: France (rank avg 4.4)
- strength rank: 17
- average qualified-path difficulty: 0.604
- avoided top-10 until final rate: 58.0%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Portugal
- model variant: dynamic_v1
- qualification rate: 88.0%
- champion/final/semi rates: 14.0% / 26.0% / 38.0%
- most common slots: K1 (60.0%), K2 (24.0%), K3 (4.0%)
- common opponents: R32: Croatia (rank avg 21.0); R16: Iran (rank avg 17.9); QF: Argentina (rank avg 13.6); SF: England (rank avg 11.3); Final: Iran (rank avg 13.6)
- strength rank: 7
- average qualified-path difficulty: 0.640
- avoided top-10 until final rate: 46.0%
- interpretation: mostly strength-driven, with path still relevant.

### Spain
- model variant: dynamic_v1
- qualification rate: 100.0%
- champion/final/semi rates: 8.0% / 16.0% / 24.0%
- most common slots: H1 (90.0%), H2 (6.0%), H3 (4.0%)
- common opponents: R32: Argentina (rank avg 16.7); R16: Croatia (rank avg 15.2); QF: Iran (rank avg 22.5); SF: Morocco (rank avg 9.5); Final: Portugal (rank avg 15.0)
- strength rank: 1
- average qualified-path difficulty: 0.674
- avoided top-10 until final rate: 40.0%
- interpretation: mostly strength-driven, with path still relevant.

### Brazil
- model variant: dynamic_v1
- qualification rate: 96.0%
- champion/final/semi rates: 4.0% / 6.0% / 14.0%
- most common slots: C2 (50.0%), C1 (36.0%), C3 (10.0%)
- common opponents: R32: Japan (rank avg 17.7); R16: Morocco (rank avg 14.4); QF: France (rank avg 10.4); SF: Spain (rank avg 11.1); Final: Portugal (rank avg 14.7)
- strength rank: 5
- average qualified-path difficulty: 0.683
- avoided top-10 until final rate: 52.0%
- interpretation: mostly strength-driven, with path still relevant.

### France
- model variant: dynamic_v1
- qualification rate: 84.0%
- champion/final/semi rates: 2.0% / 10.0% / 26.0%
- most common slots: I1 (44.0%), I2 (28.0%), I3 (12.0%)
- common opponents: R32: Tunisia (rank avg 18.5); R16: Germany (rank avg 23.0); QF: Morocco (rank avg 10.3); SF: Portugal (rank avg 12.5); Final: Belgium (rank avg 11.6)
- strength rank: 3
- average qualified-path difficulty: 0.666
- avoided top-10 until final rate: 42.0%
- interpretation: mostly strength-driven, with path still relevant.

### Germany
- model variant: dynamic_v1
- qualification rate: 84.0%
- champion/final/semi rates: 0.0% / 2.0% / 6.0%
- most common slots: E1 (48.0%), E2 (22.0%), E3 (14.0%)
- common opponents: R32: Turkey (rank avg 18.1); R16: France (rank avg 15.0); QF: England (rank avg 13.2); SF: Senegal (rank avg 14.7); Final: Portugal (rank avg 7.0)
- strength rank: 10
- average qualified-path difficulty: 0.659
- avoided top-10 until final rate: 62.0%
- interpretation: mostly strength-driven, with path still relevant.

### England
- model variant: dynamic_v1
- qualification rate: 100.0%
- champion/final/semi rates: 10.0% / 14.0% / 38.0%
- most common slots: L1 (80.0%), L2 (16.0%), L3 (4.0%)
- common opponents: R32: Colombia (rank avg 18.9); R16: Mexico (rank avg 22.8); QF: Senegal (rank avg 16.8); SF: Portugal (rank avg 13.8); Final: Morocco (rank avg 15.4)
- strength rank: 4
- average qualified-path difficulty: 0.606
- avoided top-10 until final rate: 34.0%
- interpretation: mostly strength-driven, with path still relevant.

## Rate Intervals
| model_variant | team | metric | count | denominator | rate | ci_lower_95 | ci_upper_95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | champion_rate | 5 | 50 | 0.1 | 0.04347512399157111 | 0.2136049033478839 |
| dynamic_v1 | Argentina | final_rate | 6 | 50 | 0.12 | 0.05617523710624647 | 0.2380507888662358 |
| dynamic_v1 | Argentina | qualification_rate | 46 | 50 | 0.92 | 0.8116149745493629 | 0.9684509967442093 |
| dynamic_v1 | Argentina | top_10_pre_final_exposure_rate | 28 | 46 | 0.6086956521739131 | 0.4645658371764493 | 0.7360697764475116 |
| dynamic_v1 | Belgium | champion_rate | 3 | 50 | 0.06 | 0.020614596364630478 | 0.16217343370877002 |
| dynamic_v1 | Belgium | final_rate | 5 | 50 | 0.1 | 0.04347512399157111 | 0.2136049033478839 |
| dynamic_v1 | Belgium | qualification_rate | 49 | 50 | 0.98 | 0.8950431352816304 | 0.9964608319110235 |
| dynamic_v1 | Belgium | top_10_pre_final_exposure_rate | 21 | 49 | 0.42857142857142855 | 0.3002310889895705 | 0.5672975248298444 |
| dynamic_v1 | Brazil | champion_rate | 2 | 50 | 0.04 | 0.011038652660826577 | 0.13460337877954667 |
| dynamic_v1 | Brazil | final_rate | 3 | 50 | 0.06 | 0.020614596364630478 | 0.16217343370877002 |
| dynamic_v1 | Brazil | qualification_rate | 48 | 50 | 0.96 | 0.8653966212204534 | 0.9889613473391734 |
| dynamic_v1 | Brazil | top_10_pre_final_exposure_rate | 24 | 48 | 0.5 | 0.36389098932037767 | 0.6361090106796223 |
| dynamic_v1 | England | champion_rate | 5 | 50 | 0.1 | 0.04347512399157111 | 0.2136049033478839 |
| dynamic_v1 | England | final_rate | 7 | 50 | 0.14 | 0.06950745262022862 | 0.2618645719852809 |
| dynamic_v1 | England | qualification_rate | 50 | 50 | 1.0 | 0.9286499658256813 | 1.0 |
| dynamic_v1 | England | top_10_pre_final_exposure_rate | 33 | 50 | 0.66 | 0.5215356854148285 | 0.7756323036493895 |
| dynamic_v1 | France | champion_rate | 1 | 50 | 0.02 | 0.0035391680889764604 | 0.10495686471836953 |
| dynamic_v1 | France | final_rate | 5 | 50 | 0.1 | 0.04347512399157111 | 0.2136049033478839 |
| dynamic_v1 | France | qualification_rate | 42 | 50 | 0.84 | 0.7148551903823401 | 0.9166267863791231 |
| dynamic_v1 | France | top_10_pre_final_exposure_rate | 29 | 42 | 0.6904761904761905 | 0.5397372223365942 | 0.8092907348027727 |
| dynamic_v1 | Germany | champion_rate | 0 | 50 | 0.0 | 0.0 | 0.07135003417431873 |
| dynamic_v1 | Germany | final_rate | 1 | 50 | 0.02 | 0.0035391680889764604 | 0.10495686471836953 |
| dynamic_v1 | Germany | qualification_rate | 42 | 50 | 0.84 | 0.7148551903823401 | 0.9166267863791231 |
| dynamic_v1 | Germany | top_10_pre_final_exposure_rate | 19 | 42 | 0.4523809523809524 | 0.3122316381863852 | 0.6005113725287732 |
| dynamic_v1 | Iran | champion_rate | 3 | 50 | 0.06 | 0.020614596364630478 | 0.16217343370877002 |
| dynamic_v1 | Iran | final_rate | 7 | 50 | 0.14 | 0.06950745262022862 | 0.2618645719852809 |
| dynamic_v1 | Iran | qualification_rate | 46 | 50 | 0.92 | 0.8116149745493629 | 0.9684509967442093 |
| dynamic_v1 | Iran | top_10_pre_final_exposure_rate | 22 | 46 | 0.4782608695652174 | 0.34124459875672114 | 0.6186282785184867 |
| dynamic_v1 | Morocco | champion_rate | 6 | 50 | 0.12 | 0.05617523710624647 | 0.2380507888662358 |
| dynamic_v1 | Morocco | final_rate | 10 | 50 | 0.2 | 0.11243629945973886 | 0.3303737210448524 |
| dynamic_v1 | Morocco | qualification_rate | 43 | 50 | 0.86 | 0.738135428014719 | 0.9304925473797714 |
| dynamic_v1 | Morocco | top_10_pre_final_exposure_rate | 33 | 43 | 0.7674418604651163 | 0.622551917005606 | 0.8684646153075517 |
| dynamic_v1 | Portugal | champion_rate | 7 | 50 | 0.14 | 0.06950745262022862 | 0.2618645719852809 |
| dynamic_v1 | Portugal | final_rate | 13 | 50 | 0.26 | 0.15871379651367384 | 0.3955342198899992 |
| dynamic_v1 | Portugal | qualification_rate | 44 | 50 | 0.88 | 0.7619492111337642 | 0.9438247628937535 |
| dynamic_v1 | Portugal | top_10_pre_final_exposure_rate | 27 | 44 | 0.6136363636363636 | 0.46623309846201666 | 0.7427900111329802 |
| dynamic_v1 | Spain | champion_rate | 4 | 50 | 0.08 | 0.031549003255790686 | 0.18838502545063704 |
| dynamic_v1 | Spain | final_rate | 8 | 50 | 0.16 | 0.08337321362087696 | 0.2851448096176598 |
| dynamic_v1 | Spain | qualification_rate | 50 | 50 | 1.0 | 0.9286499658256813 | 1.0 |
| dynamic_v1 | Spain | top_10_pre_final_exposure_rate | 30 | 50 | 0.6 | 0.4618118910275937 | 0.7239181021375425 |


## Recommendations For Next Modeling Step
- Recalibrate team baseline goal rates using out-of-sample validation.
- Compare baseline_v1 and baseline_v2 path-adjusted outcomes before tuning weights.
- Add a path-neutral team strength metric to separate team quality from bracket opportunity.
- Use larger simulation counts for final narrative claims.
- Only then consider model-weight tuning.
