# Simulated Path Diagnostics

## Run Metadata
- config path: `configs/final_pipeline_report_dynamic_fast.yaml`
- model variant: `dynamic_v1`
- resolved model variants: dynamic_v1
- number of simulations: `50`
- seed: `42`
- trace output: `data/processed/simulated_path_traces.csv`
- frequency output: `data/processed/simulated_path_opponent_frequencies.csv`
- report output: `reports/tables/simulated_path_diagnostics.md`
- diagnostic only: no model, bracket, qualification, raw-data, or tuning changes were performed.

## Trace Row Count Sanity Check
- trace rows: `2400`
- expected rows: `2400`
- status: `pass`

## Champion Rates From Trace Run
| model_variant | team | champion_rate |
| --- | --- | --- |
| dynamic_v1 | Portugal | 0.14 |
| dynamic_v1 | Algeria | 0.12 |
| dynamic_v1 | Morocco | 0.12 |
| dynamic_v1 | Argentina | 0.1 |
| dynamic_v1 | England | 0.1 |
| dynamic_v1 | Spain | 0.08 |
| dynamic_v1 | Belgium | 0.06 |
| dynamic_v1 | Iran | 0.06 |
| dynamic_v1 | Australia | 0.04 |
| dynamic_v1 | Brazil | 0.04 |
| dynamic_v1 | Senegal | 0.04 |
| dynamic_v1 | France | 0.02 |
| dynamic_v1 | Ivory Coast | 0.02 |
| dynamic_v1 | Japan | 0.02 |
| dynamic_v1 | Netherlands | 0.02 |
| dynamic_v1 | South Korea | 0.02 |
| dynamic_v1 | Austria | 0.0 |
| dynamic_v1 | Bosnia and Herzegovina | 0.0 |
| dynamic_v1 | Canada | 0.0 |
| dynamic_v1 | Cape Verde | 0.0 |

