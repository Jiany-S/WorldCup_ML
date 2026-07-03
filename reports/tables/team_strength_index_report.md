# Team Strength Indexes

Experimental only. These indexes do not replace `baseline_v2`.

- teams: `193`
- median confidence: `0.930`
- teams with xG unavailable: `106`

## Top Attack Teams

| team_name | overall_attack_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Türkiye | 0.3735 | 44 | 0.9860 |
| Czech Republic | 0.3192 | 42 | 0.9720 |
| Sweden | 0.3127 | 41 | 0.9860 |
| Côte d'Ivoire | 0.3019 | 56 | 0.9580 |
| Slovakia | 0.2901 | 12 | 1.0000 |
| Algeria | 0.2371 | 59 | 0.9720 |
| Denmark | 0.2173 | 24 | 1.0000 |
| Belgium | 0.1946 | 45 | 0.9580 |
| France | 0.1946 | 51 | 0.9580 |
| Portugal | 0.1946 | 53 | 0.9580 |

## Top Defense Teams

| team_name | overall_defense_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Egypt | 0.4492 | 56 | 0.9580 |
| Austria | 0.4431 | 42 | 0.9720 |
| Türkiye | 0.4391 | 44 | 0.9860 |
| England | 0.4391 | 50 | 0.9580 |
| Nigeria | 0.4308 | 24 | 0.9580 |
| Haiti | 0.4294 | 37 | 0.9580 |
| Congo DR | 0.4107 | 57 | 0.9160 |
| Algeria | 0.3852 | 59 | 0.9720 |
| Spain | 0.3765 | 51 | 0.9580 |
| Honduras | 0.3700 | 23 | 0.9580 |

## Top Pressure Teams

| team_name | pressure_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Germany | 4.7276 | 38 | 0.9580 |
| Portugal | 4.7276 | 53 | 0.9580 |
| Spain | 4.7276 | 51 | 0.9580 |
| England | 4.7276 | 50 | 0.9580 |
| Belgium | 4.5437 | 45 | 0.9580 |
| France | 4.3635 | 51 | 0.9580 |
| Colombia | 4.1964 | 40 | 0.9300 |
| Czech Republic | 4.1895 | 42 | 0.9720 |
| Argentina | 3.9316 | 46 | 0.9300 |
| Ecuador | 3.7170 | 42 | 0.9300 |

## Top Form Teams

| team_name | form_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Argentina | 3.5872 | 46 | 0.9300 |
| Morocco | 3.5332 | 69 | 0.9160 |
| Germany | 3.3924 | 38 | 0.9580 |
| Belgium | 3.3924 | 45 | 0.9580 |
| Portugal | 3.3924 | 53 | 0.9580 |
| Algeria | 3.2780 | 59 | 0.9720 |
| Czech Republic | 3.2780 | 42 | 0.9720 |
| Côte d'Ivoire | 3.2308 | 56 | 0.9580 |
| France | 3.2308 | 51 | 0.9580 |
| Norway | 3.2308 | 38 | 0.9580 |

## Most Balanced Teams

| team_name | overall_team_strength_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Germany | 1.0341 | 38 | 0.9580 |
| Portugal | 1.0256 | 53 | 0.9580 |
| Belgium | 1.0239 | 45 | 0.9580 |
| Czech Republic | 1.0040 | 42 | 0.9720 |
| Spain | 0.9984 | 51 | 0.9580 |
| France | 0.9701 | 51 | 0.9580 |
| Argentina | 0.8833 | 46 | 0.9300 |
| England | 0.8736 | 50 | 0.9580 |
| Türkiye | 0.8543 | 44 | 0.9860 |
| Algeria | 0.8034 | 59 | 0.9720 |

## Lowest-Confidence Teams

| team_name | score_confidence | matches_available |
| --- | --- | --- |
| Maldives | 0.0812 | 1 |
| Papua New Guinea | 0.0812 | 1 |
| Eritrea | 0.0812 | 1 |
| Nepal | 0.0812 | 1 |
| Samoa | 0.0812 | 1 |
| Sri Lanka | 0.0812 | 1 |
| Belize | 0.0812 | 1 |
| Philippines | 0.3025 | 2 |
| Singapore | 0.3025 | 2 |
| Fiji | 0.3025 | 2 |

## Method Notes

- Robust z-scores use winsorized values to reduce outlier leverage.
- Low-match and low-coverage teams are shrunk toward neutral.
- xG contributes only through covered xG rows; finishing is `goals - xG` and shrunk when xG is missing.
- Pressure is a separate index and is not summed into chance creation.
- Rating/Elo is a prior score, not copied into attack, defense, or form.
