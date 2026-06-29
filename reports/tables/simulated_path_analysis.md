# Simulated Path Analysis

## Executive Summary
- This is diagnostics only; no model, bracket, qualification, raw-data, odds, scraping, or weight tuning was performed.
- The trace sample contains `2000` simulations per model variant for: baseline_v1, baseline_v2.
- Team strength uses `fixture_or_team_features:rating` from `data/processed/fixture_prediction_input_rated.csv`.
- High or surprising champion rates are interpreted as mixed effects from modeled team strength, group-slot paths, repeated opponents, elite-team exposure, and simulation noise.
- Simulation-noise check (baseline_v2): Morocco vs Belgium: overlapping champion-rate CIs; Iran vs France: overlapping champion-rate CIs.

## Inputs And Methodology
- trace file: `data/processed/simulated_path_traces.csv`
- config: `configs/final_pipeline_report_rated_fast.yaml`
- simulations per variant: `2000`
- model variants present: baseline_v1, baseline_v2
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

- trace rows: `192000`
- unique sim ids per variant: `{'baseline_v1': 2000, 'baseline_v2': 2000}`

## Champion Final Qualification Overview
### Selected Teams
| model_variant | team | qualification_rate | semi_final_rate | final_rate | champion_rate |
| --- | --- | --- | --- | --- | --- |
| baseline_v1 | Morocco | 0.9085 | 0.244 | 0.15 | 0.0935 |
| baseline_v1 | Portugal | 0.881 | 0.216 | 0.1295 | 0.079 |
| baseline_v1 | Iran | 0.815 | 0.2225 | 0.1355 | 0.077 |
| baseline_v1 | Spain | 0.9405 | 0.228 | 0.1305 | 0.076 |
| baseline_v1 | England | 0.935 | 0.252 | 0.1415 | 0.0745 |
| baseline_v1 | Argentina | 0.868 | 0.2315 | 0.1345 | 0.071 |
| baseline_v1 | Brazil | 0.911 | 0.207 | 0.1185 | 0.069 |
| baseline_v1 | Belgium | 0.778 | 0.1905 | 0.1125 | 0.0575 |
| baseline_v1 | France | 0.791 | 0.144 | 0.0695 | 0.036 |
| baseline_v1 | Germany | 0.806 | 0.1 | 0.0475 | 0.0185 |
| baseline_v2 | Argentina | 0.972 | 0.421 | 0.2955 | 0.1925 |
| baseline_v2 | Morocco | 0.9605 | 0.3265 | 0.2135 | 0.1305 |
| baseline_v2 | Belgium | 0.9315 | 0.2945 | 0.177 | 0.1035 |
| baseline_v2 | Portugal | 0.941 | 0.277 | 0.1665 | 0.091 |
| baseline_v2 | Spain | 0.9855 | 0.269 | 0.1445 | 0.0755 |
| baseline_v2 | Brazil | 0.943 | 0.2145 | 0.125 | 0.0745 |
| baseline_v2 | Iran | 0.864 | 0.1845 | 0.1045 | 0.0535 |
| baseline_v2 | England | 0.9665 | 0.253 | 0.111 | 0.0485 |
| baseline_v2 | Germany | 0.947 | 0.1935 | 0.101 | 0.0455 |
| baseline_v2 | France | 0.8805 | 0.1955 | 0.091 | 0.037 |

### Top 15 Champion Teams
| model_variant | team | qualification_rate | final_rate | champion_rate |
| --- | --- | --- | --- | --- |
| baseline_v1 | Morocco | 0.9085 | 0.15 | 0.0935 |
| baseline_v1 | Portugal | 0.881 | 0.1295 | 0.079 |
| baseline_v1 | Iran | 0.815 | 0.1355 | 0.077 |
| baseline_v1 | Spain | 0.9405 | 0.1305 | 0.076 |
| baseline_v1 | England | 0.935 | 0.1415 | 0.0745 |
| baseline_v1 | Argentina | 0.868 | 0.1345 | 0.071 |
| baseline_v1 | Brazil | 0.911 | 0.1185 | 0.069 |
| baseline_v1 | Belgium | 0.778 | 0.1125 | 0.0575 |
| baseline_v1 | Senegal | 0.8105 | 0.1005 | 0.0575 |
| baseline_v1 | Algeria | 0.8235 | 0.0905 | 0.0415 |
| baseline_v1 | Japan | 0.859 | 0.072 | 0.039 |
| baseline_v1 | France | 0.791 | 0.0695 | 0.036 |
| baseline_v1 | Australia | 0.882 | 0.05 | 0.022 |
| baseline_v1 | Canada | 0.8655 | 0.05 | 0.019 |
| baseline_v1 | Germany | 0.806 | 0.0475 | 0.0185 |


## Group And Slot Effects
### Group Finish Outcomes
| model_variant | team | group_finish_position | count | qualified_rate_from_position | champion_rate_from_position | final_rate_from_position | average_path_difficulty_from_position |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | 1 | 835 | 1.0 | 0.08742514970059881 | 0.18083832335329342 | 0.5664244427811044 |
| baseline_v1 | Argentina | 2 | 610 | 1.0 | 0.07213114754098361 | 0.11967213114754098 | 0.7502342326958106 |
| baseline_v1 | Argentina | 3 | 359 | 0.8105849582172702 | 0.06963788300835655 | 0.12534818941504178 | 0.5388697976326843 |
| baseline_v1 | Argentina | 4 | 196 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | Belgium | 1 | 699 | 1.0 | 0.09585121602288985 | 0.16022889842632332 | 0.5350200186774758 |
| baseline_v1 | Belgium | 2 | 528 | 1.0 | 0.054924242424242424 | 0.14015151515151514 | 0.5999210858585858 |
| baseline_v1 | Belgium | 3 | 458 | 0.7183406113537117 | 0.04148471615720524 | 0.0851528384279476 | 0.5951642181695374 |
| baseline_v1 | Belgium | 4 | 315 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | Brazil | 1 | 891 | 1.0 | 0.0718294051627385 | 0.12345679012345678 | 0.6229119902731014 |
| baseline_v1 | Brazil | 2 | 656 | 1.0 | 0.07469512195121951 | 0.1326219512195122 | 0.6610965553014905 |
| baseline_v1 | Brazil | 3 | 341 | 0.8064516129032258 | 0.07331378299120235 | 0.11730205278592376 | 0.5594034090909091 |
| baseline_v1 | Brazil | 4 | 112 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | England | 1 | 1207 | 1.0 | 0.08285004142502071 | 0.16072908036454017 | 0.5730918599834299 |
| baseline_v1 | England | 2 | 475 | 1.0 | 0.07157894736842105 | 0.12210526315789473 | 0.6578117690058479 |
| baseline_v1 | England | 3 | 223 | 0.8430493273542601 | 0.06726457399103139 | 0.13901345291479822 | 0.6509659426713948 |
| baseline_v1 | England | 4 | 95 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | France | 1 | 689 | 1.0 | 0.03483309143686502 | 0.07111756168359942 | 0.5503411748105145 |
| baseline_v1 | France | 2 | 563 | 1.0 | 0.06216696269982238 | 0.1172291296625222 | 0.5135330323662917 |
| baseline_v1 | France | 3 | 449 | 0.734966592427617 | 0.028953229398663696 | 0.053452115812917596 | 0.6297443181818181 |
| baseline_v1 | France | 4 | 299 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | Germany | 1 | 724 | 1.0 | 0.020718232044198894 | 0.05110497237569061 | 0.57986302946593 |
| baseline_v1 | Germany | 2 | 569 | 1.0 | 0.022847100175746926 | 0.0632688927943761 | 0.6337821592462409 |
| baseline_v1 | Germany | 3 | 427 | 0.747072599531616 | 0.02107728337236534 | 0.05152224824355972 | 0.5407458202716823 |
| baseline_v1 | Germany | 4 | 280 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | Iran | 1 | 712 | 1.0 | 0.08848314606741572 | 0.16432584269662923 | 0.5191057564762797 |
| baseline_v1 | Iran | 2 | 617 | 1.0 | 0.09562398703403566 | 0.15883306320907617 | 0.5956870160273726 |
| baseline_v1 | Iran | 3 | 405 | 0.7432098765432099 | 0.07901234567901234 | 0.1382716049382716 | 0.5921355897009967 |
| baseline_v1 | Iran | 4 | 266 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | Morocco | 1 | 835 | 1.0 | 0.11497005988023952 | 0.17604790419161676 | 0.6368797821024617 |
| baseline_v1 | Morocco | 2 | 714 | 1.0 | 0.09243697478991597 | 0.14145658263305322 | 0.6901724926081544 |
| baseline_v1 | Morocco | 3 | 332 | 0.8072289156626506 | 0.07530120481927711 | 0.1566265060240964 | 0.5818680037313433 |
| baseline_v1 | Morocco | 4 | 119 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | Portugal | 1 | 1004 | 1.0 | 0.08864541832669323 | 0.14143426294820718 | 0.5502298099269588 |
| baseline_v1 | Portugal | 2 | 519 | 1.0 | 0.08863198458574181 | 0.13872832369942195 | 0.624367774566474 |
| baseline_v1 | Portugal | 3 | 308 | 0.775974025974026 | 0.07467532467532467 | 0.1461038961038961 | 0.6839304393305439 |
| baseline_v1 | Portugal | 4 | 169 | 0.0 | 0.0 | 0.0 |  |
| baseline_v1 | Spain | 1 | 1279 | 1.0 | 0.07896794370602032 | 0.1344800625488663 | 0.6320725827469377 |
| baseline_v1 | Spain | 2 | 444 | 1.0 | 0.08558558558558559 | 0.15090090090090091 | 0.6525783596096095 |
| baseline_v1 | Spain | 3 | 192 | 0.8229166666666666 | 0.06770833333333333 | 0.11458333333333333 | 0.5512877988748242 |
| baseline_v1 | Spain | 4 | 85 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | Argentina | 1 | 1264 | 1.0 | 0.21360759493670886 | 0.3322784810126582 | 0.5760181797204641 |
| baseline_v2 | Argentina | 2 | 523 | 1.0 | 0.16061185468451242 | 0.2332695984703633 | 0.8094154981941789 |
| baseline_v2 | Argentina | 3 | 174 | 0.9022988505747126 | 0.1781609195402299 | 0.28160919540229884 | 0.604395567940552 |
| baseline_v2 | Argentina | 4 | 39 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | Belgium | 1 | 1015 | 1.0 | 0.12118226600985221 | 0.20394088669950738 | 0.5655038998357964 |
| baseline_v2 | Belgium | 2 | 614 | 1.0 | 0.10586319218241043 | 0.18729641693811075 | 0.6504860545602605 |
| baseline_v2 | Belgium | 3 | 283 | 0.8268551236749117 | 0.06713780918727916 | 0.11307420494699646 | 0.6762590515194682 |
| baseline_v2 | Belgium | 4 | 88 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | Brazil | 1 | 844 | 1.0 | 0.08293838862559241 | 0.1338862559241706 | 0.687276609399684 |
| baseline_v2 | Brazil | 2 | 826 | 1.0 | 0.06779661016949153 | 0.11501210653753027 | 0.7392466202582728 |
| baseline_v2 | Brazil | 3 | 262 | 0.8244274809160306 | 0.08778625954198473 | 0.16030534351145037 | 0.6430266203703704 |
| baseline_v2 | Brazil | 4 | 68 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | England | 1 | 1371 | 1.0 | 0.05616338439095551 | 0.13202042304886943 | 0.5893911074641381 |
| baseline_v2 | England | 2 | 442 | 1.0 | 0.03167420814479638 | 0.06561085972850679 | 0.6932810143288084 |
| baseline_v2 | England | 3 | 143 | 0.8391608391608392 | 0.04195804195804196 | 0.08391608391608392 | 0.7434360532407406 |
| baseline_v2 | England | 4 | 44 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | France | 1 | 910 | 1.0 | 0.02967032967032967 | 0.07912087912087912 | 0.5860916514041514 |
| baseline_v2 | France | 2 | 572 | 1.0 | 0.05944055944055944 | 0.14160839160839161 | 0.5707140515734265 |
| baseline_v2 | France | 3 | 358 | 0.7793296089385475 | 0.036312849162011177 | 0.08100558659217877 | 0.6907706093189964 |
| baseline_v2 | France | 4 | 160 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | Germany | 1 | 1182 | 1.0 | 0.04483925549915398 | 0.09475465313028765 | 0.6244586035909006 |
| baseline_v2 | Germany | 2 | 516 | 1.0 | 0.05426356589147287 | 0.1298449612403101 | 0.6782111326442722 |
| baseline_v2 | Germany | 3 | 230 | 0.8521739130434782 | 0.043478260869565216 | 0.1 | 0.6328275581065759 |
| baseline_v2 | Germany | 4 | 72 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | Iran | 1 | 693 | 1.0 | 0.05627705627705628 | 0.12554112554112554 | 0.5462231441398108 |
| baseline_v2 | Iran | 2 | 695 | 1.0 | 0.06618705035971223 | 0.11654676258992806 | 0.6396200539568345 |
| baseline_v2 | Iran | 3 | 439 | 0.7744874715261959 | 0.05011389521640091 | 0.09339407744874716 | 0.6717289624183006 |
| baseline_v2 | Iran | 4 | 173 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | Morocco | 1 | 1012 | 1.0 | 0.1422924901185771 | 0.22727272727272727 | 0.7105398413482653 |
| baseline_v2 | Morocco | 2 | 716 | 1.0 | 0.11731843575418995 | 0.2011173184357542 | 0.7563821481222843 |
| baseline_v2 | Morocco | 3 | 231 | 0.8354978354978355 | 0.14285714285714285 | 0.22943722943722944 | 0.6761756980426024 |
| baseline_v2 | Morocco | 4 | 41 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | Portugal | 1 | 1275 | 1.0 | 0.10196078431372549 | 0.18274509803921568 | 0.5803104575163398 |
| baseline_v2 | Portugal | 2 | 441 | 1.0 | 0.07256235827664399 | 0.14965986394557823 | 0.7104280832703452 |
| baseline_v2 | Portugal | 3 | 203 | 0.8177339901477833 | 0.09852216748768473 | 0.16748768472906403 | 0.7270896084337349 |
| baseline_v2 | Portugal | 4 | 81 | 0.0 | 0.0 | 0.0 |  |
| baseline_v2 | Spain | 1 | 1611 | 1.0 | 0.07386716325263812 | 0.1371818746120422 | 0.6564885940409684 |
| baseline_v2 | Spain | 2 | 281 | 1.0 | 0.0711743772241993 | 0.17793594306049823 | 0.7473581455120601 |
| baseline_v2 | Spain | 3 | 87 | 0.9080459770114943 | 0.13793103448275862 | 0.20689655172413793 | 0.6113440576652603 |
| baseline_v2 | Spain | 4 | 21 | 0.0 | 0.0 | 0.0 |  |

