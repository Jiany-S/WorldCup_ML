# Simulated Path Diagnostics

## Run Metadata
- config path: `configs\final_pipeline_report_rated_fast.yaml`
- model variant: `all`
- resolved model variants: baseline_v1, baseline_v2
- number of simulations: `2000`
- seed: `42`
- trace output: `data/processed/simulated_path_traces.csv`
- frequency output: `data/processed/simulated_path_opponent_frequencies.csv`
- report output: `reports/tables/simulated_path_diagnostics.md`
- diagnostic only: no model, bracket, qualification, raw-data, or tuning changes were performed.

## Trace Row Count Sanity Check
- trace rows: `192000`
- expected rows: `192000`
- status: `pass`

## Champion Rates From Trace Run
| model_variant | team | champion_rate |
| --- | --- | --- |
| baseline_v1 | Morocco | 0.0935 |
| baseline_v1 | Portugal | 0.079 |
| baseline_v1 | Iran | 0.077 |
| baseline_v1 | Spain | 0.076 |
| baseline_v1 | England | 0.0745 |
| baseline_v1 | Argentina | 0.071 |
| baseline_v1 | Brazil | 0.069 |
| baseline_v1 | Belgium | 0.0575 |
| baseline_v1 | Senegal | 0.0575 |
| baseline_v1 | Algeria | 0.0415 |
| baseline_v1 | Japan | 0.039 |
| baseline_v1 | France | 0.036 |
| baseline_v1 | Australia | 0.022 |
| baseline_v1 | Canada | 0.019 |
| baseline_v1 | Germany | 0.0185 |
| baseline_v1 | Ivory Coast | 0.016 |
| baseline_v1 | Egypt | 0.0155 |
| baseline_v1 | Netherlands | 0.015 |
| baseline_v1 | United States | 0.015 |
| baseline_v1 | South Korea | 0.0145 |

