# Team Strength Backtest

Experimental time-split backtest. No replacement claim is made unless metrics support it.

## Average Metrics

| model_variant | n_predictions | log_loss | brier_score | mean_absolute_goal_error |
| --- | --- | --- | --- | --- |
| baseline_v2 | 1997 | 0.951990 | 0.556048 | 1.004587 |
| sportmonks_enriched_v1 | 1997 | 0.951990 | 0.556048 | 1.004587 |
| team_strength_v1_fixed | 1997 | 0.992657 | 0.567581 | 1.075072 |
| team_strength_v1_learned | 1997 | 1.025345 | 0.581369 | 1.109078 |

## Split Metrics

| model_variant | split_date | n_predictions | log_loss | brier_score | mean_absolute_goal_error | exact_score_accuracy | favorite_win_rate | upset_rate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_v2 | 2024-01-01 | 1213 | 0.964330 | 0.565947 | 1.040303 | 0.110470 | 0.577906 | 0.182193 |
| sportmonks_enriched_v1 | 2024-01-01 | 1213 | 0.964330 | 0.565947 | 1.040303 | 0.110470 | 0.577906 | 0.182193 |
| team_strength_v1_fixed | 2024-01-01 | 1213 | 0.994293 | 0.576149 | 1.083673 | 0.103050 | 0.569662 | 0.190437 |
| team_strength_v1_learned | 2024-01-01 | 1213 | 1.036898 | 0.592412 | 1.137615 | 0.098928 | 0.567189 | 0.192910 |
| baseline_v2 | 2025-01-01 | 633 | 0.948843 | 0.551505 | 1.048187 | 0.082148 | 0.587678 | 0.181675 |
| sportmonks_enriched_v1 | 2025-01-01 | 633 | 0.948843 | 0.551505 | 1.048187 | 0.082148 | 0.587678 | 0.181675 |
| team_strength_v1_fixed | 2025-01-01 | 633 | 1.017054 | 0.567934 | 1.158857 | 0.094787 | 0.601896 | 0.167457 |
| team_strength_v1_learned | 2025-01-01 | 633 | 1.044159 | 0.577618 | 1.193985 | 0.099526 | 0.586098 | 0.183254 |
| baseline_v2 | 2026-01-01 | 151 | 0.942796 | 0.550692 | 0.925271 | 0.099338 | 0.569536 | 0.185430 |
| sportmonks_enriched_v1 | 2026-01-01 | 151 | 0.942796 | 0.550692 | 0.925271 | 0.099338 | 0.569536 | 0.185430 |
| team_strength_v1_fixed | 2026-01-01 | 151 | 0.966625 | 0.558661 | 0.982685 | 0.079470 | 0.569536 | 0.185430 |
| team_strength_v1_learned | 2026-01-01 | 151 | 0.994977 | 0.574077 | 0.995634 | 0.086093 | 0.562914 | 0.192053 |

Best average log loss: `baseline_v2`. Beats baseline_v2: `False`.