### Slot Distribution And Outcomes
| model_variant | team | qualified_as | frequency_over_all_sims | frequency_given_qualified | champion_rate_from_slot | final_rate_from_slot | semi_final_rate_from_slot |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | J1 | 0.4175 | 0.48099078341013823 | 0.08742514970059881 | 0.18083832335329342 | 0.28502994011976046 |
| baseline_v1 | Argentina | J2 | 0.305 | 0.3513824884792627 | 0.07213114754098361 | 0.11967213114754098 | 0.2459016393442623 |
| baseline_v1 | Argentina | J3 | 0.1455 | 0.1676267281105991 | 0.0859106529209622 | 0.15463917525773196 | 0.25773195876288657 |
| baseline_v1 | Belgium | G1 | 0.3495 | 0.44922879177377895 | 0.09585121602288985 | 0.16022889842632332 | 0.2761087267525036 |
| baseline_v1 | Belgium | G2 | 0.264 | 0.3393316195372751 | 0.054924242424242424 | 0.14015151515151514 | 0.23106060606060605 |
| baseline_v1 | Belgium | G3 | 0.1645 | 0.21143958868894602 | 0.057750759878419454 | 0.11854103343465046 | 0.2006079027355623 |
| baseline_v1 | Brazil | C1 | 0.4455 | 0.48902305159165754 | 0.0718294051627385 | 0.12345679012345678 | 0.23007856341189675 |
| baseline_v1 | Brazil | C2 | 0.328 | 0.3600439077936334 | 0.07469512195121951 | 0.1326219512195122 | 0.21646341463414634 |
| baseline_v1 | Brazil | C3 | 0.1375 | 0.1509330406147091 | 0.09090909090909091 | 0.14545454545454545 | 0.24363636363636362 |
| baseline_v1 | England | L1 | 0.6035 | 0.6454545454545455 | 0.08285004142502071 | 0.16072908036454017 | 0.3007456503728252 |
| baseline_v1 | England | L2 | 0.2375 | 0.2540106951871658 | 0.07157894736842105 | 0.12210526315789473 | 0.20210526315789473 |
| baseline_v1 | England | L3 | 0.094 | 0.10053475935828877 | 0.0797872340425532 | 0.16489361702127658 | 0.2393617021276596 |
| baseline_v1 | France | I1 | 0.3445 | 0.43552465233881166 | 0.03483309143686502 | 0.07111756168359942 | 0.1567489114658926 |
| baseline_v1 | France | I2 | 0.2815 | 0.3558786346396966 | 0.06216696269982238 | 0.1172291296625222 | 0.23090586145648312 |
| baseline_v1 | France | I3 | 0.165 | 0.20859671302149177 | 0.03939393939393939 | 0.07272727272727272 | 0.15151515151515152 |
| baseline_v1 | Germany | E1 | 0.362 | 0.4491315136476427 | 0.020718232044198894 | 0.05110497237569061 | 0.09944751381215469 |
| baseline_v1 | Germany | E2 | 0.2845 | 0.3529776674937965 | 0.022847100175746926 | 0.0632688927943761 | 0.140597539543058 |
| baseline_v1 | Germany | E3 | 0.1595 | 0.1978908188585608 | 0.02821316614420063 | 0.06896551724137931 | 0.15047021943573669 |
| baseline_v1 | Iran | G1 | 0.356 | 0.4368098159509202 | 0.08848314606741572 | 0.16432584269662923 | 0.2893258426966292 |
| baseline_v1 | Iran | G2 | 0.3085 | 0.37852760736196317 | 0.09562398703403566 | 0.15883306320907617 | 0.2576985413290113 |
| baseline_v1 | Iran | G3 | 0.1505 | 0.18466257668711655 | 0.10631229235880399 | 0.18604651162790697 | 0.26578073089701 |
| baseline_v1 | Morocco | C1 | 0.4175 | 0.45954870665932857 | 0.11497005988023952 | 0.17604790419161676 | 0.29101796407185626 |
| baseline_v1 | Morocco | C2 | 0.357 | 0.3929554210236654 | 0.09243697478991597 | 0.14145658263305322 | 0.22969187675070027 |
| baseline_v1 | Morocco | C3 | 0.134 | 0.14749587231700606 | 0.09328358208955224 | 0.19402985074626866 | 0.30223880597014924 |
| baseline_v1 | Portugal | K1 | 0.502 | 0.5698070374574348 | 0.08864541832669323 | 0.14143426294820718 | 0.2300796812749004 |
| baseline_v1 | Portugal | K2 | 0.2595 | 0.2945516458569807 | 0.08863198458574181 | 0.13872832369942195 | 0.2466281310211946 |
| baseline_v1 | Portugal | K3 | 0.1195 | 0.13564131668558457 | 0.09623430962343096 | 0.18828451882845187 | 0.3054393305439331 |
| baseline_v1 | Spain | H1 | 0.6395 | 0.6799574694311536 | 0.07896794370602032 | 0.1344800625488663 | 0.2439405785770133 |
| baseline_v1 | Spain | H2 | 0.222 | 0.23604465709728867 | 0.08558558558558559 | 0.15090090090090091 | 0.23423423423423423 |
| baseline_v1 | Spain | H3 | 0.079 | 0.08399787347155768 | 0.08227848101265822 | 0.13924050632911392 | 0.25316455696202533 |
| baseline_v2 | Argentina | J1 | 0.632 | 0.6502057613168725 | 0.21360759493670886 | 0.3322784810126582 | 0.4485759493670886 |
| baseline_v2 | Argentina | J2 | 0.2615 | 0.2690329218106996 | 0.16061185468451242 | 0.2332695984703633 | 0.390057361376673 |
| baseline_v2 | Argentina | J3 | 0.0785 | 0.08076131687242798 | 0.19745222929936307 | 0.31210191082802546 | 0.45222929936305734 |
| baseline_v2 | Belgium | G1 | 0.5075 | 0.5448201825013419 | 0.12118226600985221 | 0.20394088669950738 | 0.3586206896551724 |
| baseline_v2 | Belgium | G2 | 0.307 | 0.3295759527643586 | 0.10586319218241043 | 0.18729641693811075 | 0.2768729641693811 |
| baseline_v2 | Belgium | G3 | 0.117 | 0.12560386473429952 | 0.0811965811965812 | 0.13675213675213677 | 0.23504273504273504 |
| baseline_v2 | Brazil | C1 | 0.422 | 0.44750795334040294 | 0.08293838862559241 | 0.1338862559241706 | 0.23459715639810427 |
| baseline_v2 | Brazil | C2 | 0.413 | 0.43796394485683987 | 0.06779661016949153 | 0.11501210653753027 | 0.20581113801452786 |
| baseline_v2 | Brazil | C3 | 0.108 | 0.11452810180275716 | 0.10648148148148148 | 0.19444444444444445 | 0.2824074074074074 |
| baseline_v2 | England | L1 | 0.6855 | 0.7092602172788411 | 0.05616338439095551 | 0.13202042304886943 | 0.30196936542669583 |
| baseline_v2 | England | L2 | 0.221 | 0.22866011381272633 | 0.03167420814479638 | 0.06561085972850679 | 0.16968325791855204 |
| baseline_v2 | England | L3 | 0.06 | 0.062079668908432487 | 0.05 | 0.1 | 0.14166666666666666 |
| baseline_v2 | France | I1 | 0.455 | 0.5167518455423055 | 0.02967032967032967 | 0.07912087912087912 | 0.189010989010989 |
| baseline_v2 | France | I2 | 0.286 | 0.32481544576944915 | 0.05944055944055944 | 0.14160839160839161 | 0.28146853146853146 |
| baseline_v2 | France | I3 | 0.1395 | 0.15843270868824533 | 0.04659498207885305 | 0.1039426523297491 | 0.2078853046594982 |
| baseline_v2 | Germany | E1 | 0.591 | 0.6240760295670539 | 0.04483925549915398 | 0.09475465313028765 | 0.17766497461928935 |
| baseline_v2 | Germany | E2 | 0.258 | 0.27243928194297784 | 0.05426356589147287 | 0.1298449612403101 | 0.2596899224806202 |
| baseline_v2 | Germany | E3 | 0.098 | 0.10348468848996832 | 0.05102040816326531 | 0.11734693877551021 | 0.2193877551020408 |
| baseline_v2 | Iran | G1 | 0.3465 | 0.4010416666666667 | 0.05627705627705628 | 0.12554112554112554 | 0.2611832611832612 |
| baseline_v2 | Iran | G2 | 0.3475 | 0.40219907407407407 | 0.06618705035971223 | 0.11654676258992806 | 0.18992805755395684 |
| baseline_v2 | Iran | G3 | 0.17 | 0.19675925925925927 | 0.06470588235294118 | 0.12058823529411765 | 0.16470588235294117 |
| baseline_v2 | Morocco | C1 | 0.506 | 0.5268089536699636 | 0.1422924901185771 | 0.22727272727272727 | 0.35375494071146246 |
| baseline_v2 | Morocco | C2 | 0.358 | 0.37272254034357105 | 0.11731843575418995 | 0.2011173184357542 | 0.3016759776536313 |
| baseline_v2 | Morocco | C3 | 0.0965 | 0.10046850598646538 | 0.17098445595854922 | 0.27461139896373055 | 0.40932642487046633 |
| baseline_v2 | Portugal | K1 | 0.6375 | 0.677470775770457 | 0.10196078431372549 | 0.18274509803921568 | 0.2917647058823529 |
| baseline_v2 | Portugal | K2 | 0.2205 | 0.23432518597236981 | 0.07256235827664399 | 0.14965986394557823 | 0.2766439909297052 |
| baseline_v2 | Portugal | K3 | 0.083 | 0.08820403825717323 | 0.12048192771084337 | 0.20481927710843373 | 0.3614457831325301 |
| baseline_v2 | Spain | H1 | 0.8055 | 0.817351598173516 | 0.07386716325263812 | 0.1371818746120422 | 0.26877715704531346 |
| baseline_v2 | Spain | H2 | 0.1405 | 0.14256722475900557 | 0.0711743772241993 | 0.17793594306049823 | 0.2491103202846975 |
| baseline_v2 | Spain | H3 | 0.0395 | 0.040081177067478435 | 0.1518987341772152 | 0.22784810126582278 | 0.4430379746835443 |


