# Simulated Path Diagnostics

## Run Metadata
- config path: `configs/final_pipeline_report_rated_fast.yaml`
- model variant: `baseline_v2`
- resolved model variants: baseline_v2
- number of simulations: `5`
- seed: `42`
- trace output: `C:\Users\jijos\Desktop\WorldCup_ML\data\processed\simulated_path_traces.csv`
- frequency output: `C:\Users\jijos\Desktop\WorldCup_ML\data\processed\simulated_path_opponent_frequencies.csv`
- report output: `C:\Users\jijos\Desktop\WorldCup_ML\reports\tables\simulated_path_diagnostics.md`
- diagnostic only: no model, bracket, qualification, raw-data, or tuning changes were performed.

## Trace Row Count Sanity Check
- trace rows: `240`
- expected rows: `240`
- status: `pass`

## Champion Rates From Trace Run
| model_variant | team | champion_rate |
| --- | --- | --- |
| baseline_v2 | Argentina | 0.6 |
| baseline_v2 | England | 0.2 |
| baseline_v2 | Morocco | 0.2 |
| baseline_v2 | Algeria | 0.0 |
| baseline_v2 | Australia | 0.0 |
| baseline_v2 | Austria | 0.0 |
| baseline_v2 | Belgium | 0.0 |
| baseline_v2 | Bosnia and Herzegovina | 0.0 |
| baseline_v2 | Brazil | 0.0 |
| baseline_v2 | Canada | 0.0 |
| baseline_v2 | Cape Verde | 0.0 |
| baseline_v2 | Colombia | 0.0 |
| baseline_v2 | Croatia | 0.0 |
| baseline_v2 | Curaçao | 0.0 |
| baseline_v2 | Czech Republic | 0.0 |
| baseline_v2 | Democratic Republic of the Congo | 0.0 |
| baseline_v2 | Ecuador | 0.0 |
| baseline_v2 | Egypt | 0.0 |
| baseline_v2 | France | 0.0 |
| baseline_v2 | Germany | 0.0 |

## Stage Elimination Counts And Rates For Notable Teams
| model_variant | team | eliminated_stage | count | rate |
| --- | --- | --- | --- | --- |
| baseline_v2 | Argentina | champion | 3 | 0.6 |
| baseline_v2 | Argentina | round_of_16 | 1 | 0.2 |
| baseline_v2 | Argentina | quarter_final | 1 | 0.2 |
| baseline_v2 | Belgium | quarter_final | 2 | 0.4 |
| baseline_v2 | Belgium | round_of_16 | 2 | 0.4 |
| baseline_v2 | Belgium | final | 1 | 0.2 |
| baseline_v2 | Brazil | round_of_32 | 3 | 0.6 |
| baseline_v2 | Brazil | group_stage | 1 | 0.2 |
| baseline_v2 | Brazil | semi_final | 1 | 0.2 |
| baseline_v2 | England | quarter_final | 1 | 0.2 |
| baseline_v2 | England | round_of_32 | 1 | 0.2 |
| baseline_v2 | England | final | 1 | 0.2 |
| baseline_v2 | England | semi_final | 1 | 0.2 |
| baseline_v2 | England | champion | 1 | 0.2 |
| baseline_v2 | France | quarter_final | 2 | 0.4 |
| baseline_v2 | France | group_stage | 2 | 0.4 |
| baseline_v2 | France | round_of_16 | 1 | 0.2 |
| baseline_v2 | Germany | round_of_32 | 2 | 0.4 |
| baseline_v2 | Germany | quarter_final | 1 | 0.2 |
| baseline_v2 | Germany | group_stage | 1 | 0.2 |
| baseline_v2 | Germany | round_of_16 | 1 | 0.2 |
| baseline_v2 | Iran | semi_final | 1 | 0.2 |
| baseline_v2 | Iran | round_of_32 | 1 | 0.2 |
| baseline_v2 | Iran | round_of_16 | 1 | 0.2 |
| baseline_v2 | Iran | group_stage | 1 | 0.2 |
| baseline_v2 | Iran | final | 1 | 0.2 |
| baseline_v2 | Morocco | round_of_16 | 3 | 0.6 |
| baseline_v2 | Morocco | champion | 1 | 0.2 |
| baseline_v2 | Morocco | semi_final | 1 | 0.2 |
| baseline_v2 | Portugal | semi_final | 2 | 0.4 |
| baseline_v2 | Portugal | round_of_16 | 2 | 0.4 |
| baseline_v2 | Portugal | round_of_32 | 1 | 0.2 |
| baseline_v2 | Spain | quarter_final | 3 | 0.6 |
| baseline_v2 | Spain | round_of_16 | 1 | 0.2 |
| baseline_v2 | Spain | round_of_32 | 1 | 0.2 |

