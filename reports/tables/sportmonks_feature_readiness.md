# Sportmonks Feature Readiness

- status: `pass`
- pass gate: `True`
- fixture coverage: `1.0000`
- rolling rows: `2`
- rolling rows with prior matches: `0`
- usable predictive families: `lineups_and_minutes, pressure, team_match_statistics, team_xg`

This gate is diagnostic. Low coverage should not fail the repo, but it means Sportmonks should not materially affect predictions yet.

## Feature Readiness

| feature_family | source_table | rows | fixture_coverage_rate | team_coverage_rate | usable_for_modeling | leakage_safe_if_rolled | notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fixtures_and_scores | fixtures | 1 | 1.0 | 1.0 | True | True | available; roll by prior matches before modeling |
| team_match_statistics | fixture_statistics | 76 | 1.0 | 1.0 | True | True | available; roll by prior matches before modeling |
| lineups_and_minutes | lineups | 36 | 1.0 | 1.0 | True | True | available; roll by prior matches before modeling |
| team_xg | xg_team | 2 | 1.0 | 1.0 | True | True | available; roll by prior matches before modeling |
| player_xg | xg_player | 0 | 0.0 | 0.0 | False | True | missing or unavailable for current account/includes; keep optional |
| pressure | pressure | 182 | 1.0 | 1.0 | True | True | available; roll by prior matches before modeling |
| provider_coverage | provider_coverage | 6 | 0.0 | 0.0 | True | False | available; roll by prior matches before modeling |

## Team-Match Coverage

| metric | rows | covered_rows | coverage_rate | notes |
| --- | --- | --- | --- | --- |
| statistics | 2 | 2 | 1.0 | available |
| lineups | 2 | 2 | 1.0 | available |
| xg | 2 | 2 | 1.0 | available |
| pressure | 2 | 2 | 1.0 | available |
