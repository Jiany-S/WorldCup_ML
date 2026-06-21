# Model Assumptions

## Baseline Poisson

- Team scoring rates can be summarized by historical attack and defense strengths.
- Goals are conditionally Poisson.
- Unknown teams use explicit fallback strengths.
- Neutral-site fixtures remove home/team-A advantage.

## Feature-Aware Baseline

- Rolling form, defensive form, ratings, and ranking edges can shift log score rates.
- Missing optional features imply no feature adjustment.
- Feature weights are heuristic Sprint 2 defaults, not optimized final coefficients.

## Static Bayesian Poisson

- Team attack and defense effects are static over the training window.
- Priors regularize team effects toward zero.
- Posterior expected-goal draws represent parameter uncertainty for fixture-level rates.
- Optional covariates share the same feature contracts as the baseline v2 model.

## Dynamic Bayesian Team Model

- Team attack and defense effects evolve by time period.
- Sprint 4 defaults use monthly periods.
- Attack and defense effects are centered by period for identifiability.
- Gaussian random-walk priors encode gradual strength changes.
- Smoke defaults are intentionally small and not final-report calibration settings.
- Report defaults in `configs/bayesian_dynamic_report.yaml` are larger than smoke settings but still moderate; increase draws, tuning, chains, and simulation count when runtime allows.

## Tournament Simulation

- Group-stage matches sample goals from model score rates or fixture predictions.
- Knockout matches include regular time, extra time, and penalties.
- Posterior-draw group simulations use fixture-level draw rates.
- Generated knockout matchups may require posterior-mean fallback rates because not every possible matchup has fixture-level posterior draws.

## Known Limitations

- Current sample data is too small for credible final predictions.
- Player availability, injuries, squad quality, market odds, and tactical data are not modeled.
- Bayesian models are optional MVPs and need stronger data/calibration for final claims.
- Placeholder fixtures are only for smoke testing.
- Credible final predictions require real fixture inputs; the report config disables placeholder fallback.
- Smoke configs have plots disabled and do not require `matplotlib`.
- Report figures require optional `matplotlib` via `requirements-report.txt`.
- `scripts/validate_final_inputs.py` checks report-mode fixture and match-feature inputs before expensive model runs.