## Opponent-Frequency Summaries For Notable Teams
| model_variant | team | round | opponent | count | frequency_over_all_sims | reached_round_count | frequency_given_reached_round |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v2 | Argentina | final | Turkey | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Argentina | final | England | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Argentina | final | Belgium | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Argentina | quarter_final | United States | 2 | 0.4 | 4 | 0.5 |
| baseline_v2 | Argentina | quarter_final | Belgium | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Argentina | quarter_final | England | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Argentina | round_of_16 | Canada | 2 | 0.4 | 5 | 0.4 |
| baseline_v2 | Argentina | round_of_16 | France | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Argentina | round_of_16 | Colombia | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Argentina | round_of_16 | Switzerland | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Argentina | round_of_32 | Uruguay | 4 | 0.8 | 5 | 0.8 |
| baseline_v2 | Argentina | round_of_32 | Spain | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Argentina | semi_final | Czech Republic | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Argentina | semi_final | Brazil | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Argentina | semi_final | England | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Belgium | final | Argentina | 1 | 0.2 | 1 | 1.0 |
| baseline_v2 | Belgium | quarter_final | Portugal | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Belgium | quarter_final | Argentina | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Belgium | quarter_final | Spain | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Belgium | round_of_16 | United States | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Belgium | round_of_16 | Croatia | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Belgium | round_of_16 | Portugal | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Belgium | round_of_16 | Curaçao | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Belgium | round_of_16 | England | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Belgium | round_of_32 | Cape Verde | 2 | 0.4 | 5 | 0.4 |
| baseline_v2 | Belgium | round_of_32 | United States | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Belgium | round_of_32 | Australia | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Belgium | round_of_32 | Turkey | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Belgium | semi_final | Netherlands | 1 | 0.2 | 1 | 1.0 |
| baseline_v2 | Brazil | quarter_final | Japan | 1 | 0.2 | 1 | 1.0 |
| baseline_v2 | Brazil | round_of_16 | Morocco | 1 | 0.2 | 1 | 1.0 |
| baseline_v2 | Brazil | round_of_32 | Netherlands | 2 | 0.4 | 4 | 0.5 |
| baseline_v2 | Brazil | round_of_32 | Japan | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Brazil | round_of_32 | Tunisia | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Brazil | semi_final | Argentina | 1 | 0.2 | 1 | 1.0 |
| baseline_v2 | England | final | Argentina | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | England | final | Iran | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | England | quarter_final | South Korea | 2 | 0.4 | 4 | 0.5 |
| baseline_v2 | England | quarter_final | Norway | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | England | quarter_final | Argentina | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | England | round_of_16 | Mexico | 2 | 0.4 | 4 | 0.5 |
| baseline_v2 | England | round_of_16 | Scotland | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | England | round_of_16 | Belgium | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | England | round_of_32 | Colombia | 2 | 0.4 | 5 | 0.4 |
| baseline_v2 | England | round_of_32 | Democratic Republic of the Congo | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | England | round_of_32 | Austria | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | England | round_of_32 | Portugal | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | England | semi_final | Portugal | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | England | semi_final | Argentina | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | England | semi_final | Mexico | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | France | quarter_final | Iran | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | France | quarter_final | Morocco | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | France | round_of_16 | South Korea | 2 | 0.4 | 3 | 0.6666666666666666 |
| baseline_v2 | France | round_of_16 | Argentina | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | France | round_of_32 | Canada | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | France | round_of_32 | Sweden | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | France | round_of_32 | Germany | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Germany | quarter_final | Morocco | 1 | 0.2 | 1 | 1.0 |
| baseline_v2 | Germany | round_of_16 | Iraq | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Germany | round_of_16 | Saudi Arabia | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Germany | round_of_32 | Paraguay | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Germany | round_of_32 | Turkey | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Germany | round_of_32 | France | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Germany | round_of_32 | United States | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Iran | final | England | 1 | 0.2 | 1 | 1.0 |
| baseline_v2 | Iran | quarter_final | France | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Iran | quarter_final | Spain | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Iran | round_of_16 | Ghana | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Iran | round_of_16 | United States | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Iran | round_of_16 | Canada | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Iran | round_of_32 | South Africa | 2 | 0.4 | 4 | 0.5 |
| baseline_v2 | Iran | round_of_32 | Turkey | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Iran | round_of_32 | Iraq | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Iran | semi_final | Norway | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Iran | semi_final | Tunisia | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Morocco | final | Norway | 1 | 0.2 | 1 | 1.0 |
| baseline_v2 | Morocco | quarter_final | Germany | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Morocco | quarter_final | France | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Morocco | round_of_16 | Japan | 2 | 0.4 | 5 | 0.4 |
| baseline_v2 | Morocco | round_of_16 | Brazil | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Morocco | round_of_16 | Netherlands | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Morocco | round_of_16 | Tunisia | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Morocco | round_of_32 | Japan | 2 | 0.4 | 5 | 0.4 |
| baseline_v2 | Morocco | round_of_32 | Sweden | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Morocco | round_of_32 | Netherlands | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Morocco | round_of_32 | Tunisia | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Morocco | semi_final | Portugal | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Morocco | semi_final | Turkey | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Portugal | quarter_final | Belgium | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Portugal | quarter_final | Algeria | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Portugal | round_of_16 | Spain | 2 | 0.4 | 4 | 0.5 |
| baseline_v2 | Portugal | round_of_16 | Belgium | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Portugal | round_of_16 | United States | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Portugal | round_of_32 | Croatia | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Portugal | round_of_32 | Ghana | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Portugal | round_of_32 | Curaçao | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Portugal | round_of_32 | Norway | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Portugal | round_of_32 | England | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Portugal | semi_final | Morocco | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Portugal | semi_final | England | 1 | 0.2 | 2 | 0.5 |
| baseline_v2 | Spain | quarter_final | Turkey | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Spain | quarter_final | Belgium | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Spain | quarter_final | Iran | 1 | 0.2 | 3 | 0.3333333333333333 |
| baseline_v2 | Spain | round_of_16 | Portugal | 2 | 0.4 | 4 | 0.5 |
| baseline_v2 | Spain | round_of_16 | Democratic Republic of the Congo | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Spain | round_of_16 | Uzbekistan | 1 | 0.2 | 4 | 0.25 |
| baseline_v2 | Spain | round_of_32 | Austria | 2 | 0.4 | 5 | 0.4 |
| baseline_v2 | Spain | round_of_32 | Jordan | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Spain | round_of_32 | Argentina | 1 | 0.2 | 5 | 0.2 |
| baseline_v2 | Spain | round_of_32 | Algeria | 1 | 0.2 | 5 | 0.2 |
