# Model Input Diagnostics

- as_of_date: `2026-06-10`
- model variants present: baseline_v1, baseline_v2

## Warnings
- OK: 0/144 fixture prediction rows have max outcome probability > 0.85.
- OK: champion top 10 and Elo top 10 overlap on 5 teams.

## Latest Top 30 Elo Teams
| rating_rank | team | rating | date | source | rating_type |
| --- | --- | --- | --- | --- | --- |
| 1 | Spain | 2227 | 2026-06-08 00:00:00 | elo | elo_internal |
| 2 | Argentina | 2191 | 2026-06-09 00:00:00 | elo | elo_internal |
| 3 | France | 2131 | 2026-06-08 00:00:00 | elo | elo_internal |
| 4 | England | 2094 | 2026-06-10 00:00:00 | elo | elo_internal |
| 5 | Brazil | 2072 | 2026-06-06 00:00:00 | elo | elo_internal |
| 6 | Colombia | 2066 | 2026-06-07 00:00:00 | elo | elo_internal |
| 7 | Portugal | 2062 | 2026-06-10 00:00:00 | elo | elo_internal |
| 8 | Ecuador | 2031 | 2026-06-07 00:00:00 | elo | elo_internal |
| 9 | Netherlands | 2011 | 2026-06-08 00:00:00 | elo | elo_internal |
| 10 | Germany | 1999 | 2026-06-06 00:00:00 | elo | elo_internal |
| 11 | Japan | 1994 | 2026-05-31 00:00:00 | elo | elo_internal |
| 12 | Norway | 1987 | 2026-06-07 00:00:00 | elo | elo_internal |
| 13 | Mexico | 1986 | 2026-06-04 00:00:00 | elo | elo_internal |
| 14 | Uruguay | 1977 | 2026-03-31 00:00:00 | elo | elo_internal |
| 14 | Morocco | 1986 | 2026-06-07 00:00:00 | elo | elo_internal |
| 16 | Croatia | 1975 | 2026-06-07 00:00:00 | elo | elo_internal |
| 16 | Turkey | 1975 | 2026-06-06 00:00:00 | elo | elo_internal |
| 18 | Switzerland | 1953 | 2026-06-06 00:00:00 | elo | elo_internal |
| 19 | Belgium | 1946 | 2026-06-06 00:00:00 | elo | elo_internal |
| 20 | Denmark | 1940 | 2026-06-07 00:00:00 | elo | elo_internal |
| 21 | Italy | 1935 | 2026-06-07 00:00:00 | elo | elo_internal |
| 23 | Senegal | 1914 | 2026-06-09 00:00:00 | elo | elo_internal |
| 23 | Paraguay | 1919 | 2026-06-05 00:00:00 | elo | elo_internal |
| 24 | Canada | 1905 | 2026-06-05 00:00:00 | elo | elo_internal |
| 25 | Australia | 1904 | 2026-06-06 00:00:00 | elo | elo_internal |
| 26 | Iran | 1894 | 2026-06-04 00:00:00 | elo | elo_internal |
| 27 | Austria | 1886 | 2026-06-01 00:00:00 | elo | elo_internal |
| 27 | Algeria | 1886 | 2026-06-10 00:00:00 | elo | elo_internal |
| 28 | Nigeria | 1883 | 2026-06-10 00:00:00 | elo | elo_internal |
| 29 | South Korea | 1881 | 2026-06-03 00:00:00 | elo | elo_internal |

## Top 30 Champion Rates
| team | champion_rate |
| --- | --- |
| Morocco | 0.0954 |
| Spain | 0.085 |
| England | 0.0774 |
| Iran | 0.0772 |
| Argentina | 0.0742 |
| Portugal | 0.07 |
| Brazil | 0.0684 |
| Belgium | 0.0568 |
| Senegal | 0.0514 |
| Algeria | 0.0478 |
| France | 0.0398 |
| Japan | 0.0374 |
| Australia | 0.0196 |
| Canada | 0.019 |
| Egypt | 0.0166 |
| Germany | 0.016 |
| United States | 0.0158 |
| Ivory Coast | 0.0156 |
| Netherlands | 0.0148 |
| South Korea | 0.0106 |
| Norway | 0.0096 |
| Colombia | 0.0082 |
| Uzbekistan | 0.0076 |
| Mexico | 0.0072 |
| South Africa | 0.0068 |
| Curaçao | 0.0068 |
| Switzerland | 0.0066 |
| Austria | 0.0056 |
| Croatia | 0.0048 |
| Tunisia | 0.0048 |

## Rating Edge Distributions
- `rating_diff`: count=72, min=-414.000, p10=-243.200, median=54.000, p90=349.000, max=571.000
- `rating_rank_diff`: count=72, min=-91.000, p10=-70.800, median=-8.000, p90=47.000, max=97.000