## Stage Elimination Counts And Rates For Notable Teams
| model_variant | team | eliminated_stage | count | rate |
| --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | round_of_16 | 14 | 0.28 |
| dynamic_v1 | Argentina | quarter_final | 13 | 0.26 |
| dynamic_v1 | Argentina | round_of_32 | 9 | 0.18 |
| dynamic_v1 | Argentina | champion | 5 | 0.1 |
| dynamic_v1 | Argentina | semi_final | 4 | 0.08 |
| dynamic_v1 | Argentina | group_stage | 4 | 0.08 |
| dynamic_v1 | Argentina | final | 1 | 0.02 |
| dynamic_v1 | Belgium | round_of_32 | 18 | 0.36 |
| dynamic_v1 | Belgium | quarter_final | 10 | 0.2 |
| dynamic_v1 | Belgium | round_of_16 | 9 | 0.18 |
| dynamic_v1 | Belgium | semi_final | 7 | 0.14 |
| dynamic_v1 | Belgium | champion | 3 | 0.06 |
| dynamic_v1 | Belgium | final | 2 | 0.04 |
| dynamic_v1 | Belgium | group_stage | 1 | 0.02 |
| dynamic_v1 | Brazil | round_of_32 | 16 | 0.32 |
| dynamic_v1 | Brazil | round_of_16 | 16 | 0.32 |
| dynamic_v1 | Brazil | quarter_final | 9 | 0.18 |
| dynamic_v1 | Brazil | semi_final | 4 | 0.08 |
| dynamic_v1 | Brazil | group_stage | 2 | 0.04 |
| dynamic_v1 | Brazil | champion | 2 | 0.04 |
| dynamic_v1 | Brazil | final | 1 | 0.02 |
| dynamic_v1 | England | semi_final | 12 | 0.24 |
| dynamic_v1 | England | round_of_32 | 12 | 0.24 |
| dynamic_v1 | England | round_of_16 | 10 | 0.2 |
| dynamic_v1 | England | quarter_final | 9 | 0.18 |
| dynamic_v1 | England | champion | 5 | 0.1 |
| dynamic_v1 | England | final | 2 | 0.04 |
| dynamic_v1 | France | round_of_32 | 16 | 0.32 |
| dynamic_v1 | France | quarter_final | 8 | 0.16 |
| dynamic_v1 | France | group_stage | 8 | 0.16 |
| dynamic_v1 | France | semi_final | 8 | 0.16 |
| dynamic_v1 | France | round_of_16 | 5 | 0.1 |
| dynamic_v1 | France | final | 4 | 0.08 |
| dynamic_v1 | France | champion | 1 | 0.02 |
| dynamic_v1 | Germany | round_of_16 | 16 | 0.32 |
| dynamic_v1 | Germany | round_of_32 | 16 | 0.32 |
| dynamic_v1 | Germany | group_stage | 8 | 0.16 |
| dynamic_v1 | Germany | quarter_final | 7 | 0.14 |
| dynamic_v1 | Germany | semi_final | 2 | 0.04 |
| dynamic_v1 | Germany | final | 1 | 0.02 |
| dynamic_v1 | Iran | round_of_32 | 14 | 0.28 |
| dynamic_v1 | Iran | round_of_16 | 12 | 0.24 |
| dynamic_v1 | Iran | semi_final | 7 | 0.14 |
| dynamic_v1 | Iran | quarter_final | 6 | 0.12 |
| dynamic_v1 | Iran | final | 4 | 0.08 |
| dynamic_v1 | Iran | group_stage | 4 | 0.08 |
| dynamic_v1 | Iran | champion | 3 | 0.06 |
| dynamic_v1 | Morocco | round_of_16 | 14 | 0.28 |
| dynamic_v1 | Morocco | round_of_32 | 12 | 0.24 |
| dynamic_v1 | Morocco | group_stage | 7 | 0.14 |
| dynamic_v1 | Morocco | champion | 6 | 0.12 |
| dynamic_v1 | Morocco | final | 4 | 0.08 |
| dynamic_v1 | Morocco | semi_final | 4 | 0.08 |
| dynamic_v1 | Morocco | quarter_final | 3 | 0.06 |
| dynamic_v1 | Portugal | round_of_16 | 14 | 0.28 |
| dynamic_v1 | Portugal | round_of_32 | 8 | 0.16 |
| dynamic_v1 | Portugal | champion | 7 | 0.14 |
| dynamic_v1 | Portugal | final | 6 | 0.12 |
| dynamic_v1 | Portugal | group_stage | 6 | 0.12 |
| dynamic_v1 | Portugal | semi_final | 6 | 0.12 |
| dynamic_v1 | Portugal | quarter_final | 3 | 0.06 |
| dynamic_v1 | Spain | round_of_32 | 23 | 0.46 |
| dynamic_v1 | Spain | round_of_16 | 8 | 0.16 |
| dynamic_v1 | Spain | quarter_final | 7 | 0.14 |
| dynamic_v1 | Spain | semi_final | 4 | 0.08 |
| dynamic_v1 | Spain | champion | 4 | 0.08 |
| dynamic_v1 | Spain | final | 4 | 0.08 |

