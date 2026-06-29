# Dynamic V1 Design

`dynamic_v1` is a deterministic, fast World Cup prediction engine. It is a new model variant and does not replace `baseline_v1` or `baseline_v2`.

## Inputs

Required:

- Historical match features/results with `date`, `team_a`, `team_b`, `goals_a`, `goals_b`.
- Fixture rows with `team_a`, `team_b`, `stage`, `group` for group-stage fixtures, and `neutral_site`.

Optional:

- Rated fixture or match features with `rating_a`/`rating_b`, `rating_rank_a`/`rating_rank_b`, or `team_a_rating`/`team_b_rating`.
- Team event/xG features with `xg_for_per90`, `xg_against_per90`, `shots_for_per90`, `shots_against_per90`, and `event_source_coverage_score`.
- Existing rolling-form columns.

If optional data is missing, the engine falls back to goals, results, and fitted baseline rates.

## Team Static Strength

The static team strength table contains:

- `team`
- `rating`
- `rating_rank`
- `rating_percentile`
- optional `group` and coverage indicators when available

Higher `rating`, `rating_percentile`, and derived scores mean stronger teams. Rating ranks are inverted before scoring because lower rank numbers are better.

## Dynamic Pre-Match State

`build_dynamic_team_state` emits one row per team:

- `attack_score`
- `defense_score`
- `finishing_score`
- `chance_creation_score`
- `chance_prevention_score`
- `shot_volume_score`
- `tempo_score`
- `form_score`
- `rating_score`
- `overall_strength_score`
- `uncertainty_score`
- `event_coverage_score`
- `state_source`

Scores are robust percentile-like values on `[0, 1]` where higher means better, except `uncertainty_score`, where higher means less reliable data.

## Leakage Rules

All state rows are computed using matches and optional event rows at or before `as_of_date`. Future rows are filtered out before aggregation.

## Fallback Behavior

- Missing xG/event features: use goals, shots if present, ratings, and results.
- Missing ratings: use goals/form/xG when available.
- Missing history for a team: use global neutral defaults and high uncertainty.
- Missing dynamic context during generated knockout simulation: hydrate from latest fitted team states.

## Dynamic State Equations

Scores use robust ranks and clipped weighted blends:

- `attack_score`: goals for, xG for, shot volume, and rating.
- `defense_score`: inverted goals against, xG against, shots against, and rating.
- `chance_creation_score`: xG for and shot volume.
- `chance_prevention_score`: inverted xG against and shots against.
- `form_score`: recent points and goal difference.
- `overall_strength_score`: weighted rating, form, xG, and coverage-aware components.
- `uncertainty_score`: high when match count or event coverage is low.

## Match Context

Dynamic fixture hydration attaches side-specific team state columns plus edge columns:

- attack/defense/chance/form/rating/overall/uncertainty/event coverage
- `dynamic_attack_edge`
- `dynamic_defense_edge`
- `chance_creation_edge`
- `chance_prevention_edge`
- `form_edge`
- `rating_edge`
- `overall_strength_edge`
- `uncertainty_edge`
- `event_coverage_edge`

## Dynamic Model

`DynamicStrengthModel` combines:

- fitted baseline scoring/conceding rates,
- dynamic attack and defense scores,
- rating and form edges,
- xG/chance creation and prevention when coverage allows,
- uncertainty shrinkage,
- conservative clipping.

It emits `lambda_a`, `lambda_b`, outcome probabilities, and diagnostics including dynamic log adjustments and whether xG context was used.

## In-Game Simulation

`simulate_dynamic_match` simulates 90 minutes in configurable chunks. It converts pre-match rates into per-chunk scoring intensities and applies transparent score-state effects:

- trailing teams take more attacking risk late,
- leading teams become more conservative,
- fatigue slightly changes late-game tempo,
- knockout draws can proceed through extra time and strength-weighted penalties.

Generated summaries include goals, approximate xG, shots, shots on target, dominance, winner/loser, and state update payloads.

## Tournament Updates

`TournamentDynamicState` stores per-simulation team state. After each simulated match, current simulation state can be updated from simulated goals, xG, shots, and dominance. Updates are clipped and simulation-local only; they never modify fitted global model state.

## Outputs

Dynamic configs write to dynamic-specific output directories by default:

- `data/processed/dynamic/final_stage_rates.csv`
- `data/processed/dynamic/final_champion_rates.csv`
- `data/processed/dynamic/final_simulation_diagnostics.csv`
- `reports/tables/dynamic/...`

Diagnostics add:

- `data/processed/dynamic_team_state_snapshot.csv`
- `data/processed/dynamic_fixture_predictions.csv`
- `data/processed/dynamic_feature_contributions.csv`
- `reports/tables/dynamic_model_diagnostics.md`

## Validation Checks

- Required columns exist.
- Probabilities sum to 1.
- Rates are positive and clipped.
- Dynamic context hydrates generated knockout rows.
- Missing xG/event data falls back safely.
- Baseline simulations remain unchanged when dynamic flags are false.
- Exactly one champion per simulation.

## Known Limitations

- This is not a player-level model.
- xG features are provider-coverage dependent and optional.
- In-game simulation is a transparent approximation, not an event-by-event tactical model.
- Default weights are conservative and not tuned to force expected champion ordering.