## Largest Fixture Rating Edges
| fixture_id | team_a | team_b | rating_diff | rating_rank_diff | team_a_rating | team_b_rating |
| --- | --- | --- | --- | --- | --- | --- |
| m014_group_h | Spain | Cape Verde | 571 | -84 | 2227 | 1656 |
| m039_group_h | Spain | Saudi Arabia | 532 | -77 | 2227 | 1695 |
| m048_group_l | England | Ghana | 469 | -89 | 2094 | 1625 |
| m034_group_e | Ecuador | Curaçao | 419 | -87 | 2031 | 1612 |
| m070_group_j | Jordan | Argentina | -414 | 47 | 1777 | 2191 |
| m041_group_i | France | Iraq | 390 | -56 | 2131 | 1741 |
| m008_group_b | Qatar | Switzerland | -388 | 97 | 1565 | 1953 |
| m010_group_e | Germany | Curaçao | 387 | -85 | 1999 | 1612 |
| m029_group_c | Brazil | Haiti | 355 | -65 | 2072 | 1717 |
| m068_group_l | Croatia | Ghana | 350 | -77 | 1975 | 1625 |
| m027_group_b | Canada | Qatar | 340 | -91 | 1905 | 1565 |
| m040_group_h | Uruguay | Cape Verde | 321 | -71 | 1977 | 1656 |
| m001_group_a | Mexico | South Africa | 321 | -68 | 1986 | 1665 |
| m043_group_j | Argentina | Austria | 305 | -25 | 2191 | 1886 |
| m019_group_j | Argentina | Algeria | 305 | -25 | 2191 | 1886 |
| m047_group_k | Colombia | Democratic Republic of the Congo | 301 | -47 | 2066 | 1765 |
| m026_group_b | Switzerland | Bosnia and Herzegovina | 299 | -69 | 1953 | 1654 |
| m021_group_k | Portugal | Democratic Republic of the Congo | 297 | -46 | 2062 | 1765 |
| m016_group_h | Saudi Arabia | Uruguay | -282 | 64 | 1695 | 1977 |
| m060_group_f | Tunisia | Netherlands | -272 | 53 | 1739 | 2011 |
| m050_group_c | Morocco | Haiti | 269 | -56 | 1986 | 1717 |
| m036_group_f | Tunisia | Japan | -255 | 51 | 1739 | 1994 |
| m003_group_b | Canada | Bosnia and Herzegovina | 251 | -63 | 1905 | 1654 |
| m066_group_h | Uruguay | Spain | -250 | 13 | 1977 | 2227 |
| m018_group_i | Iraq | Norway | -246 | 47 | 1741 | 1987 |
| m023_group_k | Uzbekistan | Colombia | -244 | 31 | 1822 | 2066 |
| m045_group_k | Portugal | Uzbekistan | 240 | -30 | 2062 | 1822 |
| m035_group_f | Netherlands | Sweden | 236 | -41 | 2011 | 1775 |
| m024_group_l | Ghana | Panama | -236 | 61 | 1625 | 1861 |
| m067_group_l | Panama | England | -233 | 28 | 1861 | 2094 |