## Opponent Frequency By Round
| model_variant | team | round | opponent | count | frequency_over_all_sims | frequency_given_reached_round |
| --- | --- | --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | final | Morocco | 24 | 0.012 | 0.0892193308550185 |
| baseline_v1 | Argentina | final | Brazil | 23 | 0.0115 | 0.0855018587360594 |
| baseline_v1 | Argentina | final | Algeria | 22 | 0.011 | 0.0817843866171003 |
| baseline_v1 | Argentina | final | Portugal | 21 | 0.0105 | 0.0780669144981412 |
| baseline_v1 | Argentina | final | Iran | 19 | 0.0095 | 0.070631970260223 |
| baseline_v1 | Argentina | final | Spain | 19 | 0.0095 | 0.070631970260223 |
| baseline_v1 | Argentina | final | Senegal | 19 | 0.0095 | 0.070631970260223 |
| baseline_v1 | Argentina | final | Japan | 15 | 0.0075 | 0.0557620817843866 |
| baseline_v1 | Argentina | final | Belgium | 12 | 0.006 | 0.0446096654275092 |
| baseline_v1 | Argentina | final | Australia | 11 | 0.0055 | 0.0408921933085501 |
| baseline_v1 | Argentina | final | France | 7 | 0.0035 | 0.0260223048327137 |
| baseline_v1 | Argentina | final | Tunisia | 6 | 0.003 | 0.0223048327137546 |
| baseline_v1 | Argentina | final | Canada | 6 | 0.003 | 0.0223048327137546 |
| baseline_v1 | Argentina | final | Germany | 6 | 0.003 | 0.0223048327137546 |
| baseline_v1 | Argentina | final | Egypt | 6 | 0.003 | 0.0223048327137546 |
| baseline_v1 | Argentina | final | England | 6 | 0.003 | 0.0223048327137546 |
| baseline_v1 | Argentina | final | United States | 5 | 0.0025 | 0.0185873605947955 |
| baseline_v1 | Argentina | final | Netherlands | 5 | 0.0025 | 0.0185873605947955 |
| baseline_v1 | Argentina | final | Ivory Coast | 5 | 0.0025 | 0.0185873605947955 |
| baseline_v1 | Argentina | final | Norway | 4 | 0.002 | 0.0148698884758364 |
| baseline_v1 | Argentina | final | Democratic Republic of the Congo | 4 | 0.002 | 0.0148698884758364 |
| baseline_v1 | Argentina | final | Switzerland | 3 | 0.0015 | 0.0111524163568773 |
| baseline_v1 | Argentina | final | Colombia | 3 | 0.0015 | 0.0111524163568773 |
| baseline_v1 | Argentina | final | South Africa | 2 | 0.001 | 0.0074349442379182 |
| baseline_v1 | Argentina | final | Uzbekistan | 2 | 0.001 | 0.0074349442379182 |
| baseline_v1 | Argentina | final | Curaçao | 2 | 0.001 | 0.0074349442379182 |
| baseline_v1 | Argentina | final | Turkey | 2 | 0.001 | 0.0074349442379182 |
| baseline_v1 | Argentina | final | Mexico | 2 | 0.001 | 0.0074349442379182 |
| baseline_v1 | Argentina | final | South Korea | 1 | 0.0005 | 0.0037174721189591 |
| baseline_v1 | Argentina | final | Czech Republic | 1 | 0.0005 | 0.0037174721189591 |
| baseline_v1 | Argentina | final | Croatia | 1 | 0.0005 | 0.0037174721189591 |
| baseline_v1 | Argentina | final | Scotland | 1 | 0.0005 | 0.0037174721189591 |
| baseline_v1 | Argentina | final | New Zealand | 1 | 0.0005 | 0.0037174721189591 |
| baseline_v1 | Argentina | final | Uruguay | 1 | 0.0005 | 0.0037174721189591 |
| baseline_v1 | Argentina | final | Panama | 1 | 0.0005 | 0.0037174721189591 |
| baseline_v1 | Argentina | final | Haiti | 1 | 0.0005 | 0.0037174721189591 |
| baseline_v1 | Argentina | quarter_final | Belgium | 104 | 0.052 | 0.1352405721716515 |
| baseline_v1 | Argentina | quarter_final | Portugal | 99 | 0.0495 | 0.1287386215864759 |
| baseline_v1 | Argentina | quarter_final | Iran | 88 | 0.044 | 0.1144343302990897 |
| baseline_v1 | Argentina | quarter_final | United States | 64 | 0.032 | 0.083224967490247 |
| baseline_v1 | Argentina | quarter_final | Australia | 62 | 0.031 | 0.0806241872561768 |
| baseline_v1 | Argentina | quarter_final | Egypt | 43 | 0.0215 | 0.0559167750325097 |
| baseline_v1 | Argentina | quarter_final | Colombia | 29 | 0.0145 | 0.0377113133940182 |
| baseline_v1 | Argentina | quarter_final | New Zealand | 27 | 0.0135 | 0.0351105331599479 |
| baseline_v1 | Argentina | quarter_final | Turkey | 27 | 0.0135 | 0.0351105331599479 |
| baseline_v1 | Argentina | quarter_final | Croatia | 22 | 0.011 | 0.0286085825747724 |
| baseline_v1 | Argentina | quarter_final | England | 21 | 0.0105 | 0.0273081924577373 |
| baseline_v1 | Argentina | quarter_final | Uzbekistan | 20 | 0.01 | 0.0260078023407022 |
| baseline_v1 | Argentina | quarter_final | Senegal | 11 | 0.0055 | 0.0143042912873862 |
| baseline_v1 | Argentina | quarter_final | Austria | 11 | 0.0055 | 0.0143042912873862 |
| baseline_v1 | Argentina | quarter_final | South Africa | 10 | 0.005 | 0.0130039011703511 |
| baseline_v1 | Argentina | quarter_final | France | 10 | 0.005 | 0.0130039011703511 |
| baseline_v1 | Argentina | quarter_final | Spain | 10 | 0.005 | 0.0130039011703511 |
| baseline_v1 | Argentina | quarter_final | Ghana | 9 | 0.0045 | 0.0117035110533159 |
| baseline_v1 | Argentina | quarter_final | Qatar | 9 | 0.0045 | 0.0117035110533159 |
| baseline_v1 | Argentina | quarter_final | Algeria | 9 | 0.0045 | 0.0117035110533159 |
| baseline_v1 | Argentina | quarter_final | Norway | 8 | 0.004 | 0.0104031209362808 |
| baseline_v1 | Argentina | quarter_final | Mexico | 8 | 0.004 | 0.0104031209362808 |
| baseline_v1 | Argentina | quarter_final | Canada | 8 | 0.004 | 0.0104031209362808 |
| baseline_v1 | Argentina | quarter_final | Democratic Republic of the Congo | 8 | 0.004 | 0.0104031209362808 |
| baseline_v1 | Argentina | quarter_final | Panama | 7 | 0.0035 | 0.0091027308192457 |
| baseline_v1 | Argentina | quarter_final | Bosnia and Herzegovina | 6 | 0.003 | 0.0078023407022106 |
| baseline_v1 | Argentina | quarter_final | Ivory Coast | 6 | 0.003 | 0.0078023407022106 |
| baseline_v1 | Argentina | quarter_final | South Korea | 4 | 0.002 | 0.0052015604681404 |
| baseline_v1 | Argentina | quarter_final | Switzerland | 4 | 0.002 | 0.0052015604681404 |
| baseline_v1 | Argentina | quarter_final | Paraguay | 4 | 0.002 | 0.0052015604681404 |
| baseline_v1 | Argentina | quarter_final | Germany | 4 | 0.002 | 0.0052015604681404 |
| baseline_v1 | Argentina | quarter_final | Iraq | 3 | 0.0015 | 0.0039011703511053 |
| baseline_v1 | Argentina | quarter_final | Uruguay | 3 | 0.0015 | 0.0039011703511053 |
| baseline_v1 | Argentina | quarter_final | Ecuador | 2 | 0.001 | 0.0026007802340702 |
| baseline_v1 | Argentina | quarter_final | Saudi Arabia | 2 | 0.001 | 0.0026007802340702 |
| baseline_v1 | Argentina | quarter_final | Jordan | 2 | 0.001 | 0.0026007802340702 |
| baseline_v1 | Argentina | quarter_final | Curaçao | 2 | 0.001 | 0.0026007802340702 |
| baseline_v1 | Argentina | quarter_final | Cape Verde | 1 | 0.0005 | 0.0013003901170351 |
| baseline_v1 | Argentina | quarter_final | Netherlands | 1 | 0.0005 | 0.0013003901170351 |
| baseline_v1 | Argentina | quarter_final | Czech Republic | 1 | 0.0005 | 0.0013003901170351 |
| baseline_v1 | Argentina | round_of_16 | Canada | 145 | 0.0725 | 0.1270815074496056 |
| baseline_v1 | Argentina | round_of_16 | Algeria | 90 | 0.045 | 0.0788781770376862 |
| baseline_v1 | Argentina | round_of_16 | Switzerland | 74 | 0.037 | 0.0648553900087642 |
| baseline_v1 | Argentina | round_of_16 | Iran | 61 | 0.0305 | 0.0534618755477651 |
| baseline_v1 | Argentina | round_of_16 | Belgium | 59 | 0.0295 | 0.0517090271691498 |
| baseline_v1 | Argentina | round_of_16 | Portugal | 59 | 0.0295 | 0.0517090271691498 |
| baseline_v1 | Argentina | round_of_16 | Egypt | 56 | 0.028 | 0.0490797546012269 |
| baseline_v1 | Argentina | round_of_16 | Croatia | 55 | 0.0275 | 0.0482033304119193 |
| baseline_v1 | Argentina | round_of_16 | England | 55 | 0.0275 | 0.0482033304119193 |
| baseline_v1 | Argentina | round_of_16 | Uzbekistan | 50 | 0.025 | 0.0438212094653812 |
| baseline_v1 | Argentina | round_of_16 | Austria | 47 | 0.0235 | 0.0411919368974583 |
| baseline_v1 | Argentina | round_of_16 | New Zealand | 43 | 0.0215 | 0.0376862401402278 |
| baseline_v1 | Argentina | round_of_16 | Ghana | 42 | 0.021 | 0.0368098159509202 |
| baseline_v1 | Argentina | round_of_16 | Colombia | 41 | 0.0205 | 0.0359333917616126 |
| baseline_v1 | Argentina | round_of_16 | Democratic Republic of the Congo | 39 | 0.0195 | 0.0341805433829973 |
| baseline_v1 | Argentina | round_of_16 | Jordan | 34 | 0.017 | 0.0297984224364592 |
| baseline_v1 | Argentina | round_of_16 | Qatar | 32 | 0.016 | 0.0280455740578439 |
| baseline_v1 | Argentina | round_of_16 | Spain | 22 | 0.011 | 0.0192813321647677 |
| baseline_v1 | Argentina | round_of_16 | Panama | 18 | 0.009 | 0.0157756354075372 |
| baseline_v1 | Argentina | round_of_16 | Uruguay | 16 | 0.008 | 0.0140227870289219 |
| baseline_v1 | Argentina | round_of_16 | Bosnia and Herzegovina | 15 | 0.0075 | 0.0131463628396143 |
| baseline_v1 | Argentina | round_of_16 | Saudi Arabia | 10 | 0.005 | 0.0087642418930762 |
| baseline_v1 | Argentina | round_of_16 | Cape Verde | 9 | 0.0045 | 0.0078878177037686 |
| baseline_v1 | Argentina | round_of_16 | South Korea | 7 | 0.0035 | 0.0061349693251533 |
| baseline_v1 | Argentina | round_of_16 | United States | 7 | 0.0035 | 0.0061349693251533 |
| baseline_v1 | Argentina | round_of_16 | Australia | 5 | 0.0025 | 0.0043821209465381 |
| baseline_v1 | Argentina | round_of_16 | Curaçao | 5 | 0.0025 | 0.0043821209465381 |
| baseline_v1 | Argentina | round_of_16 | South Africa | 5 | 0.0025 | 0.0043821209465381 |
| baseline_v1 | Argentina | round_of_16 | Netherlands | 5 | 0.0025 | 0.0043821209465381 |
| baseline_v1 | Argentina | round_of_16 | Germany | 4 | 0.002 | 0.0035056967572304 |
| baseline_v1 | Argentina | round_of_16 | Iraq | 4 | 0.002 | 0.0035056967572304 |
| baseline_v1 | Argentina | round_of_16 | Senegal | 4 | 0.002 | 0.0035056967572304 |
| baseline_v1 | Argentina | round_of_16 | Mexico | 4 | 0.002 | 0.0035056967572304 |
| baseline_v1 | Argentina | round_of_16 | Ivory Coast | 4 | 0.002 | 0.0035056967572304 |
| baseline_v1 | Argentina | round_of_16 | Czech Republic | 3 | 0.0015 | 0.0026292725679228 |
| baseline_v1 | Argentina | round_of_16 | Norway | 2 | 0.001 | 0.0017528483786152 |
| baseline_v1 | Argentina | round_of_16 | Turkey | 2 | 0.001 | 0.0017528483786152 |
| baseline_v1 | Argentina | round_of_16 | Tunisia | 2 | 0.001 | 0.0017528483786152 |
| baseline_v1 | Argentina | round_of_16 | Brazil | 2 | 0.001 | 0.0017528483786152 |
| baseline_v1 | Argentina | round_of_16 | Ecuador | 2 | 0.001 | 0.0017528483786152 |
| baseline_v1 | Argentina | round_of_16 | Japan | 1 | 0.0005 | 0.0008764241893076 |
| baseline_v1 | Argentina | round_of_16 | France | 1 | 0.0005 | 0.0008764241893076 |
| baseline_v1 | Argentina | round_of_32 | Spain | 605 | 0.3025 | 0.3485023041474654 |
| baseline_v1 | Argentina | round_of_32 | Uruguay | 366 | 0.183 | 0.2108294930875576 |
| baseline_v1 | Argentina | round_of_32 | Saudi Arabia | 247 | 0.1235 | 0.1422811059907834 |
| baseline_v1 | Argentina | round_of_32 | Cape Verde | 227 | 0.1135 | 0.1307603686635944 |
| baseline_v1 | Argentina | round_of_32 | Canada | 75 | 0.0375 | 0.0432027649769585 |
| baseline_v1 | Argentina | round_of_32 | Switzerland | 48 | 0.024 | 0.0276497695852534 |
| baseline_v1 | Argentina | round_of_32 | Australia | 27 | 0.0135 | 0.015552995391705 |
| baseline_v1 | Argentina | round_of_32 | Qatar | 26 | 0.013 | 0.0149769585253456 |
| baseline_v1 | Argentina | round_of_32 | Bosnia and Herzegovina | 17 | 0.0085 | 0.0097926267281105 |
| baseline_v1 | Argentina | round_of_32 | Turkey | 16 | 0.008 | 0.0092165898617511 |
| baseline_v1 | Argentina | round_of_32 | Iran | 15 | 0.0075 | 0.0086405529953917 |
| baseline_v1 | Argentina | round_of_32 | United States | 15 | 0.0075 | 0.0086405529953917 |
| baseline_v1 | Argentina | round_of_32 | Belgium | 12 | 0.006 | 0.0069124423963133 |
| baseline_v1 | Argentina | round_of_32 | England | 12 | 0.006 | 0.0069124423963133 |
| baseline_v1 | Argentina | round_of_32 | Egypt | 7 | 0.0035 | 0.0040322580645161 |
| baseline_v1 | Argentina | round_of_32 | New Zealand | 6 | 0.003 | 0.0034562211981566 |
| baseline_v1 | Argentina | round_of_32 | Croatia | 6 | 0.003 | 0.0034562211981566 |
| baseline_v1 | Argentina | round_of_32 | Portugal | 4 | 0.002 | 0.0023041474654377 |
| baseline_v1 | Argentina | round_of_32 | Democratic Republic of the Congo | 2 | 0.001 | 0.0011520737327188 |
| baseline_v1 | Argentina | round_of_32 | Ghana | 1 | 0.0005 | 0.0005760368663594 |
| baseline_v1 | Argentina | round_of_32 | Uzbekistan | 1 | 0.0005 | 0.0005760368663594 |
| baseline_v1 | Argentina | round_of_32 | Panama | 1 | 0.0005 | 0.0005760368663594 |
| baseline_v1 | Argentina | semi_final | England | 50 | 0.025 | 0.1079913606911447 |
| baseline_v1 | Argentina | semi_final | Morocco | 43 | 0.0215 | 0.0928725701943844 |
| baseline_v1 | Argentina | semi_final | Senegal | 43 | 0.0215 | 0.0928725701943844 |
| baseline_v1 | Argentina | semi_final | Brazil | 34 | 0.017 | 0.0734341252699784 |
| baseline_v1 | Argentina | semi_final | Japan | 31 | 0.0155 | 0.0669546436285097 |
| baseline_v1 | Argentina | semi_final | France | 28 | 0.014 | 0.060475161987041 |
| baseline_v1 | Argentina | semi_final | Germany | 25 | 0.0125 | 0.0539956803455723 |
| baseline_v1 | Argentina | semi_final | South Korea | 19 | 0.0095 | 0.0410367170626349 |
| baseline_v1 | Argentina | semi_final | Portugal | 17 | 0.0085 | 0.0367170626349892 |
| baseline_v1 | Argentina | semi_final | Norway | 16 | 0.008 | 0.0345572354211663 |
| baseline_v1 | Argentina | semi_final | Ivory Coast | 16 | 0.008 | 0.0345572354211663 |
| baseline_v1 | Argentina | semi_final | South Africa | 13 | 0.0065 | 0.0280777537796976 |
| baseline_v1 | Argentina | semi_final | Mexico | 12 | 0.006 | 0.0259179265658747 |
| baseline_v1 | Argentina | semi_final | Czech Republic | 11 | 0.0055 | 0.0237580993520518 |
| baseline_v1 | Argentina | semi_final | Netherlands | 10 | 0.005 | 0.0215982721382289 |
| baseline_v1 | Argentina | semi_final | Switzerland | 9 | 0.0045 | 0.019438444924406 |
| baseline_v1 | Argentina | semi_final | Croatia | 9 | 0.0045 | 0.019438444924406 |
| baseline_v1 | Argentina | semi_final | Iraq | 9 | 0.0045 | 0.019438444924406 |
| baseline_v1 | Argentina | semi_final | Canada | 9 | 0.0045 | 0.019438444924406 |
| baseline_v1 | Argentina | semi_final | Curaçao | 9 | 0.0045 | 0.019438444924406 |