## Opponent-Frequency Summaries For Notable Teams
| model_variant | team | round | opponent | count | frequency_over_all_sims | reached_round_count | frequency_given_reached_round |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | final | Algeria | 2 | 0.04 | 6 | 0.3333333333333333 |
| dynamic_v1 | Argentina | final | Belgium | 1 | 0.02 | 6 | 0.16666666666666666 |
| dynamic_v1 | Argentina | final | Spain | 1 | 0.02 | 6 | 0.16666666666666666 |
| dynamic_v1 | Argentina | final | Morocco | 1 | 0.02 | 6 | 0.16666666666666666 |
| dynamic_v1 | Argentina | final | Senegal | 1 | 0.02 | 6 | 0.16666666666666666 |
| dynamic_v1 | Argentina | quarter_final | Portugal | 8 | 0.16 | 23 | 0.34782608695652173 |
| dynamic_v1 | Argentina | quarter_final | Belgium | 4 | 0.08 | 23 | 0.17391304347826086 |
| dynamic_v1 | Argentina | quarter_final | Iran | 2 | 0.04 | 23 | 0.08695652173913043 |
| dynamic_v1 | Argentina | quarter_final | Turkey | 2 | 0.04 | 23 | 0.08695652173913043 |
| dynamic_v1 | Argentina | quarter_final | Spain | 1 | 0.02 | 23 | 0.043478260869565216 |
| dynamic_v1 | Argentina | quarter_final | Canada | 1 | 0.02 | 23 | 0.043478260869565216 |
| dynamic_v1 | Argentina | quarter_final | England | 1 | 0.02 | 23 | 0.043478260869565216 |
| dynamic_v1 | Argentina | quarter_final | Uzbekistan | 1 | 0.02 | 23 | 0.043478260869565216 |
| dynamic_v1 | Argentina | quarter_final | South Korea | 1 | 0.02 | 23 | 0.043478260869565216 |
| dynamic_v1 | Argentina | quarter_final | Australia | 1 | 0.02 | 23 | 0.043478260869565216 |
| dynamic_v1 | Argentina | quarter_final | United States | 1 | 0.02 | 23 | 0.043478260869565216 |
| dynamic_v1 | Argentina | round_of_16 | Canada | 5 | 0.1 | 37 | 0.13513513513513514 |
| dynamic_v1 | Argentina | round_of_16 | Algeria | 3 | 0.06 | 37 | 0.08108108108108109 |
| dynamic_v1 | Argentina | round_of_16 | Iran | 3 | 0.06 | 37 | 0.08108108108108109 |
| dynamic_v1 | Argentina | round_of_16 | Colombia | 3 | 0.06 | 37 | 0.08108108108108109 |
| dynamic_v1 | Argentina | round_of_16 | Democratic Republic of the Congo | 3 | 0.06 | 37 | 0.08108108108108109 |
| dynamic_v1 | Argentina | round_of_16 | Austria | 2 | 0.04 | 37 | 0.05405405405405406 |
| dynamic_v1 | Argentina | round_of_16 | Jordan | 2 | 0.04 | 37 | 0.05405405405405406 |
| dynamic_v1 | Argentina | round_of_16 | Portugal | 2 | 0.04 | 37 | 0.05405405405405406 |
| dynamic_v1 | Argentina | round_of_16 | New Zealand | 2 | 0.04 | 37 | 0.05405405405405406 |
| dynamic_v1 | Argentina | round_of_16 | Croatia | 2 | 0.04 | 37 | 0.05405405405405406 |
| dynamic_v1 | Argentina | round_of_16 | Egypt | 2 | 0.04 | 37 | 0.05405405405405406 |
| dynamic_v1 | Argentina | round_of_16 | Cape Verde | 1 | 0.02 | 37 | 0.02702702702702703 |
| dynamic_v1 | Argentina | round_of_16 | Uruguay | 1 | 0.02 | 37 | 0.02702702702702703 |
| dynamic_v1 | Argentina | round_of_16 | Mexico | 1 | 0.02 | 37 | 0.02702702702702703 |
| dynamic_v1 | Argentina | round_of_16 | Uzbekistan | 1 | 0.02 | 37 | 0.02702702702702703 |
| dynamic_v1 | Argentina | round_of_16 | Switzerland | 1 | 0.02 | 37 | 0.02702702702702703 |
| dynamic_v1 | Argentina | round_of_16 | Senegal | 1 | 0.02 | 37 | 0.02702702702702703 |
| dynamic_v1 | Argentina | round_of_16 | Belgium | 1 | 0.02 | 37 | 0.02702702702702703 |
| dynamic_v1 | Argentina | round_of_16 | Bosnia and Herzegovina | 1 | 0.02 | 37 | 0.02702702702702703 |
| dynamic_v1 | Argentina | round_of_32 | Spain | 17 | 0.34 | 46 | 0.3695652173913043 |
| dynamic_v1 | Argentina | round_of_32 | Uruguay | 12 | 0.24 | 46 | 0.2608695652173913 |
| dynamic_v1 | Argentina | round_of_32 | Saudi Arabia | 7 | 0.14 | 46 | 0.15217391304347827 |
| dynamic_v1 | Argentina | round_of_32 | Switzerland | 5 | 0.1 | 46 | 0.10869565217391304 |
| dynamic_v1 | Argentina | round_of_32 | Cape Verde | 3 | 0.06 | 46 | 0.06521739130434782 |
| dynamic_v1 | Argentina | round_of_32 | United States | 1 | 0.02 | 46 | 0.021739130434782608 |
| dynamic_v1 | Argentina | round_of_32 | Australia | 1 | 0.02 | 46 | 0.021739130434782608 |
| dynamic_v1 | Argentina | semi_final | England | 2 | 0.04 | 10 | 0.2 |
| dynamic_v1 | Argentina | semi_final | France | 2 | 0.04 | 10 | 0.2 |
| dynamic_v1 | Argentina | semi_final | Canada | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Argentina | semi_final | Switzerland | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Argentina | semi_final | Senegal | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Argentina | semi_final | South Korea | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Argentina | semi_final | Norway | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Argentina | semi_final | Morocco | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | final | France | 2 | 0.04 | 5 | 0.4 |
| dynamic_v1 | Belgium | final | Morocco | 1 | 0.02 | 5 | 0.2 |
| dynamic_v1 | Belgium | final | Argentina | 1 | 0.02 | 5 | 0.2 |
| dynamic_v1 | Belgium | final | Spain | 1 | 0.02 | 5 | 0.2 |
| dynamic_v1 | Belgium | quarter_final | Argentina | 4 | 0.08 | 22 | 0.18181818181818182 |
| dynamic_v1 | Belgium | quarter_final | Algeria | 4 | 0.08 | 22 | 0.18181818181818182 |
| dynamic_v1 | Belgium | quarter_final | Spain | 3 | 0.06 | 22 | 0.13636363636363635 |
| dynamic_v1 | Belgium | quarter_final | Portugal | 2 | 0.04 | 22 | 0.09090909090909091 |
| dynamic_v1 | Belgium | quarter_final | Canada | 2 | 0.04 | 22 | 0.09090909090909091 |
| dynamic_v1 | Belgium | quarter_final | Austria | 2 | 0.04 | 22 | 0.09090909090909091 |
| dynamic_v1 | Belgium | quarter_final | Croatia | 2 | 0.04 | 22 | 0.09090909090909091 |
| dynamic_v1 | Belgium | quarter_final | Turkey | 1 | 0.02 | 22 | 0.045454545454545456 |
| dynamic_v1 | Belgium | quarter_final | Brazil | 1 | 0.02 | 22 | 0.045454545454545456 |
| dynamic_v1 | Belgium | quarter_final | England | 1 | 0.02 | 22 | 0.045454545454545456 |
| dynamic_v1 | Belgium | round_of_16 | Australia | 6 | 0.12 | 31 | 0.1935483870967742 |
| dynamic_v1 | Belgium | round_of_16 | Portugal | 4 | 0.08 | 31 | 0.12903225806451613 |
| dynamic_v1 | Belgium | round_of_16 | United States | 3 | 0.06 | 31 | 0.0967741935483871 |
| dynamic_v1 | Belgium | round_of_16 | Algeria | 3 | 0.06 | 31 | 0.0967741935483871 |
| dynamic_v1 | Belgium | round_of_16 | Colombia | 2 | 0.04 | 31 | 0.06451612903225806 |
| dynamic_v1 | Belgium | round_of_16 | Turkey | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Democratic Republic of the Congo | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Uruguay | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Germany | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Switzerland | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | England | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Qatar | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | France | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Senegal | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Panama | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Uzbekistan | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Ivory Coast | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_16 | Argentina | 1 | 0.02 | 31 | 0.03225806451612903 |
| dynamic_v1 | Belgium | round_of_32 | Turkey | 7 | 0.14 | 49 | 0.14285714285714285 |
| dynamic_v1 | Belgium | round_of_32 | Australia | 6 | 0.12 | 49 | 0.12244897959183673 |
| dynamic_v1 | Belgium | round_of_32 | United States | 5 | 0.1 | 49 | 0.10204081632653061 |
| dynamic_v1 | Belgium | round_of_32 | Czech Republic | 5 | 0.1 | 49 | 0.10204081632653061 |
| dynamic_v1 | Belgium | round_of_32 | South Korea | 4 | 0.08 | 49 | 0.08163265306122448 |
| dynamic_v1 | Belgium | round_of_32 | South Africa | 4 | 0.08 | 49 | 0.08163265306122448 |
| dynamic_v1 | Belgium | round_of_32 | Canada | 3 | 0.06 | 49 | 0.061224489795918366 |
| dynamic_v1 | Belgium | round_of_32 | Switzerland | 3 | 0.06 | 49 | 0.061224489795918366 |
| dynamic_v1 | Belgium | round_of_32 | Senegal | 2 | 0.04 | 49 | 0.04081632653061224 |
| dynamic_v1 | Belgium | round_of_32 | Cape Verde | 2 | 0.04 | 49 | 0.04081632653061224 |
| dynamic_v1 | Belgium | round_of_32 | France | 2 | 0.04 | 49 | 0.04081632653061224 |
| dynamic_v1 | Belgium | round_of_32 | Paraguay | 2 | 0.04 | 49 | 0.04081632653061224 |
| dynamic_v1 | Belgium | round_of_32 | Ivory Coast | 1 | 0.02 | 49 | 0.02040816326530612 |
| dynamic_v1 | Belgium | round_of_32 | Norway | 1 | 0.02 | 49 | 0.02040816326530612 |
| dynamic_v1 | Belgium | round_of_32 | Spain | 1 | 0.02 | 49 | 0.02040816326530612 |
| dynamic_v1 | Belgium | round_of_32 | Jordan | 1 | 0.02 | 49 | 0.02040816326530612 |
| dynamic_v1 | Belgium | semi_final | Morocco | 5 | 0.1 | 12 | 0.4166666666666667 |
| dynamic_v1 | Belgium | semi_final | England | 2 | 0.04 | 12 | 0.16666666666666666 |
| dynamic_v1 | Belgium | semi_final | Portugal | 1 | 0.02 | 12 | 0.08333333333333333 |
| dynamic_v1 | Belgium | semi_final | Norway | 1 | 0.02 | 12 | 0.08333333333333333 |
| dynamic_v1 | Belgium | semi_final | Netherlands | 1 | 0.02 | 12 | 0.08333333333333333 |
| dynamic_v1 | Belgium | semi_final | Senegal | 1 | 0.02 | 12 | 0.08333333333333333 |
| dynamic_v1 | Belgium | semi_final | Ivory Coast | 1 | 0.02 | 12 | 0.08333333333333333 |
| dynamic_v1 | Brazil | final | Portugal | 2 | 0.04 | 3 | 0.6666666666666666 |
| dynamic_v1 | Brazil | final | Egypt | 1 | 0.02 | 3 | 0.3333333333333333 |
| dynamic_v1 | Brazil | quarter_final | France | 6 | 0.12 | 16 | 0.375 |
| dynamic_v1 | Brazil | quarter_final | Netherlands | 3 | 0.06 | 16 | 0.1875 |
| dynamic_v1 | Brazil | quarter_final | Australia | 2 | 0.04 | 16 | 0.125 |
| dynamic_v1 | Brazil | quarter_final | Norway | 1 | 0.02 | 16 | 0.0625 |
| dynamic_v1 | Brazil | quarter_final | Ivory Coast | 1 | 0.02 | 16 | 0.0625 |
| dynamic_v1 | Brazil | quarter_final | Belgium | 1 | 0.02 | 16 | 0.0625 |
| dynamic_v1 | Brazil | quarter_final | Japan | 1 | 0.02 | 16 | 0.0625 |
| dynamic_v1 | Brazil | quarter_final | Germany | 1 | 0.02 | 16 | 0.0625 |
| dynamic_v1 | Brazil | round_of_16 | Morocco | 14 | 0.28 | 32 | 0.4375 |
| dynamic_v1 | Brazil | round_of_16 | Japan | 7 | 0.14 | 32 | 0.21875 |
| dynamic_v1 | Brazil | round_of_16 | Netherlands | 5 | 0.1 | 32 | 0.15625 |
| dynamic_v1 | Brazil | round_of_16 | Tunisia | 2 | 0.04 | 32 | 0.0625 |
| dynamic_v1 | Brazil | round_of_16 | France | 1 | 0.02 | 32 | 0.03125 |
