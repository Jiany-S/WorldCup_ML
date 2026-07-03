# Team Strength Backtest

Experimental time-split backtest. No replacement claim is made unless metrics support it.

## Average Metrics

| model_variant | n_predictions | log_loss | brier_score | mean_absolute_goal_error |
| --- | --- | --- | --- | --- |
| baseline_v2 | 1997 | 0.951990 | 0.556048 | 1.004587 |
| calibrated_ensemble_v1 | 1997 | 0.970403 | 0.577185 | 1.020540 |
| sportmonks_enriched_v1 | 1997 | 0.951990 | 0.556048 | 1.004587 |
| team_strength_v1_fixed | 1997 | 0.986075 | 0.565151 | 1.066315 |
| team_strength_v1_learned | 1997 | 1.023224 | 0.580386 | 1.107958 |

## Split Metrics

| model_variant | split_date | n_predictions | log_loss | brier_score | mean_absolute_goal_error | exact_score_accuracy | favorite_win_rate | upset_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v2 | 2024-01-01 | 1213 | 0.964330 | 0.565947 | 1.040303 | 0.110470 | 0.577906 | 0.182193 |
| sportmonks_enriched_v1 | 2024-01-01 | 1213 | 0.964330 | 0.565947 | 1.040303 | 0.110470 | 0.577906 | 0.182193 |
| team_strength_v1_fixed | 2024-01-01 | 1213 | 0.991683 | 0.575128 | 1.082457 | 0.101401 | 0.569662 | 0.190437 |
| team_strength_v1_learned | 2024-01-01 | 1213 | 1.037691 | 0.592572 | 1.141291 | 0.097279 | 0.568013 | 0.192086 |
| calibrated_ensemble_v1 | 2024-01-01 | 1213 | 0.978354 | 0.582438 | 1.047761 | 0.098104 | 0.575433 | 0.184666 |
| baseline_v2 | 2025-01-01 | 633 | 0.948843 | 0.551505 | 1.048187 | 0.082148 | 0.587678 | 0.181675 |
| sportmonks_enriched_v1 | 2025-01-01 | 633 | 0.948843 | 0.551505 | 1.048187 | 0.082148 | 0.587678 | 0.181675 |
| team_strength_v1_fixed | 2025-01-01 | 633 | 1.008631 | 0.565303 | 1.147307 | 0.090047 | 0.598736 | 0.170616 |
| team_strength_v1_learned | 2025-01-01 | 633 | 1.042743 | 0.576974 | 1.193091 | 0.096367 | 0.586098 | 0.183254 |
| calibrated_ensemble_v1 | 2025-01-01 | 633 | 0.958418 | 0.568980 | 1.048743 | 0.080569 | 0.590837 | 0.178515 |
| baseline_v2 | 2026-01-01 | 151 | 0.942796 | 0.550692 | 0.925271 | 0.099338 | 0.569536 | 0.185430 |
| sportmonks_enriched_v1 | 2026-01-01 | 151 | 0.942796 | 0.550692 | 0.925271 | 0.099338 | 0.569536 | 0.185430 |
| team_strength_v1_fixed | 2026-01-01 | 151 | 0.957911 | 0.555022 | 0.969181 | 0.079470 | 0.569536 | 0.185430 |
| team_strength_v1_learned | 2026-01-01 | 151 | 0.989238 | 0.571611 | 0.989491 | 0.086093 | 0.562914 | 0.192053 |
| calibrated_ensemble_v1 | 2026-01-01 | 151 | 0.974437 | 0.580137 | 0.965115 | 0.099338 | 0.609272 | 0.145695 |

Best average log loss: `baseline_v2`. Beats baseline_v2: `False`.