## Opponent Strength And Path Difficulty
### Average Opponent Strength By Round
| model_variant | team | round | reached_round_rate | avg_opponent_strength_rank | difficulty_index_mean | top_10_opponent_rate | bottom_16_opponent_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | round_of_32 | 0.868 | 18.046658986175114 | 0.616023425499232 | 0.3577188940092166 | 0.3029953917050691 |
| baseline_v1 | Argentina | round_of_16 | 0.5705 | 22.182296231375986 | 0.5167616126205083 | 0.16739702015775634 | 0.18054338299737072 |
| baseline_v1 | Argentina | quarter_final | 0.3845 | 19.69960988296489 | 0.573458495882098 | 0.22886866059817945 | 0.10013003901170352 |
| baseline_v1 | Argentina | semi_final | 0.2315 | 15.481641468682506 | 0.6759359251259899 | 0.3779697624190065 | 0.11231101511879049 |
| baseline_v1 | Argentina | final | 0.1345 | 15.479553903345725 | 0.672978624535316 | 0.3345724907063197 | 0.05947955390334572 |
| baseline_v1 | Morocco | round_of_32 | 0.9085 | 19.26692350027518 | 0.595693450742983 | 0.3175564116675839 | 0.3247110621904238 |
| baseline_v1 | Morocco | round_of_16 | 0.5965 | 13.95222129086337 | 0.7144366443140543 | 0.5146689019279128 | 0.1944677284157586 |
| baseline_v1 | Morocco | quarter_final | 0.366 | 17.5327868852459 | 0.6283014571948997 | 0.366120218579235 | 0.15300546448087432 |
| baseline_v1 | Morocco | semi_final | 0.244 | 15.508196721311476 | 0.6690146857923498 | 0.38729508196721313 | 0.06762295081967214 |
| baseline_v1 | Morocco | final | 0.15 | 14.996666666666666 | 0.683298611111111 | 0.44 | 0.08 |
| baseline_v1 | Iran | round_of_32 | 0.815 | 23.53312883435583 | 0.48512269938650304 | 0.041104294478527606 | 0.16809815950920245 |
| baseline_v1 | Iran | round_of_16 | 0.575 | 19.44782608695652 | 0.5810778985507246 | 0.3060869565217391 | 0.1356521739130435 |
| baseline_v1 | Iran | quarter_final | 0.378 | 14.794973544973544 | 0.6859705687830688 | 0.4695767195767196 | 0.0992063492063492 |
| baseline_v1 | Iran | semi_final | 0.2225 | 14.570786516853932 | 0.6968398876404495 | 0.41123595505617977 | 0.10337078651685393 |
| baseline_v1 | Iran | final | 0.1355 | 13.531365313653136 | 0.7177121771217713 | 0.4132841328413284 | 0.04428044280442804 |
| baseline_v1 | Belgium | round_of_32 | 0.778 | 23.204370179948587 | 0.4932117609254499 | 0.04627249357326478 | 0.16902313624678664 |
| baseline_v1 | Belgium | round_of_16 | 0.5405 | 19.098982423681775 | 0.5889801110083256 | 0.31174838112858466 | 0.12858464384828863 |
| baseline_v1 | Belgium | quarter_final | 0.3405 | 13.919236417033774 | 0.7067731277533039 | 0.4977973568281938 | 0.08223201174743025 |
| baseline_v1 | Belgium | semi_final | 0.1905 | 14.561679790026247 | 0.6972058180227472 | 0.4041994750656168 | 0.09711286089238845 |
| baseline_v1 | Belgium | final | 0.1125 | 15.0 | 0.6846759259259259 | 0.41333333333333333 | 0.06666666666666667 |
| baseline_v1 | Portugal | round_of_32 | 0.881 | 20.62939841089671 | 0.5558018823306848 | 0.27128263337116915 | 0.24120317820658344 |
| baseline_v1 | Portugal | round_of_16 | 0.604 | 20.033112582781456 | 0.5636813603752759 | 0.18460264900662252 | 0.10347682119205298 |
| baseline_v1 | Portugal | quarter_final | 0.357 | 18.801120448179272 | 0.592874649859944 | 0.22128851540616246 | 0.08683473389355742 |
| baseline_v1 | Portugal | semi_final | 0.216 | 16.90740740740741 | 0.6421682098765432 | 0.33564814814814814 | 0.1388888888888889 |
| baseline_v1 | Portugal | final | 0.1295 | 13.749034749034749 | 0.7119932432432432 | 0.3783783783783784 | 0.03861003861003861 |
| baseline_v1 | Spain | round_of_32 | 0.9405 | 17.636895268474216 | 0.617058745348219 | 0.3242955874534822 | 0.01648059542796385 |
| baseline_v1 | Spain | round_of_16 | 0.571 | 18.161120840630474 | 0.6112722562755399 | 0.3922942206654991 | 0.159369527145359 |
| baseline_v1 | Spain | quarter_final | 0.3685 | 21.525101763907735 | 0.5304161013116236 | 0.11397557666214382 | 0.09362279511533243 |
| baseline_v1 | Spain | semi_final | 0.228 | 14.866228070175438 | 0.6918631213450294 | 0.3684210526315789 | 0.1118421052631579 |
| baseline_v1 | Spain | final | 0.1305 | 15.57088122605364 | 0.6710967432950191 | 0.39846743295019155 | 0.07662835249042145 |
| baseline_v1 | Brazil | round_of_32 | 0.911 | 19.63336992316136 | 0.5874211031833151 | 0.27661909989023054 | 0.33150384193194293 |
| baseline_v1 | Brazil | round_of_16 | 0.5675 | 16.269603524229076 | 0.663546255506608 | 0.1682819383259912 | 0.173568281938326 |
| baseline_v1 | Brazil | quarter_final | 0.321 | 18.325545171339563 | 0.6116303219106958 | 0.29439252336448596 | 0.17289719626168223 |
| baseline_v1 | Brazil | semi_final | 0.207 | 14.917874396135266 | 0.6817632850241546 | 0.39855072463768115 | 0.050724637681159424 |
| baseline_v1 | Brazil | final | 0.1185 | 15.050632911392405 | 0.6805116033755274 | 0.41350210970464135 | 0.08016877637130802 |
| baseline_v1 | France | round_of_32 | 0.791 | 22.099241466498103 | 0.5257651179941003 | 0.32616940581542353 | 0.29329962073324906 |
| baseline_v1 | France | round_of_16 | 0.469 | 23.49040511727079 | 0.4903940120824449 | 0.17590618336886993 | 0.21641791044776118 |
| baseline_v1 | France | quarter_final | 0.29 | 14.76896551724138 | 0.6931752873563217 | 0.38448275862068965 | 0.10689655172413794 |
| baseline_v1 | France | semi_final | 0.144 | 16.083333333333332 | 0.6552372685185185 | 0.3298611111111111 | 0.034722222222222224 |
| baseline_v1 | France | final | 0.0695 | 14.877697841726619 | 0.6869754196642687 | 0.4028776978417266 | 0.10071942446043165 |
| baseline_v1 | Germany | round_of_32 | 0.806 | 20.333746898263026 | 0.5613110008271298 | 0.17493796526054592 | 0.20471464019851116 |
| baseline_v1 | Germany | round_of_16 | 0.439 | 19.931662870159453 | 0.5718370349278663 | 0.23690205011389523 | 0.21753986332574032 |
| baseline_v1 | Germany | quarter_final | 0.2265 | 15.624724061810154 | 0.6741399926416484 | 0.36644591611479027 | 0.15011037527593818 |
| baseline_v1 | Germany | semi_final | 0.1 | 15.235 | 0.6756770833333333 | 0.395 | 0.055 |
| baseline_v1 | Germany | final | 0.0475 | 15.421052631578947 | 0.6729166666666665 | 0.30526315789473685 | 0.042105263157894736 |
| baseline_v1 | England | round_of_32 | 0.935 | 18.66470588235294 | 0.6013981729055258 | 0.45080213903743316 | 0.22941176470588234 |
| baseline_v1 | England | round_of_16 | 0.605 | 21.344628099173555 | 0.5390323691460055 | 0.25206611570247933 | 0.23140495867768596 |
| baseline_v1 | England | quarter_final | 0.3895 | 20.43260590500642 | 0.5585419341035515 | 0.18741976893453144 | 0.14634146341463414 |
| baseline_v1 | England | semi_final | 0.252 | 16.515873015873016 | 0.6473007605820106 | 0.3253968253968254 | 0.061507936507936505 |
| baseline_v1 | England | final | 0.1415 | 14.26148409893993 | 0.7017078916372202 | 0.38162544169611307 | 0.04946996466431095 |
| baseline_v2 | Argentina | round_of_32 | 0.972 | 19.659465020576132 | 0.5805416237997256 | 0.3117283950617284 | 0.3559670781893004 |
| baseline_v2 | Argentina | round_of_16 | 0.786 | 20.304071246819337 | 0.556907336726039 | 0.14694656488549618 | 0.08078880407124682 |
| baseline_v2 | Argentina | quarter_final | 0.619 | 16.491922455573505 | 0.647263731825525 | 0.3392568659127625 | 0.033925686591276254 |
| baseline_v2 | Argentina | semi_final | 0.421 | 12.805225653206652 | 0.7369853523357086 | 0.4691211401425178 | 0.0332541567695962 |
| baseline_v2 | Argentina | final | 0.2955 | 11.781725888324873 | 0.7582839819514947 | 0.45685279187817257 | 0.01015228426395939 |
| baseline_v2 | Morocco | round_of_32 | 0.9605 | 17.341488807912544 | 0.6403999652958529 | 0.3581467985424258 | 0.2670484122852681 |
| baseline_v2 | Morocco | round_of_16 | 0.7215 | 9.990297990297991 | 0.8057360244860245 | 0.6396396396396397 | 0.07276507276507277 |
| baseline_v2 | Morocco | quarter_final | 0.4595 | 13.80739934711643 | 0.715598929996373 | 0.5353645266594124 | 0.056583242655059846 |
| baseline_v2 | Morocco | semi_final | 0.3265 | 12.335375191424196 | 0.7393600051046453 | 0.4655436447166922 | 0.010719754977029096 |
| baseline_v2 | Morocco | final | 0.2135 | 10.822014051522249 | 0.7788348946135831 | 0.6206088992974239 | 0.01873536299765808 |
| baseline_v2 | Iran | round_of_32 | 0.864 | 22.650462962962962 | 0.5044548128858024 | 0.037037037037037035 | 0.13136574074074073 |
| baseline_v2 | Iran | round_of_16 | 0.623 | 16.620385232744784 | 0.6462262573568754 | 0.40529695024077045 | 0.09470304975922954 |
| baseline_v2 | Iran | quarter_final | 0.3735 | 10.733601070950469 | 0.7786005131637661 | 0.6024096385542169 | 0.030789825970548863 |
| baseline_v2 | Iran | semi_final | 0.1845 | 12.777777777777779 | 0.7382000903342367 | 0.4281842818428184 | 0.032520325203252036 |
| baseline_v2 | Iran | final | 0.1045 | 10.947368421052632 | 0.7765151515151516 | 0.5119617224880383 | 0.004784688995215311 |
| baseline_v2 | Belgium | round_of_32 | 0.9315 | 23.579710144927535 | 0.48437779567006617 | 0.03274288781535158 | 0.1615673644659152 |
| baseline_v2 | Belgium | round_of_16 | 0.7355 | 18.114887831407206 | 0.6111984477679583 | 0.3344663494221618 | 0.10401087695445276 |
| baseline_v2 | Belgium | quarter_final | 0.515 | 10.013592233009708 | 0.7950748381877022 | 0.6427184466019418 | 0.03398058252427184 |
| baseline_v2 | Belgium | semi_final | 0.2945 | 12.392190152801358 | 0.748231465761177 | 0.4431239388794567 | 0.03395585738539898 |
| baseline_v2 | Belgium | final | 0.177 | 10.451977401129943 | 0.7894008945386063 | 0.5847457627118644 | 0.0 |
| baseline_v2 | Portugal | round_of_32 | 0.941 | 21.10201912858661 | 0.5435540648246546 | 0.20988310308182784 | 0.21094580233793836 |
| baseline_v2 | Portugal | round_of_16 | 0.746 | 18.888739946380696 | 0.5886813002680965 | 0.17493297587131368 | 0.048927613941018765 |
| baseline_v2 | Portugal | quarter_final | 0.469 | 13.939232409381663 | 0.7028251599147122 | 0.40085287846481876 | 0.02771855010660981 |
| baseline_v2 | Portugal | semi_final | 0.277 | 13.090252707581227 | 0.7296179302045728 | 0.4963898916967509 | 0.04512635379061372 |
| baseline_v2 | Portugal | final | 0.1665 | 10.711711711711711 | 0.7832520020020018 | 0.4954954954954955 | 0.012012012012012012 |
| baseline_v2 | Spain | round_of_32 | 0.9855 | 17.486555048198884 | 0.6195987654320987 | 0.3023845763571791 | 0.0050735667174023336 |
| baseline_v2 | Spain | round_of_16 | 0.6005 | 15.845961698584514 | 0.6636743685817375 | 0.4687760199833472 | 0.12239800166527894 |
| baseline_v2 | Spain | quarter_final | 0.427 | 19.52341920374707 | 0.5744047619047619 | 0.1053864168618267 | 0.03629976580796253 |
| baseline_v2 | Spain | semi_final | 0.269 | 11.553903345724907 | 0.7686260842627014 | 0.44423791821561337 | 0.022304832713754646 |
| baseline_v2 | Spain | final | 0.1445 | 9.906574394463668 | 0.8010741061130335 | 0.6401384083044983 | 0.010380622837370242 |
| baseline_v2 | Brazil | round_of_32 | 0.943 | 16.160127253446447 | 0.6682518115942028 | 0.35683987274655354 | 0.20890774125132555 |
| baseline_v2 | Brazil | round_of_16 | 0.633 | 13.913112164296999 | 0.7185278436018957 | 0.1500789889415482 | 0.0750394944707741 |
| baseline_v2 | Brazil | quarter_final | 0.3455 | 14.918958031837915 | 0.6901983839845635 | 0.447178002894356 | 0.07091172214182344 |
| baseline_v2 | Brazil | semi_final | 0.2145 | 12.447552447552448 | 0.7376408313908315 | 0.4731934731934732 | 0.006993006993006993 |
| baseline_v2 | Brazil | final | 0.125 | 11.424 | 0.7646666666666667 | 0.548 | 0.016 |
| baseline_v2 | France | round_of_32 | 0.8805 | 22.149346961953434 | 0.5228977380276358 | 0.29642248722316866 | 0.2720045428733674 |
| baseline_v2 | France | round_of_16 | 0.596 | 20.041107382550337 | 0.5694124021252795 | 0.3028523489932886 | 0.1115771812080537 |
| baseline_v2 | France | quarter_final | 0.3805 | 12.161629434954008 | 0.7535589137100307 | 0.43889618922470436 | 0.04336399474375821 |
| baseline_v2 | France | semi_final | 0.1955 | 11.861892583120204 | 0.7522644927536231 | 0.4936061381074169 | 0.01278772378516624 |
| baseline_v2 | France | final | 0.091 | 11.06043956043956 | 0.7746680402930404 | 0.45054945054945056 | 0.0 |
| baseline_v2 | Germany | round_of_32 | 0.947 | 20.48468848996832 | 0.5574126627947905 | 0.1457233368532207 | 0.19535374868004224 |
| baseline_v2 | Germany | round_of_16 | 0.6475 | 16.36833976833977 | 0.6529681467181467 | 0.3250965250965251 | 0.13822393822393822 |
| baseline_v2 | Germany | quarter_final | 0.404 | 12.486386138613861 | 0.7472669141914191 | 0.400990099009901 | 0.055693069306930694 |
| baseline_v2 | Germany | semi_final | 0.1935 | 11.718346253229974 | 0.755356373815676 | 0.5167958656330749 | 0.0103359173126615 |
| baseline_v2 | Germany | final | 0.101 | 10.5 | 0.7860973597359737 | 0.5247524752475248 | 0.0049504950495049506 |
| baseline_v2 | England | round_of_32 | 0.9665 | 19.005690636316608 | 0.5933081134678394 | 0.42162441800310396 | 0.23745473357475427 |
| baseline_v2 | England | round_of_16 | 0.653 | 19.99540581929556 | 0.569343415007657 | 0.26875957120980093 | 0.17457886676875958 |
| baseline_v2 | England | quarter_final | 0.416 | 18.115384615384617 | 0.6111278044871795 | 0.25 | 0.06971153846153846 |
| baseline_v2 | England | semi_final | 0.253 | 11.721343873517787 | 0.7578433794466403 | 0.5296442687747036 | 0.011857707509881422 |
| baseline_v2 | England | final | 0.111 | 10.265765765765765 | 0.7929335585585585 | 0.509009009009009 | 0.0 |