## Largest Lambda Gaps
| fixture_id | model_variant | team_a | team_b | lambda_a | lambda_b | lambda_gap_abs | p_team_a_win | p_team_b_win |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| m067_group_l | baseline_v2 | Panama | England | 0.6780564153123428 | 2.157903842738889 | 1.479847427426546 | 0.1034236184321475 | 0.7150807194295902 |
| m014_group_h | baseline_v2 | Spain | Cape Verde | 2.0754432612822984 | 0.5993571832613653 | 1.476086078020933 | 0.7195232920485166 | 0.095173873866448 |
| m039_group_h | baseline_v2 | Spain | Saudi Arabia | 2.106413012211645 | 0.6680068331625874 | 1.4384061790490574 | 0.7080900003093387 | 0.1055820485003297 |
| m049_group_c | baseline_v2 | Scotland | Brazil | 0.6348961414025901 | 2.013599848115124 | 1.378703706712534 | 0.1066649966049722 | 0.6987540111234095 |
| m067_group_l | baseline_v1 | Panama | England | 0.7104016347928958 | 2.059652557841908 | 1.3492509230490124 | 0.1174939559859106 | 0.6886468529480488 |
| m029_group_c | baseline_v2 | Brazil | Haiti | 2.185905808482437 | 0.917365613908618 | 1.268540194573819 | 0.6628163909603851 | 0.1456728847043168 |
| m049_group_c | baseline_v1 | Scotland | Brazil | 0.6631899359158291 | 1.9276932665326056 | 1.2645033306167766 | 0.1196090529602238 | 0.6742709829003738 |
| m030_group_c | baseline_v2 | Scotland | Morocco | 0.5179344576316802 | 1.7475249021901262 | 1.229590444558446 | 0.1040740657761681 | 0.6746914124366591 |
| m014_group_h | baseline_v1 | Spain | Cape Verde | 1.8514604327434363 | 0.6718651963076092 | 1.179595236435827 | 0.6559385706041142 | 0.1284541404532336 |
| m030_group_c | baseline_v1 | Scotland | Morocco | 0.5317900159616317 | 1.7019938984318963 | 1.1702038824702647 | 0.1110348859611463 | 0.6606108421627481 |
| m003_group_b | baseline_v2 | Canada | Bosnia and Herzegovina | 2.0273850297366995 | 0.8645152471234682 | 1.1628697826132313 | 0.6441280642938683 | 0.151302236120294 |
| m057_group_d | baseline_v1 | Paraguay | Australia | 0.590474965824564 | 1.7429036450524205 | 1.1524286792278564 | 0.1206866433006079 | 0.6537438121985086 |
| m039_group_h | baseline_v1 | Spain | Saudi Arabia | 1.8938021098426976 | 0.7430017520346113 | 1.1508003578080863 | 0.6465989420910541 | 0.139585032029385 |
| m050_group_c | baseline_v2 | Morocco | Haiti | 1.8970625359059436 | 0.7483669071291902 | 1.1486956287767534 | 0.6459227084298543 | 0.1404035397849757 |
| m057_group_d | baseline_v2 | Paraguay | Australia | 0.5922490505185154 | 1.7376827693464785 | 1.145433718827963 | 0.1215705828497238 | 0.652081054666119 |
| m048_group_l | baseline_v2 | England | Ghana | 1.7205938055410657 | 0.5810277326742697 | 1.139566072866796 | 0.651262796278305 | 0.1206041882809828 |
| m004_group_d | baseline_v1 | United States | Paraguay | 1.7776805101635345 | 0.6493630057715326 | 1.128317504392002 | 0.6456864131928971 | 0.1306151990311587 |
| m004_group_d | baseline_v2 | United States | Paraguay | 1.7463177536921597 | 0.6610251524618895 | 1.0852926012302702 | 0.6354866859871866 | 0.1363643325963581 |
| m059_group_f | baseline_v2 | Japan | Sweden | 2.017686300084033 | 0.9484580311886036 | 1.0692282688954293 | 0.621764249249644 | 0.1696998994701286 |
| m029_group_c | baseline_v1 | Brazil | Haiti | 2.036087960381745 | 0.9848665003494924 | 1.0512214600322527 | 0.6168789061407721 | 0.1751806127039724 |
| m070_group_j | baseline_v2 | Jordan | Argentina | 0.6726610374479431 | 1.7092427216608483 | 1.0365816842129052 | 0.1428779411774008 | 0.6238192558046901 |
| m003_group_b | baseline_v1 | Canada | Bosnia and Herzegovina | 1.928122631986383 | 0.9090216778336228 | 1.0191009541527603 | 0.6123402305832198 | 0.1715770640665914 |
| m050_group_c | baseline_v1 | Morocco | Haiti | 1.7976974580990788 | 0.7897317850845754 | 1.0079656730145032 | 0.6134492512827646 | 0.1601178800546761 |
| m066_group_h | baseline_v2 | Uruguay | Spain | 0.7829998644733319 | 1.7516222095526055 | 0.9686223450792736 | 0.1638377053911333 | 0.6046344322440566 |
| m059_group_f | baseline_v1 | Japan | Sweden | 1.931219095001758 | 0.990923702384052 | 0.940295392617706 | 0.5931012005673321 | 0.1889828314975472 |
| m026_group_b | baseline_v2 | Switzerland | Bosnia and Herzegovina | 1.8638818254508 | 0.9293917886309404 | 0.9344900368198596 | 0.5932277523600646 | 0.1837061431687854 |
| m021_group_k | baseline_v2 | Portugal | Democratic Republic of the Congo | 1.5998280776336071 | 0.6689989434129862 | 0.930829134220621 | 0.5985087603838053 | 0.1539650062856449 |
| m048_group_l | baseline_v1 | England | Ghana | 1.5665401587053007 | 0.6381660324068243 | 0.9283741262984764 | 0.5986244896833245 | 0.1500263622155185 |
| m064_group_g | baseline_v2 | New Zealand | Belgium | 1.0200921072796665 | 1.937208567562793 | 0.9171164602831265 | 0.1945938551570369 | 0.5874133260386385 |
| m027_group_b | baseline_v2 | Canada | Qatar | 1.9318407954132 | 1.0235708294439896 | 0.9082699659692104 | 0.5854110750172521 | 0.1960301685324033 |
