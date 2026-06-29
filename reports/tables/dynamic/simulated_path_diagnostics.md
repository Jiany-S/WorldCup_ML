# Simulated Path Diagnostics

## Run Metadata
- config path: `configs/final_pipeline_report_dynamic_fast.yaml`
- model variant: `dynamic_v1`
- resolved model variants: dynamic_v1
- number of simulations: `50`
- seed: `42`
- trace output: `data/processed/dynamic/simulated_path_traces.csv`
- frequency output: `data/processed/dynamic/simulated_path_opponent_frequencies.csv`
- report output: `reports/tables/dynamic/simulated_path_diagnostics.md`
- diagnostic only: no model, bracket, qualification, raw-data, or tuning changes were performed.

## Trace Row Count Sanity Check
- trace rows: `2400`
- expected rows: `2400`
- status: `pass`

## Champion Rates From Trace Run
| model_variant | team | champion_rate |
| --- | --- | --- |
| dynamic_v1 | Belgium | 0.12 |
| dynamic_v1 | Portugal | 0.12 |
| dynamic_v1 | France | 0.1 |
| dynamic_v1 | Iran | 0.1 |
| dynamic_v1 | Algeria | 0.06 |
| dynamic_v1 | Argentina | 0.06 |
| dynamic_v1 | Japan | 0.06 |
| dynamic_v1 | Morocco | 0.06 |
| dynamic_v1 | Switzerland | 0.06 |
| dynamic_v1 | Australia | 0.04 |
| dynamic_v1 | Brazil | 0.04 |
| dynamic_v1 | England | 0.04 |
| dynamic_v1 | Spain | 0.04 |
| dynamic_v1 | Colombia | 0.02 |
| dynamic_v1 | Czech Republic | 0.02 |
| dynamic_v1 | Mexico | 0.02 |
| dynamic_v1 | Netherlands | 0.02 |
| dynamic_v1 | Senegal | 0.02 |
| dynamic_v1 | Austria | 0.0 |
| dynamic_v1 | Bosnia and Herzegovina | 0.0 |

