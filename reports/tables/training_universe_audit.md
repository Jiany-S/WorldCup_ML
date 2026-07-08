# Training Universe Audit

Final-model training data is filtered and weighted before fitting. No bookmaker, betting-market, implied-odds, or odds-derived fields are used.

## Summary

| metric                                                                     |   value |
|:---------------------------------------------------------------------------|--------:|
| rows_before_filtering                                                      |    9952 |
| rows_after_filtering                                                       |    9655 |
| rows_filtered                                                              |     297 |
| teams_included                                                             |     239 |
| teams_excluded                                                             |      55 |
| excluded_low_relevance_competition                                         |      51 |
| excluded_non_fifa_or_alternative_federation_team                           |      63 |
| excluded_non_fifa_or_alternative_federation_team;low_relevance_competition |     183 |

## Excluded Rows by Reason

| reason                                                            |   rows |
|:------------------------------------------------------------------|-------:|
| non_fifa_or_alternative_federation_team;low_relevance_competition |    183 |
| non_fifa_or_alternative_federation_team                           |     63 |
| low_relevance_competition                                         |     51 |

## Teams With Low Included Sample

| team                    |   total_matches |   included_matches |   excluded_matches |
|:------------------------|----------------:|-------------------:|-------------------:|
| Abkhazia                |              23 |                  0 |                 23 |
| Alderney                |              13 |                  0 |                 13 |
| Artsakh                 |               5 |                  0 |                  5 |
| Aymara                  |               2 |                  0 |                  2 |
| Barawa                  |              12 |                  0 |                 12 |
| Biafra                  |               3 |                  0 |                  3 |
| Cascadia                |               7 |                  0 |                  7 |
| Chagos Islands          |              11 |                  0 |                 11 |
| Chameria                |               7 |                  0 |                  7 |
| Ellan Vannin            |               9 |                  0 |                  9 |
| Falkland Islands        |               8 |                  0 |                  8 |
| Franconia               |               1 |                  0 |                  1 |
| Frøya                   |              11 |                  0 |                 11 |
| Gotland                 |               4 |                  0 |                  4 |
| Gozo                    |               7 |                  0 |                  7 |
| Greenland               |               9 |                  0 |                  9 |
| Guernsey                |              22 |                  0 |                 22 |
| Hitra                   |              11 |                  0 |                 11 |
| Hmong                   |               3 |                  0 |                  3 |
| Iraqi Kurdistan         |               5 |                  0 |                  5 |
| Isle of Man             |              18 |                  0 |                 18 |
| Isle of Wight           |               4 |                  0 |                  4 |
| Jersey                  |              27 |                  0 |                 27 |
| Kabylia                 |               6 |                  0 |                  6 |
| Kernow                  |               2 |                  0 |                  2 |
| Kárpátalja              |              11 |                  0 |                 11 |
| Mapuche                 |               2 |                  0 |                  2 |
| Matabeleland            |               8 |                  0 |                  8 |
| Maule Sur               |               2 |                  0 |                  2 |
| Mayotte                 |               7 |                  0 |                  7 |
| Menorca                 |               9 |                  0 |                  9 |
| Northern Cyprus         |              16 |                  0 |                 16 |
| Padania                 |              22 |                  0 |                 22 |
| Panjab                  |              16 |                  0 |                 16 |
| Parishes of Jersey      |               3 |                  0 |                  3 |
| Raetia                  |              12 |                  0 |                 12 |
| Romani people           |               2 |                  0 |                  2 |
| Ryūkyū                  |               1 |                  0 |                  1 |
| Réunion                 |               9 |                  0 |                  9 |
| Saare County            |               4 |                  0 |                  4 |
| Shetland                |              15 |                  0 |                 15 |
| Somaliland              |               5 |                  0 |                  5 |
| Surrey                  |               1 |                  0 |                  1 |
| Székely Land            |              23 |                  0 |                 23 |
| Sápmi                   |              11 |                  0 |                 11 |
| Tamil Eelam             |              17 |                  0 |                 17 |
| Tibet                   |              10 |                  0 |                 10 |
| Ticino                  |               2 |                  0 |                  2 |
| Two Sicilies            |               2 |                  0 |                  2 |
| United Koreans in Japan |              12 |                  0 |                 12 |