### Full-Path Difficulty
| model_variant | team | avg_path_difficulty_when_qualified | avg_path_difficulty_when_champion | avg_top_10_opponents_when_champion | avoided_top_10_until_final_rate | first_top_10_round_mode |
| --- | --- | --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | 0.6263930891577061 | 0.5750880281690142 | 1.2746478873239437 | 0.527 | R32 |
| baseline_v1 | Belgium | 0.5697598677163668 | 0.6188586956521739 | 1.565217391304348 | 0.64 | R16 |
| baseline_v1 | Brazil | 0.6270745670203683 | 0.6312499999999999 | 1.5724637681159421 | 0.576 | R32 |
| baseline_v1 | England | 0.6024406751336899 | 0.5877796420581657 | 1.4697986577181208 | 0.4275 | R32 |
| baseline_v1 | France | 0.5538051780446692 | 0.5866898148148147 | 1.4027777777777777 | 0.587 | R32 |
| baseline_v1 | Germany | 0.5911543415701682 | 0.5984797297297297 | 1.3513513513513513 | 0.686 | R32 |
| baseline_v1 | Iran | 0.561579754601227 | 0.6107683982683982 | 1.5 | 0.6165 | R16 |
| baseline_v1 | Morocco | 0.6497074313581606 | 0.6356172014260248 | 1.9037433155080214 | 0.4105 | R32 |
| baseline_v1 | Portugal | 0.5902025988460083 | 0.5917853375527427 | 1.2911392405063291 | 0.576 | R32 |
| baseline_v1 | Spain | 0.6301271117608837 | 0.5975603070175438 | 1.480263157894737 | 0.4545 | R32 |
| baseline_v2 | Argentina | 0.6411015374942844 | 0.6349134199134199 | 1.5506493506493506 | 0.3815 | R32 |
| baseline_v2 | Belgium | 0.6074232495377826 | 0.6596517713365541 | 1.8647342995169083 | 0.429 | QF |
| baseline_v2 | Brazil | 0.7049697331212442 | 0.6993428411633109 | 1.8859060402684564 | 0.467 | R32 |
| baseline_v2 | England | 0.6227096446226361 | 0.6296176975945017 | 1.7216494845360826 | 0.3675 | R32 |
| baseline_v2 | France | 0.5976813403053821 | 0.6369369369369369 | 1.6891891891891893 | 0.4555 | R32 |
| baseline_v2 | Germany | 0.6399689626598616 | 0.6558379120879121 | 1.7032967032967032 | 0.507 | R16 |
| baseline_v2 | Iran | 0.6084817266268003 | 0.6630451713395638 | 1.8504672897196262 | 0.5185 | R16 |
| baseline_v2 | Morocco | 0.7241737882468622 | 0.7145354406130268 | 2.4482758620689653 | 0.254 | R32 |
| baseline_v2 | Portugal | 0.6237468082123038 | 0.6419986263736264 | 1.565934065934066 | 0.467 | R32 |
| baseline_v2 | Spain | 0.6676341676531935 | 0.6622240618101546 | 1.7748344370860927 | 0.386 | R32 |

### Notable Pair Comparison
| comparison | model_variant | team | qualification_rate | final_rate | champion_rate | average_path_difficulty | top_10_exposure_before_final_rate | most_common_r32 | most_common_r16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Argentina vs Brazil | baseline_v2 | Argentina | 0.972 | 0.2955 | 0.1925 | 0.6411015374942844 | 0.6185 | Spain | Canada |
| Argentina vs Brazil | baseline_v2 | Brazil | 0.943 | 0.125 | 0.0745 | 0.7049697331212442 | 0.5329999999999999 | Japan | Morocco |
| Morocco vs France | baseline_v2 | Morocco | 0.9605 | 0.2135 | 0.1305 | 0.7241737882468622 | 0.746 | Japan | Brazil |
| Morocco vs France | baseline_v2 | France | 0.8805 | 0.091 | 0.037 | 0.5976813403053821 | 0.5445 | Ivory Coast | Germany |
| Iran vs Germany | baseline_v2 | Iran | 0.864 | 0.1045 | 0.0535 | 0.6084817266268003 | 0.48150000000000004 | Australia | Portugal |
| Iran vs Germany | baseline_v2 | Germany | 0.947 | 0.101 | 0.0455 | 0.6399689626598616 | 0.493 | Haiti | France |
| Belgium vs England | baseline_v2 | Belgium | 0.9315 | 0.177 | 0.1035 | 0.6074232495377826 | 0.571 | Australia | Portugal |
| Belgium vs England | baseline_v2 | England | 0.9665 | 0.111 | 0.0485 | 0.6227096446226361 | 0.6325000000000001 | Colombia | Spain |
| Portugal vs Spain | baseline_v2 | Portugal | 0.941 | 0.1665 | 0.091 | 0.6237468082123038 | 0.5329999999999999 | Croatia | Belgium |
| Portugal vs Spain | baseline_v2 | Spain | 0.9855 | 0.1445 | 0.0755 | 0.6676341676531935 | 0.614 | Algeria | Colombia |