## Stage Elimination Counts And Rates For Notable Teams
| model_variant | team | eliminated_stage | count | rate |
| --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | round_of_32 | 12 | 0.24 |
| dynamic_v1 | Argentina | round_of_16 | 9 | 0.18 |
| dynamic_v1 | Argentina | quarter_final | 9 | 0.18 |
| dynamic_v1 | Argentina | group_stage | 9 | 0.18 |
| dynamic_v1 | Argentina | semi_final | 4 | 0.08 |
| dynamic_v1 | Argentina | final | 4 | 0.08 |
| dynamic_v1 | Argentina | champion | 3 | 0.06 |
| dynamic_v1 | Belgium | round_of_32 | 12 | 0.24 |
| dynamic_v1 | Belgium | quarter_final | 9 | 0.18 |
| dynamic_v1 | Belgium | semi_final | 8 | 0.16 |
| dynamic_v1 | Belgium | round_of_16 | 8 | 0.16 |
| dynamic_v1 | Belgium | champion | 6 | 0.12 |
| dynamic_v1 | Belgium | final | 4 | 0.08 |
| dynamic_v1 | Belgium | group_stage | 3 | 0.06 |
| dynamic_v1 | Brazil | round_of_32 | 16 | 0.32 |
| dynamic_v1 | Brazil | round_of_16 | 12 | 0.24 |
| dynamic_v1 | Brazil | group_stage | 5 | 0.1 |
| dynamic_v1 | Brazil | quarter_final | 5 | 0.1 |
| dynamic_v1 | Brazil | semi_final | 5 | 0.1 |
| dynamic_v1 | Brazil | final | 5 | 0.1 |
| dynamic_v1 | Brazil | champion | 2 | 0.04 |
| dynamic_v1 | England | round_of_16 | 14 | 0.28 |
| dynamic_v1 | England | round_of_32 | 14 | 0.28 |
| dynamic_v1 | England | quarter_final | 11 | 0.22 |
| dynamic_v1 | England | semi_final | 6 | 0.12 |
| dynamic_v1 | England | final | 3 | 0.06 |
| dynamic_v1 | England | champion | 2 | 0.04 |
| dynamic_v1 | France | round_of_32 | 12 | 0.24 |
| dynamic_v1 | France | group_stage | 11 | 0.22 |
| dynamic_v1 | France | quarter_final | 9 | 0.18 |
| dynamic_v1 | France | round_of_16 | 8 | 0.16 |
| dynamic_v1 | France | champion | 5 | 0.1 |
| dynamic_v1 | France | semi_final | 4 | 0.08 |
| dynamic_v1 | France | final | 1 | 0.02 |
| dynamic_v1 | Germany | round_of_32 | 18 | 0.36 |
| dynamic_v1 | Germany | round_of_16 | 16 | 0.32 |
| dynamic_v1 | Germany | quarter_final | 8 | 0.16 |
| dynamic_v1 | Germany | group_stage | 4 | 0.08 |
| dynamic_v1 | Germany | semi_final | 3 | 0.06 |
| dynamic_v1 | Germany | final | 1 | 0.02 |
| dynamic_v1 | Iran | round_of_32 | 14 | 0.28 |
| dynamic_v1 | Iran | round_of_16 | 10 | 0.2 |
| dynamic_v1 | Iran | semi_final | 6 | 0.12 |
| dynamic_v1 | Iran | quarter_final | 6 | 0.12 |
| dynamic_v1 | Iran | group_stage | 6 | 0.12 |
| dynamic_v1 | Iran | champion | 5 | 0.1 |
| dynamic_v1 | Iran | final | 3 | 0.06 |
| dynamic_v1 | Morocco | round_of_32 | 15 | 0.3 |
| dynamic_v1 | Morocco | quarter_final | 10 | 0.2 |
| dynamic_v1 | Morocco | round_of_16 | 10 | 0.2 |
| dynamic_v1 | Morocco | group_stage | 6 | 0.12 |
| dynamic_v1 | Morocco | semi_final | 5 | 0.1 |
| dynamic_v1 | Morocco | champion | 3 | 0.06 |
| dynamic_v1 | Morocco | final | 1 | 0.02 |
| dynamic_v1 | Portugal | round_of_32 | 14 | 0.28 |
| dynamic_v1 | Portugal | quarter_final | 11 | 0.22 |
| dynamic_v1 | Portugal | round_of_16 | 6 | 0.12 |
| dynamic_v1 | Portugal | champion | 6 | 0.12 |
| dynamic_v1 | Portugal | group_stage | 6 | 0.12 |
| dynamic_v1 | Portugal | semi_final | 5 | 0.1 |
| dynamic_v1 | Portugal | final | 2 | 0.04 |
| dynamic_v1 | Spain | round_of_32 | 14 | 0.28 |
| dynamic_v1 | Spain | round_of_16 | 12 | 0.24 |
| dynamic_v1 | Spain | quarter_final | 11 | 0.22 |
| dynamic_v1 | Spain | semi_final | 7 | 0.14 |
| dynamic_v1 | Spain | champion | 2 | 0.04 |
| dynamic_v1 | Spain | final | 2 | 0.04 |
| dynamic_v1 | Spain | group_stage | 2 | 0.04 |

