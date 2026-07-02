# Team Strength Indexes

Experimental only. These indexes do not replace `baseline_v2`.

- teams: `193`
- median confidence: `0.930`
- teams with xG unavailable: `106`

## Top Attack Teams

| team_name | overall_attack_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Spain | 0.0757 | 51 | 0.9580 |
| Belgium | 0.0757 | 45 | 0.9580 |
| Portugal | 0.0757 | 53 | 0.9580 |
| Croatia | 0.0757 | 50 | 0.9580 |
| France | 0.0757 | 51 | 0.9580 |
| Curacao | 0.0707 | 33 | 0.9580 |
| Germany | 0.0661 | 38 | 0.9580 |
| Netherlands | 0.0592 | 51 | 0.9580 |
| Congo DR | 0.0573 | 57 | 0.9160 |
| Norway | 0.0561 | 38 | 0.9580 |

## Top Defense Teams

| team_name | overall_defense_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Austria | 0.1085 | 42 | 0.9720 |
| Nigeria | 0.1058 | 24 | 0.9580 |
| Côte d'Ivoire | 0.0805 | 56 | 0.9580 |
| France | 0.0768 | 51 | 0.9580 |
| Belgium | 0.0768 | 45 | 0.9580 |
| Egypt | 0.0768 | 56 | 0.9580 |
| Switzerland | 0.0734 | 49 | 0.9580 |
| Slovenia | 0.0720 | 18 | 0.9860 |
| Congo DR | 0.0702 | 57 | 0.9160 |
| Trinidad and Tobago | 0.0683 | 14 | 0.9580 |

## Top Pressure Teams

| team_name | pressure_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Spain | 4.7276 | 51 | 0.9580 |
| Germany | 4.7276 | 38 | 0.9580 |
| England | 4.7276 | 50 | 0.9580 |
| Portugal | 4.7276 | 53 | 0.9580 |
| Belgium | 4.5437 | 45 | 0.9580 |
| France | 4.3635 | 51 | 0.9580 |
| Colombia | 4.1964 | 40 | 0.9300 |
| Czech Republic | 4.1895 | 42 | 0.9720 |
| Argentina | 3.9316 | 46 | 0.9300 |
| Ecuador | 3.7170 | 42 | 0.9300 |

## Top Form Teams

| team_name | form_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Spain | 0.0000 | 51 | 0.9580 |
| Germany | 0.0000 | 38 | 0.9580 |
| England | 0.0000 | 50 | 0.9580 |
| Portugal | 0.0000 | 53 | 0.9580 |
| Belgium | 0.0000 | 45 | 0.9580 |
| France | 0.0000 | 51 | 0.9580 |
| Czech Republic | 0.0000 | 42 | 0.9720 |
| Colombia | 0.0000 | 40 | 0.9300 |
| Croatia | 0.0000 | 50 | 0.9580 |
| Argentina | 0.0000 | 46 | 0.9300 |

## Most Balanced Teams

| team_name | overall_team_strength_score | matches_available | score_confidence |
| --- | --- | --- | --- |
| Spain | 0.5849 | 51 | 0.9580 |
| Germany | 0.5822 | 38 | 0.9580 |
| England | 0.5743 | 50 | 0.9580 |
| Portugal | 0.5737 | 53 | 0.9580 |
| Belgium | 0.5720 | 45 | 0.9580 |
| France | 0.5513 | 51 | 0.9580 |
| Czech Republic | 0.5207 | 42 | 0.9720 |
| Colombia | 0.4683 | 40 | 0.9300 |
| Croatia | 0.4457 | 50 | 0.9580 |
| Argentina | 0.4388 | 46 | 0.9300 |

## Lowest-Confidence Teams

| team_name | score_confidence | matches_available |
| --- | --- | --- |
| Samoa | 0.0812 | 1 |
| Sri Lanka | 0.0812 | 1 |
| Nepal | 0.0812 | 1 |
| Belize | 0.0812 | 1 |
| Eritrea | 0.0812 | 1 |
| Maldives | 0.0812 | 1 |
| Papua New Guinea | 0.0812 | 1 |
| Philippines | 0.3025 | 2 |
| Singapore | 0.3025 | 2 |
| Fiji | 0.3025 | 2 |

## Method Notes

- Robust z-scores use winsorized values to reduce outlier leverage.
- Low-match and low-coverage teams are shrunk toward neutral.
- xG contributes only through covered xG rows; finishing is `goals - xG` and shrunk when xG is missing.
- Pressure is a separate index and is not summed into chance creation.
- Rating/Elo is a prior score, not copied into attack, defense, or form.