## Elite Exposure
| model_variant | team | round | reached_round_count | top_5_opponent_rate | top_10_opponent_rate | top_16_opponent_rate | bottom_16_opponent_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | final | 269 | 0.20446096654275092 | 0.3345724907063197 | 0.5278810408921933 | 0.05947955390334572 |
| baseline_v1 | Argentina | quarter_final | 769 | 0.053315994798439535 | 0.22886866059817945 | 0.32249674902470743 | 0.10013003901170352 |
| baseline_v1 | Argentina | round_of_16 | 1141 | 0.07011393514460999 | 0.16739702015775634 | 0.3023663453111306 | 0.18054338299737072 |
| baseline_v1 | Argentina | round_of_32 | 1736 | 0.3554147465437788 | 0.3577188940092166 | 0.6088709677419355 | 0.3029953917050691 |
| baseline_v1 | Argentina | semi_final | 463 | 0.2526997840172786 | 0.3779697624190065 | 0.6479481641468683 | 0.11231101511879049 |
| baseline_v1 | Belgium | final | 225 | 0.28888888888888886 | 0.41333333333333333 | 0.5688888888888889 | 0.06666666666666667 |
| baseline_v1 | Belgium | quarter_final | 681 | 0.37591776798825255 | 0.4977973568281938 | 0.6020558002936858 | 0.08223201174743025 |
| baseline_v1 | Belgium | round_of_16 | 1081 | 0.11285846438482887 | 0.31174838112858466 | 0.4477335800185014 | 0.12858464384828863 |
| baseline_v1 | Belgium | round_of_32 | 1556 | 0.04177377892030849 | 0.04627249357326478 | 0.3129820051413882 | 0.16902313624678664 |
| baseline_v1 | Belgium | semi_final | 381 | 0.30183727034120733 | 0.4041994750656168 | 0.6771653543307087 | 0.09711286089238845 |
| baseline_v1 | Brazil | final | 237 | 0.3037974683544304 | 0.41350210970464135 | 0.5274261603375527 | 0.08016877637130802 |
| baseline_v1 | Brazil | quarter_final | 642 | 0.11682242990654206 | 0.29439252336448596 | 0.5295950155763239 | 0.17289719626168223 |
| baseline_v1 | Brazil | round_of_16 | 1135 | 0.05110132158590308 | 0.1682819383259912 | 0.7638766519823789 | 0.173568281938326 |
| baseline_v1 | Brazil | round_of_32 | 1822 | 0.0 | 0.27661909989023054 | 0.6114160263446762 | 0.33150384193194293 |
| baseline_v1 | Brazil | semi_final | 414 | 0.30193236714975846 | 0.39855072463768115 | 0.46618357487922707 | 0.050724637681159424 |
| baseline_v1 | England | final | 283 | 0.24028268551236748 | 0.38162544169611307 | 0.6007067137809188 | 0.04946996466431095 |
| baseline_v1 | England | quarter_final | 779 | 0.10783055198973042 | 0.18741976893453144 | 0.3722721437740693 | 0.14634146341463414 |
| baseline_v1 | England | round_of_16 | 1210 | 0.19008264462809918 | 0.25206611570247933 | 0.41818181818181815 | 0.23140495867768596 |
| baseline_v1 | England | round_of_32 | 1870 | 0.041176470588235294 | 0.45080213903743316 | 0.4983957219251337 | 0.22941176470588234 |
| baseline_v1 | England | semi_final | 504 | 0.2123015873015873 | 0.3253968253968254 | 0.4583333333333333 | 0.061507936507936505 |
| baseline_v1 | France | final | 139 | 0.3237410071942446 | 0.4028776978417266 | 0.5611510791366906 | 0.10071942446043165 |
| baseline_v1 | France | quarter_final | 580 | 0.2655172413793103 | 0.38448275862068965 | 0.7155172413793104 | 0.10689655172413794 |
| baseline_v1 | France | round_of_16 | 938 | 0.03731343283582089 | 0.17590618336886993 | 0.3582089552238806 | 0.21641791044776118 |
| baseline_v1 | France | round_of_32 | 1582 | 0.04424778761061947 | 0.32616940581542353 | 0.4443742098609355 | 0.29329962073324906 |
| baseline_v1 | France | semi_final | 288 | 0.21180555555555555 | 0.3298611111111111 | 0.4097222222222222 | 0.034722222222222224 |
| baseline_v1 | Germany | final | 95 | 0.23157894736842105 | 0.30526315789473685 | 0.5052631578947369 | 0.042105263157894736 |
| baseline_v1 | Germany | quarter_final | 453 | 0.27593818984547464 | 0.36644591611479027 | 0.6865342163355408 | 0.15011037527593818 |
| baseline_v1 | Germany | round_of_16 | 878 | 0.18223234624145787 | 0.23690205011389523 | 0.44874715261959 | 0.21753986332574032 |
| baseline_v1 | Germany | round_of_32 | 1612 | 0.15074441687344914 | 0.17493796526054592 | 0.39950372208436724 | 0.20471464019851116 |
| baseline_v1 | Germany | semi_final | 200 | 0.29 | 0.395 | 0.485 | 0.055 |
| baseline_v1 | Iran | final | 271 | 0.26199261992619927 | 0.4132841328413284 | 0.6383763837638377 | 0.04428044280442804 |
| baseline_v1 | Iran | quarter_final | 756 | 0.3558201058201058 | 0.4695767195767196 | 0.5661375661375662 | 0.0992063492063492 |
| baseline_v1 | Iran | round_of_16 | 1150 | 0.10782608695652174 | 0.3060869565217391 | 0.44608695652173913 | 0.1356521739130435 |
| baseline_v1 | Iran | round_of_32 | 1630 | 0.03680981595092025 | 0.041104294478527606 | 0.2846625766871166 | 0.16809815950920245 |
| baseline_v1 | Iran | semi_final | 445 | 0.30786516853932583 | 0.41123595505617977 | 0.6651685393258427 | 0.10337078651685393 |
| baseline_v1 | Morocco | final | 300 | 0.29 | 0.44 | 0.5166666666666667 | 0.08 |
| baseline_v1 | Morocco | quarter_final | 732 | 0.20765027322404372 | 0.366120218579235 | 0.5204918032786885 | 0.15300546448087432 |
| baseline_v1 | Morocco | round_of_16 | 1193 | 0.41408214585079633 | 0.5146689019279128 | 0.7443419949706622 | 0.1944677284157586 |
| baseline_v1 | Morocco | round_of_32 | 1817 | 0.000550357732526142 | 0.3175564116675839 | 0.6224545954870666 | 0.3247110621904238 |
| baseline_v1 | Morocco | semi_final | 488 | 0.2848360655737705 | 0.38729508196721313 | 0.4692622950819672 | 0.06762295081967214 |
| baseline_v1 | Portugal | final | 259 | 0.3281853281853282 | 0.3783783783783784 | 0.5984555984555985 | 0.03861003861003861 |
| baseline_v1 | Portugal | quarter_final | 714 | 0.19747899159663865 | 0.22128851540616246 | 0.33753501400560226 | 0.08683473389355742 |
| baseline_v1 | Portugal | round_of_16 | 1208 | 0.17549668874172186 | 0.18460264900662252 | 0.26655629139072845 | 0.10347682119205298 |
| baseline_v1 | Portugal | round_of_32 | 1762 | 0.2395005675368899 | 0.27128263337116915 | 0.5431328036322361 | 0.24120317820658344 |
| baseline_v1 | Portugal | semi_final | 432 | 0.25462962962962965 | 0.33564814814814814 | 0.5879629629629629 | 0.1388888888888889 |
| baseline_v1 | Spain | final | 261 | 0.24521072796934865 | 0.39846743295019155 | 0.5478927203065134 | 0.07662835249042145 |
| baseline_v1 | Spain | quarter_final | 737 | 0.04341926729986431 | 0.11397557666214382 | 0.2225237449118046 | 0.09362279511533243 |
| baseline_v1 | Spain | round_of_16 | 1142 | 0.14973730297723292 | 0.3922942206654991 | 0.5359019264448336 | 0.159369527145359 |
| baseline_v1 | Spain | round_of_32 | 1881 | 0.3242955874534822 | 0.3242955874534822 | 0.3391812865497076 | 0.01648059542796385 |
| baseline_v1 | Spain | semi_final | 456 | 0.25 | 0.3684210526315789 | 0.6951754385964912 | 0.1118421052631579 |
| baseline_v2 | Argentina | final | 591 | 0.3299492385786802 | 0.45685279187817257 | 0.6937394247038917 | 0.01015228426395939 |
| baseline_v2 | Argentina | quarter_final | 1238 | 0.04765751211631664 | 0.3392568659127625 | 0.40387722132471726 | 0.033925686591276254 |
| baseline_v2 | Argentina | round_of_16 | 1572 | 0.04198473282442748 | 0.14694656488549618 | 0.3422391857506361 | 0.08078880407124682 |
| baseline_v2 | Argentina | round_of_32 | 1944 | 0.3101851851851852 | 0.3117283950617284 | 0.602366255144033 | 0.3559670781893004 |
| baseline_v2 | Argentina | semi_final | 842 | 0.3171021377672209 | 0.4691211401425178 | 0.7470308788598575 | 0.0332541567695962 |
| baseline_v2 | Belgium | final | 354 | 0.3983050847457627 | 0.5847457627118644 | 0.751412429378531 | 0.0 |
| baseline_v2 | Belgium | quarter_final | 1030 | 0.5213592233009708 | 0.6427184466019418 | 0.7252427184466019 | 0.03398058252427184 |
| baseline_v2 | Belgium | round_of_16 | 1471 | 0.08837525492861999 | 0.3344663494221618 | 0.5023793337865398 | 0.10401087695445276 |
| baseline_v2 | Belgium | round_of_32 | 1863 | 0.029522275899087493 | 0.03274288781535158 | 0.3027375201288245 | 0.1615673644659152 |
| baseline_v2 | Belgium | semi_final | 589 | 0.31239388794567063 | 0.4431239388794567 | 0.797962648556876 | 0.03395585738539898 |
| baseline_v2 | Brazil | final | 250 | 0.376 | 0.548 | 0.66 | 0.016 |
| baseline_v2 | Brazil | quarter_final | 691 | 0.16931982633863965 | 0.447178002894356 | 0.6671490593342981 | 0.07091172214182344 |
| baseline_v2 | Brazil | round_of_16 | 1266 | 0.04660347551342812 | 0.1500789889415482 | 0.8878357030015798 | 0.0750394944707741 |
| baseline_v2 | Brazil | round_of_32 | 1886 | 0.0 | 0.35683987274655354 | 0.7470837751855779 | 0.20890774125132555 |
| baseline_v2 | Brazil | semi_final | 429 | 0.3706293706293706 | 0.4731934731934732 | 0.5291375291375291 | 0.006993006993006993 |
| baseline_v2 | England | final | 222 | 0.38288288288288286 | 0.509009009009009 | 0.7252252252252253 | 0.0 |
| baseline_v2 | England | quarter_final | 832 | 0.14302884615384615 | 0.25 | 0.4543269230769231 | 0.06971153846153846 |
| baseline_v2 | England | round_of_16 | 1306 | 0.20367534456355282 | 0.26875957120980093 | 0.46171516079632463 | 0.17457886676875958 |
| baseline_v2 | England | round_of_32 | 1933 | 0.03673047077082255 | 0.42162441800310396 | 0.47594412829798244 | 0.23745473357475427 |
| baseline_v2 | England | semi_final | 506 | 0.31225296442687744 | 0.5296442687747036 | 0.6521739130434783 | 0.011857707509881422 |
| baseline_v2 | France | final | 182 | 0.31868131868131866 | 0.45054945054945056 | 0.7032967032967034 | 0.0 |
| baseline_v2 | France | quarter_final | 761 | 0.32457293035479634 | 0.43889618922470436 | 0.823915900131406 | 0.04336399474375821 |
| baseline_v2 | France | round_of_16 | 1192 | 0.03523489932885906 | 0.3028523489932886 | 0.4890939597315436 | 0.1115771812080537 |
| baseline_v2 | France | round_of_32 | 1761 | 0.03520726859738785 | 0.29642248722316866 | 0.40999432140829073 | 0.2720045428733674 |
| baseline_v2 | France | semi_final | 391 | 0.35294117647058826 | 0.4936061381074169 | 0.5754475703324808 | 0.01278772378516624 |
| baseline_v2 | Germany | final | 202 | 0.37623762376237624 | 0.5247524752475248 | 0.7128712871287128 | 0.0049504950495049506 |
| baseline_v2 | Germany | quarter_final | 808 | 0.32054455445544555 | 0.400990099009901 | 0.8366336633663366 | 0.055693069306930694 |
| baseline_v2 | Germany | round_of_16 | 1295 | 0.27335907335907333 | 0.3250965250965251 | 0.5459459459459459 | 0.13822393822393822 |
| baseline_v2 | Germany | round_of_32 | 1894 | 0.1246040126715945 | 0.1457233368532207 | 0.4028511087645195 | 0.19535374868004224 |
| baseline_v2 | Germany | semi_final | 387 | 0.3669250645994832 | 0.5167958656330749 | 0.5839793281653747 | 0.0103359173126615 |
| baseline_v2 | Iran | final | 209 | 0.37799043062200954 | 0.5119617224880383 | 0.69377990430622 | 0.004784688995215311 |
| baseline_v2 | Iran | quarter_final | 747 | 0.4779116465863454 | 0.6024096385542169 | 0.6974564926372155 | 0.030789825970548863 |
| baseline_v2 | Iran | round_of_16 | 1246 | 0.1332263242375602 | 0.40529695024077045 | 0.5425361155698234 | 0.09470304975922954 |
| baseline_v2 | Iran | round_of_32 | 1728 | 0.03587962962962963 | 0.037037037037037035 | 0.32233796296296297 | 0.13136574074074073 |
| baseline_v2 | Iran | semi_final | 369 | 0.3170731707317073 | 0.4281842818428184 | 0.7560975609756098 | 0.032520325203252036 |
| baseline_v2 | Morocco | final | 427 | 0.4098360655737705 | 0.6206088992974239 | 0.6885245901639344 | 0.01873536299765808 |
| baseline_v2 | Morocco | quarter_final | 919 | 0.23612622415669204 | 0.5353645266594124 | 0.6866158868335147 | 0.056583242655059846 |
| baseline_v2 | Morocco | round_of_16 | 1443 | 0.507969507969508 | 0.6396396396396397 | 0.887040887040887 | 0.07276507276507277 |
| baseline_v2 | Morocco | round_of_32 | 1921 | 0.0005205622071837585 | 0.3581467985424258 | 0.6944299843831337 | 0.2670484122852681 |
| baseline_v2 | Morocco | semi_final | 653 | 0.38591117917304746 | 0.4655436447166922 | 0.5084226646248086 | 0.010719754977029096 |
| baseline_v2 | Portugal | final | 333 | 0.3933933933933934 | 0.4954954954954955 | 0.7567567567567568 | 0.012012012012012012 |
| baseline_v2 | Portugal | quarter_final | 938 | 0.38912579957356075 | 0.40085287846481876 | 0.5042643923240938 | 0.02771855010660981 |
| baseline_v2 | Portugal | round_of_16 | 1492 | 0.1695710455764075 | 0.17493297587131368 | 0.2640750670241287 | 0.048927613941018765 |
| baseline_v2 | Portugal | round_of_32 | 1882 | 0.17800212539851223 | 0.20988310308182784 | 0.49415515409139216 | 0.21094580233793836 |
| baseline_v2 | Portugal | semi_final | 554 | 0.3555956678700361 | 0.4963898916967509 | 0.7166064981949458 | 0.04512635379061372 |
| baseline_v2 | Spain | final | 289 | 0.41522491349480967 | 0.6401384083044983 | 0.7577854671280276 | 0.010380622837370242 |
| baseline_v2 | Spain | quarter_final | 854 | 0.03747072599531616 | 0.1053864168618267 | 0.21428571428571427 | 0.03629976580796253 |
| baseline_v2 | Spain | round_of_16 | 1201 | 0.15570358034970858 | 0.4687760199833472 | 0.6294754371357202 | 0.12239800166527894 |
| baseline_v2 | Spain | round_of_32 | 1971 | 0.3023845763571791 | 0.3023845763571791 | 0.3135464231354642 | 0.0050735667174023336 |
| baseline_v2 | Spain | semi_final | 538 | 0.29739776951672864 | 0.44423791821561337 | 0.8513011152416357 | 0.022304832713754646 |