## Opponent-Frequency Summaries For Notable Teams
| model_variant | team | round | opponent | count | frequency_over_all_sims | reached_round_count | frequency_given_reached_round |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dynamic_v1 | Argentina | final | Brazil | 2 | 0.04 | 7 | 0.2857142857142857 |
| dynamic_v1 | Argentina | final | Japan | 1 | 0.02 | 7 | 0.14285714285714285 |
| dynamic_v1 | Argentina | final | Belgium | 1 | 0.02 | 7 | 0.14285714285714285 |
| dynamic_v1 | Argentina | final | Iran | 1 | 0.02 | 7 | 0.14285714285714285 |
| dynamic_v1 | Argentina | final | France | 1 | 0.02 | 7 | 0.14285714285714285 |
| dynamic_v1 | Argentina | final | Algeria | 1 | 0.02 | 7 | 0.14285714285714285 |
| dynamic_v1 | Argentina | quarter_final | Portugal | 8 | 0.16 | 20 | 0.4 |
| dynamic_v1 | Argentina | quarter_final | Australia | 6 | 0.12 | 20 | 0.3 |
| dynamic_v1 | Argentina | quarter_final | Iran | 2 | 0.04 | 20 | 0.1 |
| dynamic_v1 | Argentina | quarter_final | United States | 1 | 0.02 | 20 | 0.05 |
| dynamic_v1 | Argentina | quarter_final | Bosnia and Herzegovina | 1 | 0.02 | 20 | 0.05 |
| dynamic_v1 | Argentina | quarter_final | England | 1 | 0.02 | 20 | 0.05 |
| dynamic_v1 | Argentina | quarter_final | Egypt | 1 | 0.02 | 20 | 0.05 |
| dynamic_v1 | Argentina | round_of_16 | Belgium | 6 | 0.12 | 29 | 0.20689655172413793 |
| dynamic_v1 | Argentina | round_of_16 | Algeria | 4 | 0.08 | 29 | 0.13793103448275862 |
| dynamic_v1 | Argentina | round_of_16 | Austria | 3 | 0.06 | 29 | 0.10344827586206896 |
| dynamic_v1 | Argentina | round_of_16 | Egypt | 2 | 0.04 | 29 | 0.06896551724137931 |
| dynamic_v1 | Argentina | round_of_16 | Croatia | 2 | 0.04 | 29 | 0.06896551724137931 |
| dynamic_v1 | Argentina | round_of_16 | Switzerland | 2 | 0.04 | 29 | 0.06896551724137931 |
| dynamic_v1 | Argentina | round_of_16 | Colombia | 2 | 0.04 | 29 | 0.06896551724137931 |
| dynamic_v1 | Argentina | round_of_16 | Uzbekistan | 1 | 0.02 | 29 | 0.034482758620689655 |
| dynamic_v1 | Argentina | round_of_16 | United States | 1 | 0.02 | 29 | 0.034482758620689655 |
| dynamic_v1 | Argentina | round_of_16 | Jordan | 1 | 0.02 | 29 | 0.034482758620689655 |
| dynamic_v1 | Argentina | round_of_16 | Canada | 1 | 0.02 | 29 | 0.034482758620689655 |
| dynamic_v1 | Argentina | round_of_16 | Australia | 1 | 0.02 | 29 | 0.034482758620689655 |
| dynamic_v1 | Argentina | round_of_16 | Saudi Arabia | 1 | 0.02 | 29 | 0.034482758620689655 |
| dynamic_v1 | Argentina | round_of_16 | Qatar | 1 | 0.02 | 29 | 0.034482758620689655 |
| dynamic_v1 | Argentina | round_of_16 | Bosnia and Herzegovina | 1 | 0.02 | 29 | 0.034482758620689655 |
| dynamic_v1 | Argentina | round_of_32 | Spain | 10 | 0.2 | 41 | 0.24390243902439024 |
| dynamic_v1 | Argentina | round_of_32 | Cape Verde | 9 | 0.18 | 41 | 0.21951219512195122 |
| dynamic_v1 | Argentina | round_of_32 | Uruguay | 8 | 0.16 | 41 | 0.1951219512195122 |
| dynamic_v1 | Argentina | round_of_32 | Canada | 5 | 0.1 | 41 | 0.12195121951219512 |
| dynamic_v1 | Argentina | round_of_32 | Saudi Arabia | 4 | 0.08 | 41 | 0.0975609756097561 |
| dynamic_v1 | Argentina | round_of_32 | Iran | 1 | 0.02 | 41 | 0.024390243902439025 |
| dynamic_v1 | Argentina | round_of_32 | New Zealand | 1 | 0.02 | 41 | 0.024390243902439025 |
| dynamic_v1 | Argentina | round_of_32 | Paraguay | 1 | 0.02 | 41 | 0.024390243902439025 |
| dynamic_v1 | Argentina | round_of_32 | Belgium | 1 | 0.02 | 41 | 0.024390243902439025 |
| dynamic_v1 | Argentina | round_of_32 | England | 1 | 0.02 | 41 | 0.024390243902439025 |
| dynamic_v1 | Argentina | semi_final | Germany | 2 | 0.04 | 11 | 0.18181818181818182 |
| dynamic_v1 | Argentina | semi_final | Norway | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Argentina | semi_final | Switzerland | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Argentina | semi_final | Portugal | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Argentina | semi_final | Japan | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Argentina | semi_final | Curaçao | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Argentina | semi_final | France | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Argentina | semi_final | Brazil | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Argentina | semi_final | Senegal | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Argentina | semi_final | England | 1 | 0.02 | 11 | 0.09090909090909091 |
| dynamic_v1 | Belgium | final | France | 2 | 0.04 | 10 | 0.2 |
| dynamic_v1 | Belgium | final | Iran | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | final | Norway | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | final | Netherlands | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | final | Argentina | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | final | Portugal | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | final | Austria | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | final | Morocco | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | final | Australia | 1 | 0.02 | 10 | 0.1 |
| dynamic_v1 | Belgium | quarter_final | Spain | 7 | 0.14 | 27 | 0.25925925925925924 |
| dynamic_v1 | Belgium | quarter_final | Portugal | 5 | 0.1 | 27 | 0.18518518518518517 |
| dynamic_v1 | Belgium | quarter_final | Egypt | 2 | 0.04 | 27 | 0.07407407407407407 |
| dynamic_v1 | Belgium | quarter_final | Iran | 2 | 0.04 | 27 | 0.07407407407407407 |
| dynamic_v1 | Belgium | quarter_final | Colombia | 2 | 0.04 | 27 | 0.07407407407407407 |
| dynamic_v1 | Belgium | quarter_final | Algeria | 2 | 0.04 | 27 | 0.07407407407407407 |
| dynamic_v1 | Belgium | quarter_final | England | 1 | 0.02 | 27 | 0.037037037037037035 |
| dynamic_v1 | Belgium | quarter_final | Croatia | 1 | 0.02 | 27 | 0.037037037037037035 |
| dynamic_v1 | Belgium | quarter_final | Switzerland | 1 | 0.02 | 27 | 0.037037037037037035 |
| dynamic_v1 | Belgium | quarter_final | Canada | 1 | 0.02 | 27 | 0.037037037037037035 |
| dynamic_v1 | Belgium | quarter_final | Senegal | 1 | 0.02 | 27 | 0.037037037037037035 |
| dynamic_v1 | Belgium | quarter_final | Curaçao | 1 | 0.02 | 27 | 0.037037037037037035 |
| dynamic_v1 | Belgium | quarter_final | Morocco | 1 | 0.02 | 27 | 0.037037037037037035 |
| dynamic_v1 | Belgium | round_of_16 | Australia | 8 | 0.16 | 35 | 0.22857142857142856 |
| dynamic_v1 | Belgium | round_of_16 | Argentina | 6 | 0.12 | 35 | 0.17142857142857143 |
| dynamic_v1 | Belgium | round_of_16 | Portugal | 3 | 0.06 | 35 | 0.08571428571428572 |
| dynamic_v1 | Belgium | round_of_16 | United States | 2 | 0.04 | 35 | 0.05714285714285714 |
| dynamic_v1 | Belgium | round_of_16 | Algeria | 2 | 0.04 | 35 | 0.05714285714285714 |
| dynamic_v1 | Belgium | round_of_16 | Democratic Republic of the Congo | 2 | 0.04 | 35 | 0.05714285714285714 |
| dynamic_v1 | Belgium | round_of_16 | Cape Verde | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Turkey | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Panama | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Ecuador | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | England | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Uzbekistan | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Senegal | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Bosnia and Herzegovina | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Paraguay | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Colombia | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Ghana | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_16 | Jordan | 1 | 0.02 | 35 | 0.02857142857142857 |
| dynamic_v1 | Belgium | round_of_32 | Mexico | 6 | 0.12 | 47 | 0.1276595744680851 |
| dynamic_v1 | Belgium | round_of_32 | Turkey | 4 | 0.08 | 47 | 0.0851063829787234 |
| dynamic_v1 | Belgium | round_of_32 | Australia | 4 | 0.08 | 47 | 0.0851063829787234 |
| dynamic_v1 | Belgium | round_of_32 | Switzerland | 4 | 0.08 | 47 | 0.0851063829787234 |
| dynamic_v1 | Belgium | round_of_32 | South Africa | 3 | 0.06 | 47 | 0.06382978723404255 |
| dynamic_v1 | Belgium | round_of_32 | Bosnia and Herzegovina | 3 | 0.06 | 47 | 0.06382978723404255 |
| dynamic_v1 | Belgium | round_of_32 | Paraguay | 3 | 0.06 | 47 | 0.06382978723404255 |
| dynamic_v1 | Belgium | round_of_32 | Canada | 3 | 0.06 | 47 | 0.06382978723404255 |
| dynamic_v1 | Belgium | round_of_32 | Czech Republic | 2 | 0.04 | 47 | 0.0425531914893617 |
| dynamic_v1 | Belgium | round_of_32 | Senegal | 2 | 0.04 | 47 | 0.0425531914893617 |
| dynamic_v1 | Belgium | round_of_32 | South Korea | 2 | 0.04 | 47 | 0.0425531914893617 |
| dynamic_v1 | Belgium | round_of_32 | United States | 2 | 0.04 | 47 | 0.0425531914893617 |
| dynamic_v1 | Belgium | round_of_32 | Austria | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | round_of_32 | Ecuador | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | round_of_32 | Iraq | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | round_of_32 | Cape Verde | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | round_of_32 | Argentina | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | round_of_32 | Jordan | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | round_of_32 | Uruguay | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | round_of_32 | France | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | round_of_32 | Norway | 1 | 0.02 | 47 | 0.02127659574468085 |
| dynamic_v1 | Belgium | semi_final | Japan | 3 | 0.06 | 18 | 0.16666666666666666 |
| dynamic_v1 | Belgium | semi_final | South Africa | 2 | 0.04 | 18 | 0.1111111111111111 |
| dynamic_v1 | Belgium | semi_final | Brazil | 2 | 0.04 | 18 | 0.1111111111111111 |
| dynamic_v1 | Belgium | semi_final | Senegal | 2 | 0.04 | 18 | 0.1111111111111111 |
| dynamic_v1 | Belgium | semi_final | Morocco | 1 | 0.02 | 18 | 0.05555555555555555 |
| dynamic_v1 | Belgium | semi_final | Colombia | 1 | 0.02 | 18 | 0.05555555555555555 |
| dynamic_v1 | Belgium | semi_final | Mexico | 1 | 0.02 | 18 | 0.05555555555555555 |
| dynamic_v1 | Belgium | semi_final | France | 1 | 0.02 | 18 | 0.05555555555555555 |
| dynamic_v1 | Belgium | semi_final | Portugal | 1 | 0.02 | 18 | 0.05555555555555555 |
| dynamic_v1 | Belgium | semi_final | South Korea | 1 | 0.02 | 18 | 0.05555555555555555 |
| dynamic_v1 | Belgium | semi_final | Netherlands | 1 | 0.02 | 18 | 0.05555555555555555 |