## Stage Elimination Counts And Rates For Notable Teams
| model_variant | team | eliminated_stage | count | rate |
| --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | round_of_32 | 595 | 0.2975 |
| baseline_v1 | Argentina | round_of_16 | 372 | 0.186 |
| baseline_v1 | Argentina | quarter_final | 306 | 0.153 |
| baseline_v1 | Argentina | group_stage | 264 | 0.132 |
| baseline_v1 | Argentina | semi_final | 194 | 0.097 |
| baseline_v1 | Argentina | champion | 142 | 0.071 |
| baseline_v1 | Argentina | final | 127 | 0.0635 |
| baseline_v1 | Belgium | round_of_32 | 475 | 0.2375 |
| baseline_v1 | Belgium | group_stage | 444 | 0.222 |
| baseline_v1 | Belgium | round_of_16 | 400 | 0.2 |
| baseline_v1 | Belgium | quarter_final | 300 | 0.15 |
| baseline_v1 | Belgium | semi_final | 156 | 0.078 |
| baseline_v1 | Belgium | champion | 115 | 0.0575 |
| baseline_v1 | Belgium | final | 110 | 0.055 |
| baseline_v1 | Brazil | round_of_32 | 687 | 0.3435 |
| baseline_v1 | Brazil | round_of_16 | 493 | 0.2465 |
| baseline_v1 | Brazil | quarter_final | 228 | 0.114 |
| baseline_v1 | Brazil | group_stage | 178 | 0.089 |
| baseline_v1 | Brazil | semi_final | 177 | 0.0885 |
| baseline_v1 | Brazil | champion | 138 | 0.069 |
| baseline_v1 | Brazil | final | 99 | 0.0495 |
| baseline_v1 | England | round_of_32 | 660 | 0.33 |
| baseline_v1 | England | round_of_16 | 431 | 0.2155 |
| baseline_v1 | England | quarter_final | 275 | 0.1375 |
| baseline_v1 | England | semi_final | 221 | 0.1105 |
| baseline_v1 | England | champion | 149 | 0.0745 |
| baseline_v1 | England | final | 134 | 0.067 |
| baseline_v1 | England | group_stage | 130 | 0.065 |
| baseline_v1 | France | round_of_32 | 644 | 0.322 |
| baseline_v1 | France | group_stage | 418 | 0.209 |
| baseline_v1 | France | round_of_16 | 358 | 0.179 |
| baseline_v1 | France | quarter_final | 292 | 0.146 |
| baseline_v1 | France | semi_final | 149 | 0.0745 |
| baseline_v1 | France | champion | 72 | 0.036 |
| baseline_v1 | France | final | 67 | 0.0335 |
| baseline_v1 | Germany | round_of_32 | 734 | 0.367 |
| baseline_v1 | Germany | round_of_16 | 425 | 0.2125 |
| baseline_v1 | Germany | group_stage | 388 | 0.194 |
| baseline_v1 | Germany | quarter_final | 253 | 0.1265 |
| baseline_v1 | Germany | semi_final | 105 | 0.0525 |
| baseline_v1 | Germany | final | 58 | 0.029 |
| baseline_v1 | Germany | champion | 37 | 0.0185 |
| baseline_v1 | Iran | round_of_32 | 480 | 0.24 |
| baseline_v1 | Iran | round_of_16 | 394 | 0.197 |
| baseline_v1 | Iran | group_stage | 370 | 0.185 |
| baseline_v1 | Iran | quarter_final | 311 | 0.1555 |
| baseline_v1 | Iran | semi_final | 174 | 0.087 |
| baseline_v1 | Iran | champion | 154 | 0.077 |
| baseline_v1 | Iran | final | 117 | 0.0585 |
| baseline_v1 | Morocco | round_of_32 | 624 | 0.312 |
| baseline_v1 | Morocco | round_of_16 | 461 | 0.2305 |
| baseline_v1 | Morocco | quarter_final | 244 | 0.122 |
| baseline_v1 | Morocco | semi_final | 188 | 0.094 |
| baseline_v1 | Morocco | champion | 187 | 0.0935 |
| baseline_v1 | Morocco | group_stage | 183 | 0.0915 |
| baseline_v1 | Morocco | final | 113 | 0.0565 |
| baseline_v1 | Portugal | round_of_32 | 554 | 0.277 |
| baseline_v1 | Portugal | round_of_16 | 494 | 0.247 |
| baseline_v1 | Portugal | quarter_final | 282 | 0.141 |
| baseline_v1 | Portugal | group_stage | 238 | 0.119 |
| baseline_v1 | Portugal | semi_final | 173 | 0.0865 |
| baseline_v1 | Portugal | champion | 158 | 0.079 |
| baseline_v1 | Portugal | final | 101 | 0.0505 |
| baseline_v1 | Spain | round_of_32 | 739 | 0.3695 |
| baseline_v1 | Spain | round_of_16 | 405 | 0.2025 |
| baseline_v1 | Spain | quarter_final | 281 | 0.1405 |
| baseline_v1 | Spain | semi_final | 195 | 0.0975 |
| baseline_v1 | Spain | champion | 152 | 0.076 |
| baseline_v1 | Spain | group_stage | 119 | 0.0595 |
| baseline_v1 | Spain | final | 109 | 0.0545 |
| baseline_v2 | Argentina | quarter_final | 396 | 0.198 |
| baseline_v2 | Argentina | champion | 385 | 0.1925 |
| baseline_v2 | Argentina | round_of_32 | 372 | 0.186 |
| baseline_v2 | Argentina | round_of_16 | 334 | 0.167 |
| baseline_v2 | Argentina | semi_final | 251 | 0.1255 |
| baseline_v2 | Argentina | final | 206 | 0.103 |
| baseline_v2 | Argentina | group_stage | 56 | 0.028 |
| baseline_v2 | Belgium | quarter_final | 441 | 0.2205 |
| baseline_v2 | Belgium | round_of_16 | 441 | 0.2205 |
| baseline_v2 | Belgium | round_of_32 | 392 | 0.196 |