## Model Variant Comparison
Both baseline_v1 and baseline_v2 are present in traces.
| team | metric | baseline_v1 | baseline_v2 | delta_v2_minus_v1 | relative_delta_v2_vs_v1 |
| --- | --- | --- | --- | --- | --- |
| Argentina | champion_rate | 0.071 | 0.1925 | 0.12150000000000001 | 1.7112676056338032 |
| Argentina | final_rate | 0.1345 | 0.2955 | 0.16099999999999998 | 1.1970260223048326 |
| Argentina | semi_final_rate | 0.2315 | 0.421 | 0.18949999999999997 | 0.8185745140388767 |
| Argentina | qualification_rate | 0.868 | 0.972 | 0.10399999999999998 | 0.11981566820276496 |
| Argentina | avg_path_difficulty_when_qualified | 0.6263930891577061 | 0.6411015374942844 | 0.014708448336578361 | 0.023481179136820324 |
| Argentina | avg_path_difficulty_when_champion | 0.5750880281690142 | 0.6349134199134199 | 0.05982539174440571 | 0.10402823361647769 |
| Argentina | avoided_top_10_until_final_rate | 0.527 | 0.3815 | -0.14550000000000002 | -0.2760910815939279 |
| Belgium | champion_rate | 0.0575 | 0.1035 | 0.04599999999999999 | 0.7999999999999998 |
| Belgium | final_rate | 0.1125 | 0.177 | 0.06449999999999999 | 0.5733333333333333 |
| Belgium | semi_final_rate | 0.1905 | 0.2945 | 0.10399999999999998 | 0.5459317585301836 |
| Belgium | qualification_rate | 0.778 | 0.9315 | 0.15349999999999997 | 0.19730077120822617 |
| Belgium | avg_path_difficulty_when_qualified | 0.5697598677163668 | 0.6074232495377826 | 0.03766338182141582 | 0.06610395704487403 |
| Belgium | avg_path_difficulty_when_champion | 0.6188586956521739 | 0.6596517713365541 | 0.040793075684380176 | 0.06591662357008828 |
| Belgium | avoided_top_10_until_final_rate | 0.64 | 0.429 | -0.21100000000000002 | -0.3296875 |
| Brazil | champion_rate | 0.069 | 0.0745 | 0.005499999999999991 | 0.0797101449275361 |
| Brazil | final_rate | 0.1185 | 0.125 | 0.006500000000000006 | 0.05485232067510554 |
| Brazil | semi_final_rate | 0.207 | 0.2145 | 0.007500000000000007 | 0.03623188405797105 |
| Brazil | qualification_rate | 0.911 | 0.943 | 0.03199999999999992 | 0.03512623490669585 |
| Brazil | avg_path_difficulty_when_qualified | 0.6270745670203683 | 0.7049697331212442 | 0.07789516610087588 | 0.12421994161078091 |
| Brazil | avg_path_difficulty_when_champion | 0.6312499999999999 | 0.6993428411633109 | 0.06809284116331105 | 0.10786984738742346 |
| Brazil | avoided_top_10_until_final_rate | 0.576 | 0.467 | -0.10899999999999993 | -0.189236111111111 |
| England | champion_rate | 0.0745 | 0.0485 | -0.025999999999999995 | -0.34899328859060397 |
| England | final_rate | 0.1415 | 0.111 | -0.030499999999999985 | -0.21554770318021194 |
| England | semi_final_rate | 0.252 | 0.253 | 0.0010000000000000009 | 0.0039682539682539715 |
| England | qualification_rate | 0.935 | 0.9665 | 0.03149999999999997 | 0.03368983957219248 |
| England | avg_path_difficulty_when_qualified | 0.6024406751336899 | 0.6227096446226361 | 0.020268969488946187 | 0.03364475594953515 |
| England | avg_path_difficulty_when_champion | 0.5877796420581657 | 0.6296176975945017 | 0.041838055536336016 | 0.0711798309139053 |
| England | avoided_top_10_until_final_rate | 0.4275 | 0.3675 | -0.06 | -0.14035087719298245 |
| France | champion_rate | 0.036 | 0.037 | 0.0010000000000000009 | 0.027777777777777804 |
| France | final_rate | 0.0695 | 0.091 | 0.02149999999999999 | 0.30935251798561136 |
| France | semi_final_rate | 0.144 | 0.1955 | 0.05150000000000002 | 0.35763888888888906 |
| France | qualification_rate | 0.791 | 0.8805 | 0.08949999999999991 | 0.11314791403286967 |
| France | avg_path_difficulty_when_qualified | 0.5538051780446692 | 0.5976813403053821 | 0.04387616226071289 | 0.07922671004201752 |
| France | avg_path_difficulty_when_champion | 0.5866898148148147 | 0.6369369369369369 | 0.05024712212212212 | 0.08564512431152796 |
| France | avoided_top_10_until_final_rate | 0.587 | 0.4555 | -0.13149999999999995 | -0.22402044293015325 |
| Germany | champion_rate | 0.0185 | 0.0455 | 0.027 | 1.4594594594594594 |
| Germany | final_rate | 0.0475 | 0.101 | 0.053500000000000006 | 1.1263157894736844 |
| Germany | semi_final_rate | 0.1 | 0.1935 | 0.0935 | 0.9349999999999999 |
| Germany | qualification_rate | 0.806 | 0.947 | 0.1409999999999999 | 0.17493796526054578 |
| Germany | avg_path_difficulty_when_qualified | 0.5911543415701682 | 0.6399689626598616 | 0.048814621089693366 | 0.08257508683779026 |
| Germany | avg_path_difficulty_when_champion | 0.5984797297297297 | 0.6558379120879121 | 0.05735818235818235 | 0.09583980794819066 |
| Germany | avoided_top_10_until_final_rate | 0.686 | 0.507 | -0.17900000000000005 | -0.26093294460641403 |
| Iran | champion_rate | 0.077 | 0.0535 | -0.0235 | -0.3051948051948052 |
| Iran | final_rate | 0.1355 | 0.1045 | -0.031000000000000014 | -0.22878228782287832 |
| Iran | semi_final_rate | 0.2225 | 0.1845 | -0.038000000000000006 | -0.17078651685393262 |
| Iran | qualification_rate | 0.815 | 0.864 | 0.049000000000000044 | 0.06012269938650312 |
| Iran | avg_path_difficulty_when_qualified | 0.561579754601227 | 0.6084817266268003 | 0.046901972025573335 | 0.08351791823207377 |
| Iran | avg_path_difficulty_when_champion | 0.6107683982683982 | 0.6630451713395638 | 0.052276773071165517 | 0.08559181061000609 |
| Iran | avoided_top_10_until_final_rate | 0.6165 | 0.5185 | -0.09800000000000009 | -0.15896188158961894 |
| Morocco | champion_rate | 0.0935 | 0.1305 | 0.037000000000000005 | 0.3957219251336899 |
| Morocco | final_rate | 0.15 | 0.2135 | 0.0635 | 0.42333333333333334 |
| Morocco | semi_final_rate | 0.244 | 0.3265 | 0.08250000000000002 | 0.3381147540983607 |
| Morocco | qualification_rate | 0.9085 | 0.9605 | 0.052000000000000046 | 0.05723720418271882 |
| Morocco | avg_path_difficulty_when_qualified | 0.6497074313581606 | 0.7241737882468622 | 0.07446635688870162 | 0.11461521493302879 |
| Morocco | avg_path_difficulty_when_champion | 0.6356172014260248 | 0.7145354406130268 | 0.07891823918700192 | 0.12416001173339339 |
| Morocco | avoided_top_10_until_final_rate | 0.4105 | 0.254 | -0.15649999999999997 | -0.38124238733252125 |
| Portugal | champion_rate | 0.079 | 0.091 | 0.011999999999999997 | 0.15189873417721514 |
| Portugal | final_rate | 0.1295 | 0.1665 | 0.037000000000000005 | 0.28571428571428575 |
| Portugal | semi_final_rate | 0.216 | 0.277 | 0.061000000000000026 | 0.28240740740740755 |
| Portugal | qualification_rate | 0.881 | 0.941 | 0.05999999999999994 | 0.06810442678774113 |
| Portugal | avg_path_difficulty_when_qualified | 0.5902025988460083 | 0.6237468082123038 | 0.03354420936629543 | 0.05683507567042679 |
| Portugal | avg_path_difficulty_when_champion | 0.5917853375527427 | 0.6419986263736264 | 0.05021328882088372 | 0.08485051189090753 |
| Portugal | avoided_top_10_until_final_rate | 0.576 | 0.467 | -0.10899999999999993 | -0.189236111111111 |
| Spain | champion_rate | 0.076 | 0.0755 | -0.0005000000000000004 | -0.006578947368421058 |
| Spain | final_rate | 0.1305 | 0.1445 | 0.013999999999999985 | 0.10727969348658992 |
| Spain | semi_final_rate | 0.228 | 0.269 | 0.04100000000000001 | 0.1798245614035088 |
| Spain | qualification_rate | 0.9405 | 0.9855 | 0.04500000000000004 | 0.04784688995215315 |
| Spain | avg_path_difficulty_when_qualified | 0.6301271117608837 | 0.6676341676531935 | 0.03750705589230985 | 0.05952299971270363 |
| Spain | avg_path_difficulty_when_champion | 0.5975603070175438 | 0.6622240618101546 | 0.06466375479261077 | 0.10821293521879174 |
| Spain | avoided_top_10_until_final_rate | 0.4545 | 0.386 | -0.0685 | -0.15071507150715072 |
| Argentina | top_10_pre_final_exposure_rate | 0.473 | 0.6185 | 0.14550000000000007 | 0.30761099365750544 |
| Belgium | top_10_pre_final_exposure_rate | 0.36 | 0.571 | 0.21099999999999997 | 0.586111111111111 |
| Brazil | top_10_pre_final_exposure_rate | 0.42400000000000004 | 0.5329999999999999 | 0.10899999999999987 | 0.2570754716981129 |
| England | top_10_pre_final_exposure_rate | 0.5725 | 0.6325000000000001 | 0.06000000000000005 | 0.10480349344978175 |
| France | top_10_pre_final_exposure_rate | 0.41300000000000003 | 0.5445 | 0.13149999999999995 | 0.3184019370460047 |
| Germany | top_10_pre_final_exposure_rate | 0.31399999999999995 | 0.493 | 0.17900000000000005 | 0.5700636942675161 |
| Iran | top_10_pre_final_exposure_rate | 0.38349999999999995 | 0.48150000000000004 | 0.09800000000000009 | 0.25554106910039137 |
| Morocco | top_10_pre_final_exposure_rate | 0.5895 | 0.746 | 0.15649999999999997 | 0.2654792196776929 |
| Portugal | top_10_pre_final_exposure_rate | 0.42400000000000004 | 0.5329999999999999 | 0.10899999999999987 | 0.2570754716981129 |
| Spain | top_10_pre_final_exposure_rate | 0.5455 | 0.614 | 0.0685 | 0.12557286892758937 |
| Argentina | most_common_r32_opponent | Spain | Spain |  |  |
| Belgium | most_common_r32_opponent | United States | Australia |  |  |
| Brazil | most_common_r32_opponent | Japan | Japan |  |  |
| England | most_common_r32_opponent | Uzbekistan | Colombia |  |  |
| France | most_common_r32_opponent | Germany | Ivory Coast |  |  |
| Germany | most_common_r32_opponent | Senegal | Haiti |  |  |
| Iran | most_common_r32_opponent | United States | Australia |  |  |
| Morocco | most_common_r32_opponent | Japan | Japan |  |  |
| Portugal | most_common_r32_opponent | Croatia | Croatia |  |  |
| Spain | most_common_r32_opponent | Argentina | Algeria |  |  |
| Argentina | most_common_r16_opponent | Canada | Canada |  |  |
| Belgium | most_common_r16_opponent | Portugal | Portugal |  |  |
| Brazil | most_common_r16_opponent | Morocco | Morocco |  |  |
| England | most_common_r16_opponent | Spain | Spain |  |  |
| France | most_common_r16_opponent | Germany | Germany |  |  |
| Germany | most_common_r16_opponent | France | France |  |  |
| Iran | most_common_r16_opponent | Portugal | Portugal |  |  |
| Morocco | most_common_r16_opponent | Brazil | Brazil |  |  |
| Portugal | most_common_r16_opponent | Iran | Belgium |  |  |
| Spain | most_common_r16_opponent | England | Colombia |  |  |


## Interpretation For Surprising Teams
### Argentina
- model variant: baseline_v2
- qualification rate: 97.2%
- champion/final/semi rates: 19.2% / 29.5% / 42.1%
- most common slots: J1 (63.2%), J2 (26.2%), J3 (7.8%)
- common opponents: R32: Spain (rank avg 19.7); R16: Canada (rank avg 20.3); QF: Portugal (rank avg 16.5); SF: England (rank avg 12.8); Final: Morocco (rank avg 11.8)
- strength rank: 2
- average qualified-path difficulty: 0.641
- avoided top-10 until final rate: 38.1%
- interpretation: mostly strength-driven, with path still relevant.

### Morocco
- model variant: baseline_v2
- qualification rate: 96.0%
- champion/final/semi rates: 13.1% / 21.3% / 32.6%
- most common slots: C1 (50.6%), C2 (35.8%), C3 (9.7%)
- common opponents: R32: Japan (rank avg 17.3); R16: Brazil (rank avg 10.0); QF: Germany (rank avg 13.8); SF: Spain (rank avg 12.3); Final: Argentina (rank avg 10.8)
- strength rank: 13
- average qualified-path difficulty: 0.724
- avoided top-10 until final rate: 25.4%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Iran
- model variant: baseline_v2
- qualification rate: 86.4%
- champion/final/semi rates: 5.3% / 10.4% / 18.4%
- most common slots: G2 (34.8%), G1 (34.6%), G3 (17.0%)
- common opponents: R32: Australia (rank avg 22.7); R16: Portugal (rank avg 16.6); QF: Argentina (rank avg 10.7); SF: Morocco (rank avg 12.8); Final: Belgium (rank avg 10.9)
- strength rank: 22
- average qualified-path difficulty: 0.608
- avoided top-10 until final rate: 51.8%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Belgium
- model variant: baseline_v2
- qualification rate: 93.2%
- champion/final/semi rates: 10.3% / 17.7% / 29.4%
- most common slots: G1 (50.7%), G2 (30.7%), G3 (11.7%)
- common opponents: R32: Australia (rank avg 23.6); R16: Portugal (rank avg 18.1); QF: Spain (rank avg 10.0); SF: Morocco (rank avg 12.4); Final: Argentina (rank avg 10.5)
- strength rank: 17
- average qualified-path difficulty: 0.607
- avoided top-10 until final rate: 42.9%
- interpretation: mixed or noisy; use larger traces before treating as stable.

### Portugal
- model variant: baseline_v2
- qualification rate: 94.1%
- champion/final/semi rates: 9.1% / 16.7% / 27.7%
- most common slots: K1 (63.7%), K2 (22.1%), K3 (8.3%)
- common opponents: R32: Croatia (rank avg 21.1); R16: Belgium (rank avg 18.9); QF: Argentina (rank avg 13.9); SF: England (rank avg 13.1); Final: Morocco (rank avg 10.7)
- strength rank: 7
- average qualified-path difficulty: 0.624
- avoided top-10 until final rate: 46.7%
- interpretation: mostly strength-driven, with path still relevant.

### Spain
- model variant: baseline_v2
- qualification rate: 98.6%
- champion/final/semi rates: 7.5% / 14.4% / 26.9%
- most common slots: H1 (80.5%), H2 (14.1%), H3 (4.0%)
- common opponents: R32: Algeria (rank avg 17.5); R16: Colombia (rank avg 15.8); QF: Belgium (rank avg 19.5); SF: Morocco (rank avg 11.6); Final: Argentina (rank avg 9.9)
- strength rank: 1
- average qualified-path difficulty: 0.668
- avoided top-10 until final rate: 38.6%
- interpretation: mostly strength-driven, with path still relevant.

### Brazil
- model variant: baseline_v2
- qualification rate: 94.3%
- champion/final/semi rates: 7.4% / 12.5% / 21.4%
- most common slots: C1 (42.2%), C2 (41.3%), C3 (10.8%)
- common opponents: R32: Japan (rank avg 16.2); R16: Morocco (rank avg 13.9); QF: Germany (rank avg 14.9); SF: Spain (rank avg 12.4); Final: Argentina (rank avg 11.4)
- strength rank: 5
- average qualified-path difficulty: 0.705
- avoided top-10 until final rate: 46.7%
- interpretation: mostly strength-driven, with path still relevant.

