# Tournament Path Diagnostics

- model_variant requested for simulation audit: `baseline_v2`
- fixture prediction variants present: baseline_v1, baseline_v2
- as_of_date: `2026-06-10`

## Knockout Context Warning
- OK: fixture rows are rated and match features contain ratings. Generated knockout rows should rely on FeatureAwareBaselineModel hydration because bracket rows do not carry fixture feature columns.

## Top Champion Rates
| team | champion_rate |
| --- | --- |
| Argentina | 0.2064 |
| Morocco | 0.1318 |
| Belgium | 0.0896 |
| Spain | 0.0802 |
| Portugal | 0.0778 |
| Brazil | 0.0648 |
| Iran | 0.0546 |
| England | 0.0514 |
| Germany | 0.0436 |
| France | 0.0434 |
| Algeria | 0.0298 |
| Japan | 0.0254 |
| Senegal | 0.0194 |
| Ivory Coast | 0.016 |
| Norway | 0.0076 |
| United States | 0.0064 |
| Mexico | 0.0056 |
| Netherlands | 0.0054 |
| Switzerland | 0.005 |
| Australia | 0.0046 |

## Top Elo Teams
| rating_rank | team | rating | date | source |
| --- | --- | --- | --- | --- |
| 1 | Spain | 2227 | 2026-06-08 00:00:00 | elo |
| 2 | Argentina | 2191 | 2026-06-09 00:00:00 | elo |
| 3 | France | 2131 | 2026-06-08 00:00:00 | elo |
| 4 | England | 2094 | 2026-06-10 00:00:00 | elo |
| 5 | Brazil | 2072 | 2026-06-06 00:00:00 | elo |
| 6 | Colombia | 2066 | 2026-06-07 00:00:00 | elo |
| 7 | Portugal | 2062 | 2026-06-10 00:00:00 | elo |
| 8 | Ecuador | 2031 | 2026-06-07 00:00:00 | elo |
| 9 | Netherlands | 2011 | 2026-06-08 00:00:00 | elo |
| 10 | Germany | 1999 | 2026-06-06 00:00:00 | elo |
| 11 | Japan | 1994 | 2026-05-31 00:00:00 | elo |
| 12 | Norway | 1987 | 2026-06-07 00:00:00 | elo |
| 13 | Mexico | 1986 | 2026-06-04 00:00:00 | elo |
| 14 | Uruguay | 1977 | 2026-03-31 00:00:00 | elo |
| 14 | Morocco | 1986 | 2026-06-07 00:00:00 | elo |
| 16 | Croatia | 1975 | 2026-06-07 00:00:00 | elo |
| 16 | Turkey | 1975 | 2026-06-06 00:00:00 | elo |
| 18 | Switzerland | 1953 | 2026-06-06 00:00:00 | elo |
| 19 | Belgium | 1946 | 2026-06-06 00:00:00 | elo |
| 20 | Denmark | 1940 | 2026-06-07 00:00:00 | elo |

## Champion / Elo Mismatch
| team | champion_rank | champion_rate | rating_rank | rating | rank_gap_champion_minus_elo |
| --- | --- | --- | --- | --- | --- |
| Argentina | 1.0 | 0.2064 | 2 | 2191 | -1.0 |
| Morocco | 2.0 | 0.1318 | 14 | 1986 | -12.0 |
| Belgium | 3.0 | 0.0896 | 19 | 1946 | -16.0 |
| Spain | 4.0 | 0.0802 | 1 | 2227 | 3.0 |
| Portugal | 5.0 | 0.0778 | 7 | 2062 | -2.0 |
| Brazil | 6.0 | 0.0648 | 5 | 2072 | 1.0 |
| Iran | 7.0 | 0.0546 | 26 | 1894 | -19.0 |
| England | 8.0 | 0.0514 | 4 | 2094 | 4.0 |
| Germany | 9.0 | 0.0436 | 10 | 1999 | -1.0 |
| France | 10.0 | 0.0434 | 3 | 2131 | 7.0 |
| Algeria | 11.0 | 0.0298 | 27 | 1886 | -16.0 |
| Japan | 12.0 | 0.0254 | 11 | 1994 | 1.0 |
| Senegal | 13.0 | 0.0194 | 23 | 1914 | -10.0 |
| Ivory Coast | 14.0 | 0.016 | 41 | 1815 | -27.0 |
| Norway | 15.0 | 0.0076 | 12 | 1987 | 3.0 |
| United States | 16.0 | 0.0064 | 36 | 1830 | -20.0 |
| Mexico | 17.0 | 0.0056 | 13 | 1986 | 4.0 |
| Netherlands | 18.0 | 0.0054 | 9 | 2011 | 9.0 |
| Switzerland | 19.0 | 0.005 | 18 | 1953 | 1.0 |
| Australia | 20.0 | 0.0046 | 25 | 1904 | -5.0 |

## Stage Rates For Top Elo Teams
| team | rating_rank | rating | qualify_rate | reach_round_of_16_rate | reach_quarter_final_rate | reach_semi_final_rate | reach_final_rate | champion_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Spain | 1 | 2227 | 0.9864 | 0.6018 | 0.432 | 0.2714 | 0.1492 | 0.0802 |
| Argentina | 2 | 2191 | 0.9624 | 0.7778 | 0.6152 | 0.4332 | 0.3112 | 0.2064 |
| France | 3 | 2131 | 0.8944 | 0.605 | 0.3962 | 0.1996 | 0.097 | 0.0434 |
| England | 4 | 2094 | 0.9702 | 0.6414 | 0.4086 | 0.2496 | 0.1126 | 0.0514 |
| Brazil | 5 | 2072 | 0.9384 | 0.6398 | 0.3386 | 0.2046 | 0.1174 | 0.0648 |
| Colombia | 6 | 2066 | 0.6876 | 0.3758 | 0.1426 | 0.0534 | 0.0122 | 0.004 |
| Portugal | 7 | 2062 | 0.9456 | 0.7542 | 0.4736 | 0.266 | 0.1648 | 0.0778 |
| Ecuador | 8 | 2031 | 0.4644 | 0.1556 | 0.045 | 0.014 | 0.0034 | 0.0004 |
| Netherlands | 9 | 2011 | 0.8306 | 0.3006 | 0.1108 | 0.0434 | 0.0164 | 0.0054 |
| Germany | 10 | 1999 | 0.9416 | 0.6554 | 0.4174 | 0.2132 | 0.098 | 0.0436 |

## Sample Hydrated Knockout Contexts
| team_a | team_b | feature_context_source | team_a_rating | team_b_rating | rating_diff | rating_rank_diff |
| --- | --- | --- | --- | --- | --- | --- |
| Spain | England | hydrated | 2227.0 | 2094.0 | 133.0 | -3.0 |
| Argentina | France | hydrated | 2191.0 | 2131.0 | 60.0 | -1.0 |
| France | Argentina | hydrated | 2131.0 | 2191.0 | -60.0 | 1.0 |