## Opponent-Frequency Summaries For Notable Teams
| model_variant | team | round | opponent | count | frequency_over_all_sims | reached_round_count | frequency_given_reached_round |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | final | Morocco | 24 | 0.012 | 269 | 0.08921933085501858 |
| baseline_v1 | Argentina | final | Brazil | 23 | 0.0115 | 269 | 0.08550185873605948 |
| baseline_v1 | Argentina | final | Algeria | 22 | 0.011 | 269 | 0.08178438661710037 |
| baseline_v1 | Argentina | final | Portugal | 21 | 0.0105 | 269 | 0.07806691449814127 |
| baseline_v1 | Argentina | final | Iran | 19 | 0.0095 | 269 | 0.07063197026022305 |
| baseline_v1 | Argentina | final | Spain | 19 | 0.0095 | 269 | 0.07063197026022305 |
| baseline_v1 | Argentina | final | Senegal | 19 | 0.0095 | 269 | 0.07063197026022305 |
| baseline_v1 | Argentina | final | Japan | 15 | 0.0075 | 269 | 0.055762081784386616 |
| baseline_v1 | Argentina | final | Belgium | 12 | 0.006 | 269 | 0.04460966542750929 |
| baseline_v1 | Argentina | final | Australia | 11 | 0.0055 | 269 | 0.040892193308550186 |
| baseline_v1 | Argentina | final | France | 7 | 0.0035 | 269 | 0.026022304832713755 |
| baseline_v1 | Argentina | final | Tunisia | 6 | 0.003 | 269 | 0.022304832713754646 |
| baseline_v1 | Argentina | final | Canada | 6 | 0.003 | 269 | 0.022304832713754646 |
| baseline_v1 | Argentina | final | Germany | 6 | 0.003 | 269 | 0.022304832713754646 |
| baseline_v1 | Argentina | final | Egypt | 6 | 0.003 | 269 | 0.022304832713754646 |
| baseline_v1 | Argentina | final | England | 6 | 0.003 | 269 | 0.022304832713754646 |
| baseline_v1 | Argentina | final | United States | 5 | 0.0025 | 269 | 0.01858736059479554 |
| baseline_v1 | Argentina | final | Netherlands | 5 | 0.0025 | 269 | 0.01858736059479554 |
| baseline_v1 | Argentina | final | Ivory Coast | 5 | 0.0025 | 269 | 0.01858736059479554 |
| baseline_v1 | Argentina | final | Norway | 4 | 0.002 | 269 | 0.01486988847583643 |
| baseline_v1 | Argentina | final | Democratic Republic of the Congo | 4 | 0.002 | 269 | 0.01486988847583643 |
| baseline_v1 | Argentina | final | Switzerland | 3 | 0.0015 | 269 | 0.011152416356877323 |
| baseline_v1 | Argentina | final | Colombia | 3 | 0.0015 | 269 | 0.011152416356877323 |
| baseline_v1 | Argentina | final | South Africa | 2 | 0.001 | 269 | 0.007434944237918215 |
| baseline_v1 | Argentina | final | Uzbekistan | 2 | 0.001 | 269 | 0.007434944237918215 |
| baseline_v1 | Argentina | final | Curaçao | 2 | 0.001 | 269 | 0.007434944237918215 |
| baseline_v1 | Argentina | final | Turkey | 2 | 0.001 | 269 | 0.007434944237918215 |
| baseline_v1 | Argentina | final | Mexico | 2 | 0.001 | 269 | 0.007434944237918215 |
| baseline_v1 | Argentina | final | South Korea | 1 | 0.0005 | 269 | 0.0037174721189591076 |
| baseline_v1 | Argentina | final | Czech Republic | 1 | 0.0005 | 269 | 0.0037174721189591076 |
| baseline_v1 | Argentina | final | Croatia | 1 | 0.0005 | 269 | 0.0037174721189591076 |
| baseline_v1 | Argentina | final | Scotland | 1 | 0.0005 | 269 | 0.0037174721189591076 |
| baseline_v1 | Argentina | final | New Zealand | 1 | 0.0005 | 269 | 0.0037174721189591076 |
| baseline_v1 | Argentina | final | Uruguay | 1 | 0.0005 | 269 | 0.0037174721189591076 |
| baseline_v1 | Argentina | final | Panama | 1 | 0.0005 | 269 | 0.0037174721189591076 |
| baseline_v1 | Argentina | final | Haiti | 1 | 0.0005 | 269 | 0.0037174721189591076 |
| baseline_v1 | Argentina | quarter_final | Belgium | 104 | 0.052 | 769 | 0.1352405721716515 |
| baseline_v1 | Argentina | quarter_final | Portugal | 99 | 0.0495 | 769 | 0.12873862158647595 |
| baseline_v1 | Argentina | quarter_final | Iran | 88 | 0.044 | 769 | 0.11443433029908973 |
| baseline_v1 | Argentina | quarter_final | United States | 64 | 0.032 | 769 | 0.08322496749024708 |
| baseline_v1 | Argentina | quarter_final | Australia | 62 | 0.031 | 769 | 0.08062418725617686 |
| baseline_v1 | Argentina | quarter_final | Egypt | 43 | 0.0215 | 769 | 0.055916775032509754 |
| baseline_v1 | Argentina | quarter_final | Colombia | 29 | 0.0145 | 769 | 0.0377113133940182 |
| baseline_v1 | Argentina | quarter_final | New Zealand | 27 | 0.0135 | 769 | 0.035110533159947985 |
| baseline_v1 | Argentina | quarter_final | Turkey | 27 | 0.0135 | 769 | 0.035110533159947985 |
| baseline_v1 | Argentina | quarter_final | Croatia | 22 | 0.011 | 769 | 0.02860858257477243 |
| baseline_v1 | Argentina | quarter_final | England | 21 | 0.0105 | 769 | 0.027308192457737322 |
| baseline_v1 | Argentina | quarter_final | Uzbekistan | 20 | 0.01 | 769 | 0.02600780234070221 |
| baseline_v1 | Argentina | quarter_final | Senegal | 11 | 0.0055 | 769 | 0.014304291287386216 |
| baseline_v1 | Argentina | quarter_final | Austria | 11 | 0.0055 | 769 | 0.014304291287386216 |
| baseline_v1 | Argentina | quarter_final | South Africa | 10 | 0.005 | 769 | 0.013003901170351105 |
| baseline_v1 | Argentina | quarter_final | France | 10 | 0.005 | 769 | 0.013003901170351105 |
| baseline_v1 | Argentina | quarter_final | Spain | 10 | 0.005 | 769 | 0.013003901170351105 |
| baseline_v1 | Argentina | quarter_final | Ghana | 9 | 0.0045 | 769 | 0.011703511053315995 |
| baseline_v1 | Argentina | quarter_final | Qatar | 9 | 0.0045 | 769 | 0.011703511053315995 |
| baseline_v1 | Argentina | quarter_final | Algeria | 9 | 0.0045 | 769 | 0.011703511053315995 |
| baseline_v1 | Argentina | quarter_final | Norway | 8 | 0.004 | 769 | 0.010403120936280884 |
| baseline_v1 | Argentina | quarter_final | Mexico | 8 | 0.004 | 769 | 0.010403120936280884 |
| baseline_v1 | Argentina | quarter_final | Canada | 8 | 0.004 | 769 | 0.010403120936280884 |
| baseline_v1 | Argentina | quarter_final | Democratic Republic of the Congo | 8 | 0.004 | 769 | 0.010403120936280884 |
| baseline_v1 | Argentina | quarter_final | Panama | 7 | 0.0035 | 769 | 0.009102730819245773 |
| baseline_v1 | Argentina | quarter_final | Bosnia and Herzegovina | 6 | 0.003 | 769 | 0.007802340702210663 |
| baseline_v1 | Argentina | quarter_final | Ivory Coast | 6 | 0.003 | 769 | 0.007802340702210663 |
| baseline_v1 | Argentina | quarter_final | South Korea | 4 | 0.002 | 769 | 0.005201560468140442 |
| baseline_v1 | Argentina | quarter_final | Switzerland | 4 | 0.002 | 769 | 0.005201560468140442 |
| baseline_v1 | Argentina | quarter_final | Paraguay | 4 | 0.002 | 769 | 0.005201560468140442 |
| baseline_v1 | Argentina | quarter_final | Germany | 4 | 0.002 | 769 | 0.005201560468140442 |
| baseline_v1 | Argentina | quarter_final | Iraq | 3 | 0.0015 | 769 | 0.0039011703511053317 |
| baseline_v1 | Argentina | quarter_final | Uruguay | 3 | 0.0015 | 769 | 0.0039011703511053317 |
| baseline_v1 | Argentina | quarter_final | Ecuador | 2 | 0.001 | 769 | 0.002600780234070221 |
| baseline_v1 | Argentina | quarter_final | Saudi Arabia | 2 | 0.001 | 769 | 0.002600780234070221 |
| baseline_v1 | Argentina | quarter_final | Jordan | 2 | 0.001 | 769 | 0.002600780234070221 |
| baseline_v1 | Argentina | quarter_final | Curaçao | 2 | 0.001 | 769 | 0.002600780234070221 |
| baseline_v1 | Argentina | quarter_final | Cape Verde | 1 | 0.0005 | 769 | 0.0013003901170351106 |
| baseline_v1 | Argentina | quarter_final | Netherlands | 1 | 0.0005 | 769 | 0.0013003901170351106 |
| baseline_v1 | Argentina | quarter_final | Czech Republic | 1 | 0.0005 | 769 | 0.0013003901170351106 |
| baseline_v1 | Argentina | round_of_16 | Canada | 145 | 0.0725 | 1141 | 0.1270815074496056 |
| baseline_v1 | Argentina | round_of_16 | Algeria | 90 | 0.045 | 1141 | 0.07887817703768624 |
| baseline_v1 | Argentina | round_of_16 | Switzerland | 74 | 0.037 | 1141 | 0.06485539000876424 |
| baseline_v1 | Argentina | round_of_16 | Iran | 61 | 0.0305 | 1141 | 0.05346187554776512 |
| baseline_v1 | Argentina | round_of_16 | Belgium | 59 | 0.0295 | 1141 | 0.051709027169149865 |
| baseline_v1 | Argentina | round_of_16 | Portugal | 59 | 0.0295 | 1141 | 0.051709027169149865 |
| baseline_v1 | Argentina | round_of_16 | Egypt | 56 | 0.028 | 1141 | 0.049079754601226995 |
| baseline_v1 | Argentina | round_of_16 | Croatia | 55 | 0.0275 | 1141 | 0.04820333041191937 |
| baseline_v1 | Argentina | round_of_16 | England | 55 | 0.0275 | 1141 | 0.04820333041191937 |
| baseline_v1 | Argentina | round_of_16 | Uzbekistan | 50 | 0.025 | 1141 | 0.04382120946538125 |
| baseline_v1 | Argentina | round_of_16 | Austria | 47 | 0.0235 | 1141 | 0.04119193689745837 |
| baseline_v1 | Argentina | round_of_16 | New Zealand | 43 | 0.0215 | 1141 | 0.03768624014022787 |
| baseline_v1 | Argentina | round_of_16 | Ghana | 42 | 0.021 | 1141 | 0.03680981595092025 |
| baseline_v1 | Argentina | round_of_16 | Colombia | 41 | 0.0205 | 1141 | 0.03593339176161262 |
| baseline_v1 | Argentina | round_of_16 | Democratic Republic of the Congo | 39 | 0.0195 | 1141 | 0.03418054338299737 |
| baseline_v1 | Argentina | round_of_16 | Jordan | 34 | 0.017 | 1141 | 0.029798422436459245 |
| baseline_v1 | Argentina | round_of_16 | Qatar | 32 | 0.016 | 1141 | 0.028045574057843997 |
| baseline_v1 | Argentina | round_of_16 | Spain | 22 | 0.011 | 1141 | 0.019281332164767746 |
| baseline_v1 | Argentina | round_of_16 | Panama | 18 | 0.009 | 1141 | 0.015775635407537247 |
| baseline_v1 | Argentina | round_of_16 | Uruguay | 16 | 0.008 | 1141 | 0.014022787028921999 |
| baseline_v1 | Argentina | round_of_16 | Bosnia and Herzegovina | 15 | 0.0075 | 1141 | 0.013146362839614373 |
| baseline_v1 | Argentina | round_of_16 | Saudi Arabia | 10 | 0.005 | 1141 | 0.008764241893076249 |
| baseline_v1 | Argentina | round_of_16 | Cape Verde | 9 | 0.0045 | 1141 | 0.007887817703768623 |
| baseline_v1 | Argentina | round_of_16 | South Korea | 7 | 0.0035 | 1141 | 0.006134969325153374 |
| baseline_v1 | Argentina | round_of_16 | United States | 7 | 0.0035 | 1141 | 0.006134969325153374 |
| baseline_v1 | Argentina | round_of_16 | Australia | 5 | 0.0025 | 1141 | 0.0043821209465381246 |
| baseline_v1 | Argentina | round_of_16 | Curaçao | 5 | 0.0025 | 1141 | 0.0043821209465381246 |
| baseline_v1 | Argentina | round_of_16 | South Africa | 5 | 0.0025 | 1141 | 0.0043821209465381246 |
| baseline_v1 | Argentina | round_of_16 | Netherlands | 5 | 0.0025 | 1141 | 0.0043821209465381246 |
| baseline_v1 | Argentina | round_of_16 | Germany | 4 | 0.002 | 1141 | 0.0035056967572304996 |
| baseline_v1 | Argentina | round_of_16 | Iraq | 4 | 0.002 | 1141 | 0.0035056967572304996 |
| baseline_v1 | Argentina | round_of_16 | Senegal | 4 | 0.002 | 1141 | 0.0035056967572304996 |
| baseline_v1 | Argentina | round_of_16 | Mexico | 4 | 0.002 | 1141 | 0.0035056967572304996 |
| baseline_v1 | Argentina | round_of_16 | Ivory Coast | 4 | 0.002 | 1141 | 0.0035056967572304996 |
| baseline_v1 | Argentina | round_of_16 | Czech Republic | 3 | 0.0015 | 1141 | 0.0026292725679228747 |
| baseline_v1 | Argentina | round_of_16 | Norway | 2 | 0.001 | 1141 | 0.0017528483786152498 |
| baseline_v1 | Argentina | round_of_16 | Turkey | 2 | 0.001 | 1141 | 0.0017528483786152498 |
| baseline_v1 | Argentina | round_of_16 | Tunisia | 2 | 0.001 | 1141 | 0.0017528483786152498 |
| baseline_v1 | Argentina | round_of_16 | Brazil | 2 | 0.001 | 1141 | 0.0017528483786152498 |
| baseline_v1 | Argentina | round_of_16 | Ecuador | 2 | 0.001 | 1141 | 0.0017528483786152498 |
| baseline_v1 | Argentina | round_of_16 | Japan | 1 | 0.0005 | 1141 | 0.0008764241893076249 |
| baseline_v1 | Argentina | round_of_16 | France | 1 | 0.0005 | 1141 | 0.0008764241893076249 |
| baseline_v1 | Argentina | round_of_32 | Spain | 605 | 0.3025 | 1736 | 0.3485023041474654 |
| baseline_v1 | Argentina | round_of_32 | Uruguay | 366 | 0.183 | 1736 | 0.2108294930875576 |