### France
- model variant: baseline_v2
- qualification rate: 88.0%
- champion/final/semi rates: 3.7% / 9.1% / 19.6%
- most common slots: I1 (45.5%), I2 (28.6%), I3 (14.0%)
- common opponents: R32: Ivory Coast (rank avg 22.1); R16: Germany (rank avg 20.0); QF: Morocco (rank avg 12.2); SF: Argentina (rank avg 11.9); Final: Argentina (rank avg 11.1)
- strength rank: 3
- average qualified-path difficulty: 0.598
- avoided top-10 until final rate: 45.6%
- interpretation: mostly strength-driven, with path still relevant.

### Germany
- model variant: baseline_v2
- qualification rate: 94.7%
- champion/final/semi rates: 4.5% / 10.1% / 19.4%
- most common slots: E1 (59.1%), E2 (25.8%), E3 (9.8%)
- common opponents: R32: Haiti (rank avg 20.5); R16: France (rank avg 16.4); QF: Morocco (rank avg 12.5); SF: Argentina (rank avg 11.7); Final: Argentina (rank avg 10.5)
- strength rank: 10
- average qualified-path difficulty: 0.640
- avoided top-10 until final rate: 50.7%
- interpretation: mostly strength-driven, with path still relevant.

### England
- model variant: baseline_v2
- qualification rate: 96.7%
- champion/final/semi rates: 4.9% / 11.1% / 25.3%
- most common slots: L1 (68.5%), L2 (22.1%), L3 (6.0%)
- common opponents: R32: Colombia (rank avg 19.0); R16: Spain (rank avg 20.0); QF: Ivory Coast (rank avg 18.1); SF: Argentina (rank avg 11.7); Final: Morocco (rank avg 10.3)
- strength rank: 4
- average qualified-path difficulty: 0.623
- avoided top-10 until final rate: 36.8%
- interpretation: mostly strength-driven, with path still relevant.

## Rate Intervals
| model_variant | team | metric | count | denominator | rate | ci_lower_95 | ci_upper_95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v1 | Argentina | champion_rate | 142 | 2000 | 0.071 | 0.06054735706329242 | 0.08309752983794766 |
| baseline_v1 | Argentina | final_rate | 269 | 2000 | 0.1345 | 0.12024536729687701 | 0.15015604566909796 |
| baseline_v1 | Argentina | qualification_rate | 1736 | 2000 | 0.868 | 0.8524569336911088 | 0.8821320677549138 |
| baseline_v1 | Argentina | top_10_pre_final_exposure_rate | 946 | 1736 | 0.5449308755760369 | 0.521431739913163 | 0.5682315949559423 |
| baseline_v1 | Belgium | champion_rate | 115 | 2000 | 0.0575 | 0.048120155274621886 | 0.06857649380183206 |
| baseline_v1 | Belgium | final_rate | 225 | 2000 | 0.1125 | 0.09938777261657188 | 0.12709799352382567 |
| baseline_v1 | Belgium | qualification_rate | 1556 | 2000 | 0.778 | 0.759262620732412 | 0.7956714618817029 |
| baseline_v1 | Belgium | top_10_pre_final_exposure_rate | 720 | 1556 | 0.46272493573264784 | 0.4380722417026033 | 0.4875612328758412 |
| baseline_v1 | Brazil | champion_rate | 138 | 2000 | 0.069 | 0.058698094889270865 | 0.0809544604823713 |
| baseline_v1 | Brazil | final_rate | 237 | 2000 | 0.1185 | 0.10506124598722663 | 0.13340151474196474 |
| baseline_v1 | Brazil | qualification_rate | 1822 | 2000 | 0.911 | 0.8977197142059173 | 0.9227044151264611 |
| baseline_v1 | Brazil | top_10_pre_final_exposure_rate | 848 | 1822 | 0.4654226125137212 | 0.44261537813041135 | 0.4883753496523274 |
| baseline_v1 | England | champion_rate | 149 | 2000 | 0.0745 | 0.06378966740687039 | 0.08684179967116612 |
| baseline_v1 | England | final_rate | 283 | 2000 | 0.1415 | 0.1269111780077604 | 0.1574633953118074 |
| baseline_v1 | England | qualification_rate | 1870 | 2000 | 0.935 | 0.9233397761657081 | 0.9449923315218458 |
| baseline_v1 | England | top_10_pre_final_exposure_rate | 1145 | 1870 | 0.6122994652406417 | 0.5900073119525963 | 0.6341311637862282 |
| baseline_v1 | France | champion_rate | 72 | 2000 | 0.036 | 0.02868448710149568 | 0.045094598031780314 |
| baseline_v1 | France | final_rate | 139 | 2000 | 0.0695 | 0.0591601649584839 | 0.08149047329555778 |
| baseline_v1 | France | qualification_rate | 1582 | 2000 | 0.791 | 0.7726306843594068 | 0.8082535531970947 |
| baseline_v1 | France | top_10_pre_final_exposure_rate | 826 | 1582 | 0.5221238938053098 | 0.49748521914466903 | 0.5466553810262433 |
| baseline_v1 | Germany | champion_rate | 37 | 2000 | 0.0185 | 0.013451271532792346 | 0.025394912716501614 |
| baseline_v1 | Germany | final_rate | 95 | 2000 | 0.0475 | 0.039013879394732026 | 0.05772111203373219 |
| baseline_v1 | Germany | qualification_rate | 1612 | 2000 | 0.806 | 0.7880896118251837 | 0.8227371122033025 |
| baseline_v1 | Germany | top_10_pre_final_exposure_rate | 628 | 1612 | 0.38957816377171217 | 0.36606158365360963 | 0.4136197910553965 |
| baseline_v1 | Iran | champion_rate | 154 | 2000 | 0.077 | 0.06611012496670547 | 0.08951175652332848 |
| baseline_v1 | Iran | final_rate | 271 | 2000 | 0.1355 | 0.12119682339349307 | 0.1512007553372809 |
| baseline_v1 | Iran | qualification_rate | 1630 | 2000 | 0.815 | 0.7973838155818419 | 0.8314084003298349 |
| baseline_v1 | Iran | top_10_pre_final_exposure_rate | 767 | 1630 | 0.4705521472392638 | 0.44641843450508395 | 0.49482433958023736 |
| baseline_v1 | Morocco | champion_rate | 187 | 2000 | 0.0935 | 0.08150832965226917 | 0.10705028695694785 |
| baseline_v1 | Morocco | final_rate | 300 | 2000 | 0.15 | 0.13502226203598425 | 0.16631972028437483 |
| baseline_v1 | Morocco | qualification_rate | 1817 | 2000 | 0.9085 | 0.8950685775433915 | 0.9203651373769894 |
| baseline_v1 | Morocco | top_10_pre_final_exposure_rate | 1179 | 1817 | 0.6488717666483214 | 0.6266307967772151 | 0.6704845591109632 |
| baseline_v1 | Portugal | champion_rate | 158 | 2000 | 0.079 | 0.0679690754060425 | 0.09164513761358942 |
| baseline_v1 | Portugal | final_rate | 259 | 2000 | 0.1295 | 0.11549225202985229 | 0.1449283321121278 |
| baseline_v1 | Portugal | qualification_rate | 1762 | 2000 | 0.881 | 0.8660737264010026 | 0.8944654299874066 |
| baseline_v1 | Portugal | top_10_pre_final_exposure_rate | 848 | 1762 | 0.48127128263337116 | 0.4580071947274376 | 0.5046168594346118 |
| baseline_v1 | Spain | champion_rate | 152 | 2000 | 0.076 | 0.06518150350109796 | 0.08844421222413702 |
| baseline_v1 | Spain | final_rate | 261 | 2000 | 0.1305 | 0.11644231082223422 | 0.14597443908454488 |
| baseline_v1 | Spain | qualification_rate | 1881 | 2000 | 0.9405 | 0.9292634653592508 | 0.9500475540346974 |
| baseline_v1 | Spain | top_10_pre_final_exposure_rate | 1091 | 1881 | 0.5800106326422116 | 0.5575648798437849 | 0.6021302372419162 |
| baseline_v2 | Argentina | champion_rate | 385 | 2000 | 0.1925 | 0.17581665994968154 | 0.21036236737463393 |
| baseline_v2 | Argentina | final_rate | 591 | 2000 | 0.2955 | 0.27591058998135354 | 0.31587351111725614 |
| baseline_v2 | Argentina | qualification_rate | 1944 | 2000 | 0.972 | 0.9638153485498011 | 0.9783748924353146 |
| baseline_v2 | Argentina | top_10_pre_final_exposure_rate | 1237 | 1944 | 0.6363168724279835 | 0.6146825789971583 | 0.6574134682378939 |
| baseline_v2 | Belgium | champion_rate | 207 | 2000 | 0.1035 | 0.09090113877201708 | 0.11761913548518968 |
| baseline_v2 | Belgium | final_rate | 354 | 2000 | 0.177 | 0.16089643368871986 | 0.1943420242812115 |
| baseline_v2 | Belgium | qualification_rate | 1863 | 2000 | 0.9315 | 0.9195817187018887 | 0.9417638088088687 |
| baseline_v2 | Belgium | top_10_pre_final_exposure_rate | 1142 | 1863 | 0.6129898013955984 | 0.5906612621772727 | 0.634853318170626 |
| baseline_v2 | Brazil | champion_rate | 149 | 2000 | 0.0745 | 0.06378966740687039 | 0.08684179967116612 |
| baseline_v2 | Brazil | final_rate | 250 | 2000 | 0.125 | 0.11122058877464372 | 0.14021724942574101 |
| baseline_v2 | Brazil | qualification_rate | 1886 | 2000 | 0.943 | 0.9319640457134198 | 0.9523373880925255 |
| baseline_v2 | Brazil | top_10_pre_final_exposure_rate | 1066 | 1886 | 0.5652173913043478 | 0.5427339283850001 | 0.5874357112292405 |
| baseline_v2 | England | champion_rate | 97 | 2000 | 0.0485 | 0.03991995050443902 | 0.05881120668882416 |
| baseline_v2 | England | final_rate | 222 | 2000 | 0.111 | 0.09797131125099574 | 0.12552020624220334 |
| baseline_v2 | England | qualification_rate | 1933 | 2000 | 0.9665 | 0.9576764912822385 | 0.9735348379964831 |
| baseline_v2 | England | top_10_pre_final_exposure_rate | 1265 | 1933 | 0.6544231764097258 | 0.6329354194043724 | 0.6752983566566126 |
| baseline_v2 | France | champion_rate | 74 | 2000 | 0.037 | 0.029575183198912957 | 0.04620006769916202 |
| baseline_v2 | France | final_rate | 182 | 2000 | 0.091 | 0.07916677708241403 | 0.10440142511480556 |
| baseline_v2 | France | qualification_rate | 1761 | 2000 | 0.8805 | 0.865549047686269 | 0.8939920258197406 |
| baseline_v2 | France | top_10_pre_final_exposure_rate | 1089 | 1761 | 0.6183986371379898 | 0.595475142869917 | 0.6408066854822707 |
| baseline_v2 | Germany | champion_rate | 91 | 2000 | 0.0455 | 0.03720513368317002 | 0.05553752621569624 |
| baseline_v2 | Germany | final_rate | 202 | 2000 | 0.101 | 0.0885491257928716 | 0.11498073405233776 |
| baseline_v2 | Germany | qualification_rate | 1894 | 2000 | 0.947 | 0.936296403548334 | 0.9559896933168074 |
| baseline_v2 | Germany | top_10_pre_final_exposure_rate | 986 | 1894 | 0.5205913410770855 | 0.49807318299773845 | 0.5430261374091911 |
| baseline_v2 | Iran | champion_rate | 107 | 2000 | 0.0535 | 0.04446603619344547 | 0.06424594982381258 |
| baseline_v2 | Iran | final_rate | 209 | 2000 | 0.1045 | 0.09184262150174188 | 0.11867381852026385 |
| baseline_v2 | Iran | qualification_rate | 1728 | 2000 | 0.864 | 0.8482769918445334 | 0.8783273465422932 |
| baseline_v2 | Iran | top_10_pre_final_exposure_rate | 963 | 1728 | 0.5572916666666666 | 0.5337703640763891 | 0.5805587985906815 |
| baseline_v2 | Morocco | champion_rate | 261 | 2000 | 0.1305 | 0.11644231082223422 | 0.14597443908454488 |
| baseline_v2 | Morocco | final_rate | 427 | 2000 | 0.2135 | 0.1960987735825031 | 0.23199973480259084 |
| baseline_v2 | Morocco | qualification_rate | 1921 | 2000 | 0.9605 | 0.9510431160282957 | 0.9681912186616319 |
| baseline_v2 | Morocco | top_10_pre_final_exposure_rate | 1492 | 1921 | 0.7766788131181677 | 0.7575127997697282 | 0.794740434989953 |
| baseline_v2 | Portugal | champion_rate | 182 | 2000 | 0.091 | 0.07916677708241403 | 0.10440142511480556 |
| baseline_v2 | Portugal | final_rate | 333 | 2000 | 0.1665 | 0.15081569348621734 | 0.18346302395332484 |
| baseline_v2 | Portugal | qualification_rate | 1882 | 2000 | 0.941 | 0.929803163026387 | 0.9505059392499606 |
| baseline_v2 | Portugal | top_10_pre_final_exposure_rate | 1066 | 1882 | 0.5664187035069076 | 0.5439160052316285 | 0.5886508020760479 |
| baseline_v2 | Spain | champion_rate | 151 | 2000 | 0.0755 | 0.06471741066772958 | 0.0879102221751059 |
| baseline_v2 | Spain | final_rate | 289 | 2000 | 0.1445 | 0.12977186013614658 | 0.16059121047781813 |
| baseline_v2 | Spain | qualification_rate | 1971 | 2000 | 0.9855 | 0.9792530898098751 | 0.9898853890000269 |
| baseline_v2 | Spain | top_10_pre_final_exposure_rate | 1228 | 1971 | 0.6230339928970066 | 0.6014187724395205 | 0.6441705446986236 |


## Recommendations For Next Modeling Step
- Recalibrate team baseline goal rates using out-of-sample validation.
- Compare baseline_v1 and baseline_v2 path-adjusted outcomes before tuning weights.
- Add a path-neutral team strength metric to separate team quality from bracket opportunity.
- Use larger simulation counts for final narrative claims.
- Only then consider model-weight tuning.
