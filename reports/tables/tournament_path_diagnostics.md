# Tournament Path Diagnostics

- selected legacy final simulation model_variant: `baseline_v2`
- fixture prediction variants present: baseline_v1, baseline_v2
- as_of_date: `2026-06-10`

## Per-Model Champion Comparison
- `baseline_v1` top 10: Morocco, Spain, England, Iran, Brazil, Argentina, Portugal, Belgium, Senegal, Algeria
- `baseline_v2` top 10: Argentina, Morocco, Belgium, Portugal, Spain, Brazil, Iran, England, Germany, France
- baseline_v1/baseline_v2 top-10 overlap: 8/10 (Argentina, Belgium, Brazil, England, Iran, Morocco, Portugal, Spain)
- `Argentina` appears in top 10 for: baseline_v1, baseline_v2
- `Morocco` appears in top 10 for: baseline_v1, baseline_v2
- `Belgium` appears in top 10 for: baseline_v1, baseline_v2

## Knockout Context Warning
- OK: fixture rows are rated and match features contain ratings. Generated knockout rows should rely on FeatureAwareBaselineModel hydration because bracket rows do not carry fixture feature columns.

## Top Champion Rates
| team | champion_rate |
| --- | --- |
| Argentina | 0.1948 |
| Morocco | 0.1332 |
| Belgium | 0.0952 |
| Portugal | 0.0898 |
| Spain | 0.0778 |
| Brazil | 0.0708 |
| Iran | 0.0556 |
| England | 0.0478 |
| Germany | 0.0478 |
| France | 0.0372 |
| Algeria | 0.029 |
| Japan | 0.0288 |
| Senegal | 0.016 |
| Ivory Coast | 0.0134 |
| Norway | 0.0074 |
| Netherlands | 0.0058 |
| Colombia | 0.0056 |
| Canada | 0.0054 |
| Switzerland | 0.0052 |
| Mexico | 0.0046 |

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
| Argentina | 1.0 | 0.1948 | 2 | 2191 | -1.0 |
| Morocco | 2.0 | 0.1332 | 14 | 1986 | -12.0 |
| Belgium | 3.0 | 0.0952 | 19 | 1946 | -16.0 |
| Portugal | 4.0 | 0.0898 | 7 | 2062 | -3.0 |
| Spain | 5.0 | 0.0778 | 1 | 2227 | 4.0 |
| Brazil | 6.0 | 0.0708 | 5 | 2072 | 1.0 |
| Iran | 7.0 | 0.0556 | 26 | 1894 | -19.0 |
| England | 8.0 | 0.0478 | 4 | 2094 | 4.0 |
| Germany | 9.0 | 0.0478 | 10 | 1999 | -1.0 |
| France | 10.0 | 0.0372 | 3 | 2131 | 7.0 |
| Algeria | 11.0 | 0.029 | 27 | 1886 | -16.0 |
| Japan | 12.0 | 0.0288 | 11 | 1994 | 1.0 |
| Senegal | 13.0 | 0.016 | 23 | 1914 | -10.0 |
| Ivory Coast | 14.0 | 0.0134 | 41 | 1815 | -27.0 |
| Norway | 15.0 | 0.0074 | 12 | 1987 | 3.0 |
| Netherlands | 16.0 | 0.0058 | 9 | 2011 | 7.0 |
| Colombia | 17.0 | 0.0056 | 6 | 2066 | 11.0 |
| Canada | 18.0 | 0.0054 | 24 | 1905 | -6.0 |
| Switzerland | 19.0 | 0.0052 | 18 | 1953 | 1.0 |
| Mexico | 20.0 | 0.0046 | 13 | 1986 | 7.0 |

## Stage Rates For Top Elo Teams
| team | rating_rank | rating | qualify_rate | reach_round_of_16_rate | reach_quarter_final_rate | reach_semi_final_rate | reach_final_rate | champion_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Spain | 1 | 2227 | 0.9852 | 0.5982 | 0.429 | 0.2776 | 0.1474 | 0.0778 |
| Argentina | 2 | 2191 | 0.967 | 0.772 | 0.6026 | 0.4176 | 0.2962 | 0.1948 |
| France | 3 | 2131 | 0.8826 | 0.5988 | 0.3848 | 0.1948 | 0.09 | 0.0372 |
| England | 4 | 2094 | 0.9662 | 0.6436 | 0.4074 | 0.2482 | 0.1108 | 0.0478 |
| Brazil | 5 | 2072 | 0.9408 | 0.6392 | 0.341 | 0.2142 | 0.1264 | 0.0708 |
| Colombia | 6 | 2066 | 0.6854 | 0.37 | 0.139 | 0.0538 | 0.0162 | 0.0056 |
| Portugal | 7 | 2062 | 0.9426 | 0.7488 | 0.4674 | 0.2718 | 0.1658 | 0.0898 |
| Ecuador | 8 | 2031 | 0.4736 | 0.1578 | 0.0538 | 0.0154 | 0.0034 | 0.0 |
| Netherlands | 9 | 2011 | 0.8352 | 0.3186 | 0.1204 | 0.0462 | 0.016 | 0.0058 |
| Germany | 10 | 1999 | 0.944 | 0.6566 | 0.4178 | 0.2088 | 0.1044 | 0.0478 |

## Sample Hydrated Knockout Contexts
| team_a | team_b | feature_context_source | team_a_rating | team_b_rating | rating_diff | rating_rank_diff |
| --- | --- | --- | --- | --- | --- | --- |
| Spain | England | hydrated | 2227.0 | 2094.0 | 133.0 | -3.0 |
| Argentina | France | hydrated | 2191.0 | 2131.0 | 60.0 | -1.0 |
| France | Argentina | hydrated | 2131.0 | 2191.0 | -60.0 | 1.0 |
