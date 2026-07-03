# Feature Redundancy Audit

- correlation threshold: `0.80`
- rolling rows: `3660`
- index rows: `193`

## Highly Correlated Feature Pairs

| feature_a | feature_b | correlation |
| --- | --- | --- |
| pressure_coverage_rate | sportmonks_coverage_score | 0.831 |

## Features That Should Not Be Summed Directly

- `goals_for_per_match`, `xg_for_per_match`, `shots_for_per_match`, and `shots_on_target_for_per_match` overlap as attacking output/creation signals.
- `goals_against_per_match`, `xg_against_per_match`, shots against, and shots-on-target against overlap as defensive outcome/prevention signals.
- Pressure should remain separate from shots/xG because it can describe territory and tempo rather than direct shot quality.

## Raw Feature To Index Map

- `attack_creation_score`: `xg_for_per_match`, `shots_for_per_match`, `shots_on_target_for_per_match`
- `attack_finishing_score`: `goals_for_per_match - xg_for_per_match`
- `defense_prevention_score`: `xg_against_per_match`, `shots_against_per_match`, `shots_on_target_against_per_match`
- `defense_outcome_score`: `goals_against_per_match`
- `pressure_score`: `pressure_for_per_match - pressure_against_per_match`
- `form_score`: `goals_for_per_match - goals_against_per_match`
- `rating_prior_score`: `fixture rating/Elo prior when available`

## Missingness By Feature

- `shots_for_per_match`: `1.000`
- `shots_against_per_match`: `1.000`
- `shots_on_target_against_per_match`: `1.000`
- `shots_on_target_for_per_match`: `1.000`
- `xg_for_per_match`: `0.745`
- `xg_against_per_match`: `0.745`
- `goals_against_per_match`: `0.053`
- `goals_for_per_match`: `0.053`
- `pressure_coverage_rate`: `0.053`
- `sportmonks_coverage_score`: `0.053`

## Coverage By Feature

- `xg_coverage_rate`: `0.223`
- `data_coverage_score`: `0.767`
- `pressure_coverage_rate`: `0.809`
- `lineup_coverage_rate`: `0.931`

## Recommendation

Use the index columns as primary model inputs. Treat raw goals/xG/shots/SOT columns as diagnostic or fallback signals, not additive terms in the same formula.
