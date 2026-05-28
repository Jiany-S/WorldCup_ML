# Sprint 2 Plan

## 1. Current Repo State

### What Sprint 1 Completed Well

- Established a package-first layout under `src/wc26/`, with notebooks kept as thin wrappers rather than the source of truth.
- Added canonical match validation in `src/wc26/schemas/match.py`, including team names, dates, scored outcomes, neutral-site flag, venue/stage/source fields, and source match identifiers.
- Implemented OpenFootball-style CSV ingestion in `src/wc26/ingestion/openfootball.py`.
- Implemented StatsBomb match metadata ingestion in `src/wc26/ingestion/statsbomb.py`; raw event ingestion is explicitly not part of Sprint 1.
- Centralized team-name harmonization in `src/wc26/ingestion/harmonize.py`.
- Added rolling goal-form features in `src/wc26/features/rolling_form.py` and compact match-level feature output in `src/wc26/features/match_features.py`.
- Added a replaceable baseline Poisson model in `src/wc26/models/baseline.py`.
- Added lightweight holdout evaluation helpers in `src/wc26/models/evaluation.py`.
- Implemented 2026 tournament rules, group ranking, best-third advancement, official third-place allocation, knockout bracket progression, extra time, and penalties in `src/wc26/simulation/`.
- Added CLI scripts with config-driven defaults under `scripts/`.
- Added artifact metadata sidecars via `src/wc26/utils/artifacts.py`.
- Added Sprint 1 docs for data contracts, storage strategy, and artifact conventions under `docs/`.
- Added synthetic fast tests for ingestion, schemas, baseline behavior, rules, simulation, CLI parsing, artifacts, and smoke pipeline behavior.

### What Is Missing For Sprint 2

- A modeling-ready long table where each match contributes one row per team.
- Explicit table contracts for `team_match_long`, `team_state_features`, `fixture_prediction_input`, `model_predictions`, and `simulation_outputs`.
- Historical international match dataset contract beyond the small sample.
- Rating/ranking covariate ingestion contract and merge strategy.
- 2026 fixture/group/venue config contract suitable for replacing placeholder groups.
- Opponent-adjusted rolling features and recency-weighted features.
- Feature leakage validation utilities.
- A common model interface/protocol decoupled from `BaselinePoissonModel`.
- A feature-aware baseline v2 that consumes engineered feature rows without becoming the final Bayesian model.
- Backtesting/evaluation harness beyond a simple trailing holdout split.
- Calibration diagnostics and tournament-level sanity checks.
- Simulation interface support for fixture-level context and future posterior draws.
- Clear Colab workflow guidance that keeps implementation in `src/`.

### Natural Extension Points

- `src/wc26/ingestion/`
  - Add small loaders/contracts for rating/ranking covariates and configurable 2026 fixtures.
  - Keep team harmonization centralized in `harmonize.py`.
  - Keep raw StatsBomb event ingestion optional and isolated behind a future module.
- `src/wc26/features/`
  - Add `team_match_long.py` for match-to-team-row transformation.
  - Extend rolling features through new modules instead of bloating `rolling_form.py`.
  - Add feature validation/leakage checks as small utilities.
- `src/wc26/models/`
  - Add a model protocol/interface module.
  - Add a feature-aware baseline v2 module.
  - Add a Bayesian skeleton module only if scoped as an interface placeholder, not real inference.
- `src/wc26/simulation/`
  - Update simulator interfaces to depend on the model protocol and fixture context.
  - Preserve existing rules/bracket logic unless tests identify rule defects.
- `src/wc26/models/evaluation.py`
  - Extend or split into a dedicated evaluation package/module for chronological splits, tournament backtests, and calibration.
- `configs/`
  - Add small config sections for feature windows, rating source paths, fixture source paths, and evaluation splits.
- `tests/`
  - Add synthetic tests for new contracts, feature leakage checks, model protocol conformance, and simulation reproducibility.
- `docs/`
  - Update data contracts and create model/evaluation/simulation interface notes as Sprint 2 work lands.

### Parts That Should Not Be Touched Yet

- Do not replace the full tournament simulator or bracket mapping unless required by a targeted interface change.
- Do not move logic into notebooks; notebooks remain wrappers for Colab/local smoke runs.
- Do not add PyMC, NumPyro, JAX, ArviZ, xG event-processing dependencies, or paid API clients in Sprint 2.
- Do not build a production data warehouse or database.
- Do not implement a player-level model, injury model, squad embeddings, odds model, or frontend.
- Do not broadly refactor ingestion, simulation, or model code just to prepare for future work; add small modules with clear contracts.

## 2. Sprint 2 Objective

Sprint 2 should turn the Sprint 1 foundation into a modeling-ready system by defining and implementing the data, feature, model, evaluation, and simulation interfaces needed for later dynamic Bayesian modeling.

The practical target is:

- Create stable table contracts for team-level match histories, feature-ready fixtures, model predictions, and simulation outputs.
- Add a team-match long format and richer leakage-safe features.
- Add rating/ranking covariate contracts and fixture configuration contracts.
- Introduce a common match model protocol so baseline and future Bayesian models can be swapped cleanly.
- Add a feature-aware baseline v2 and a historical backtesting harness.
- Plan posterior-aware simulation without implementing the full Bayesian model.

## 3. Non-Goals

- No full dynamic Bayesian inference implementation.
- No static Bayesian production model unless limited to a small documented skeleton.
- No PyMC or NumPyro dependency in Sprint 2.
- No production data warehouse.
- No paid API integration.
- No full StatsBomb event-derived xG pipeline.
- No player-level or squad-strength production model.
- No dashboard/frontend.
- No broad refactor of the current tournament rules and bracket logic.

## 4. Proposed Data Architecture

### Sprint 2 MVP Datasets

| Dataset | Required | Contribution | Raw Location | Interim Location | Processed Location |
| --- | --- | --- | --- | --- | --- |
| Historical international match results | Yes | Model target history, goals for/against, recency, competition context | `data/raw/international_matches.csv` | `data/interim/canonical_matches.csv` | `data/processed/match_features.csv` |
| FIFA/Elo/rating-style team covariates | Yes | Pre-match team strength priors/features | `data/raw/team_ratings.csv` | `data/interim/team_ratings_canonical.csv` | `data/processed/team_state_features.csv` |
| 2026 fixtures/groups/venues | Yes | Tournament prediction fixture inputs and neutral/venue context | `configs/world_cup_2026.yaml` or `data/raw/wc26_fixtures.csv` | `data/interim/wc26_fixtures_canonical.csv` | `data/processed/fixture_prediction_input.csv` |
| Team alias map | Yes | Deterministic joins across sources | `configs/data_sources.yaml` | Not applicable | Not applicable |

### Optional Advanced Datasets

| Dataset | Sprint | Contribution | Notes |
| --- | --- | --- | --- |
| StatsBomb event data | Sprint 3+ | Event-derived shots, xG, possession/pressure aggregates | Keep optional; do not block Sprint 2. |
| Public xG aggregates | Sprint 2 P1 or Sprint 3 | Better attacking/defensive process measures | Accept if columns already exist; do not build event xG model. |
| Market odds | Sprint 3+ | Market-implied priors or calibration benchmark | Treat as separate model variant. |
| Player/squad data | Sprint 4+ | Squad strength, injuries, minutes, player availability | Avoid in Sprint 2 except placeholder contract notes. |
| Weather/travel/rest data | Sprint 3+ | Context features | Keep hooks only unless reliable data is already available. |

### Planned Tables

#### `canonical_matches`

Purpose: source-normalized match records validated by `MatchRecord`.

Expected columns:

| Column | Type | Required | Notes |
| --- | --- | --- | --- |
| `match_id` | string | Sprint 2 generated | Stable internal ID from source/date/teams if source ID absent. |
| `date` | date | Yes | Match date. |
| `competition` | string | Yes | Competition/tournament name. |
| `stage` | string nullable | No | Round/stage label. |
| `team_a` | string | Yes | Canonical team name. |
| `team_b` | string | Yes | Canonical team name. |
| `goals_a` | integer nullable | No for training rows | Both goals present or both missing. |
| `goals_b` | integer nullable | No for training rows | Both goals present or both missing. |
| `neutral_site` | boolean | Yes | Preserve source value or configured default. |
| `venue` | string nullable | No | Venue/stadium. |
| `country` | string nullable | P1 | Host country if available. |
| `source` | string nullable | No | Loader/source identifier. |
| `source_match_id` | string nullable | No | Source-system ID. |

#### `team_match_long`

Purpose: one row per team per match for team-state feature construction.

Expected columns:

| Column | Type | Required | Notes |
| --- | --- | --- | --- |
| `match_id` | string | Yes | Joins to `canonical_matches`. |
| `date` | date | Yes | Used for chronological feature construction. |
| `team` | string | Yes | Team for this row. |
| `opponent` | string | Yes | Opponent team. |
| `is_team_a` | boolean | Yes | Side indicator for reconstructing match rows. |
| `goals_for` | integer nullable | Yes for scored history | Team goals. |
| `goals_against` | integer nullable | Yes for scored history | Opponent goals. |
| `result` | string nullable | No | `win`, `draw`, `loss`; null for future fixtures. |
| `neutral_site` | boolean | Yes | Context preserved. |
| `venue` | string nullable | No | Context preserved. |
| `competition` | string | Yes | Context preserved. |
| `stage` | string nullable | No | Context preserved. |
| `match_weight` | float | Yes | Defaults to `1.0`; future importance weighting. |

#### `match_features`

Purpose: one row per historical match for model training/evaluation.

Expected columns:

| Column | Type | Required | Notes |
| --- | --- | --- | --- |
| `match_id` | string | Yes | Stable key. |
| `date` | date | Yes | Chronological split key. |
| `team_a` | string | Yes | Team A. |
| `team_b` | string | Yes | Team B. |
| `goals_a` | integer nullable | Yes for training | Target. |
| `goals_b` | integer nullable | Yes for training | Target. |
| `neutral_site` | boolean | Yes | Feature. |
| `rating_a` | float nullable | P0 if ratings available | Pre-match rating. |
| `rating_b` | float nullable | P0 if ratings available | Pre-match rating. |
| `rating_diff` | float nullable | P0 | `rating_a - rating_b`. |
| `rolling_goals_for_a` | float | P0 | Leakage-safe prior matches only. |
| `rolling_goals_for_b` | float | P0 | Leakage-safe prior matches only. |
| `rolling_goals_against_a` | float | P0 | Leakage-safe prior matches only. |
| `rolling_goals_against_b` | float | P0 | Leakage-safe prior matches only. |
| `opp_adjusted_form_a` | float | P0 | Opponent-adjusted team form. |
| `opp_adjusted_form_b` | float | P0 | Opponent-adjusted team form. |
| `recency_weight` | float | P0 | Decay weight for training rows. |

#### `team_state_features`

Purpose: latest per-team features as of a prediction date.

Expected columns:

| Column | Type | Required | Notes |
| --- | --- | --- | --- |
| `as_of_date` | date | Yes | Feature cutoff. |
| `team` | string | Yes | Canonical team. |
| `matches_played_window` | integer | P0 | Rolling sample size. |
| `rolling_goals_for` | float | P0 | Team state. |
| `rolling_goals_against` | float | P0 | Team state. |
| `opp_adjusted_attack` | float | P0 | Opponent-adjusted attack proxy. |
| `opp_adjusted_defense` | float | P0 | Opponent-adjusted defense proxy. |
| `rating` | float nullable | P0 if ratings available | Latest available rating. |
| `rating_rank` | integer nullable | P1 | Latest available ranking position. |

#### `fixture_prediction_input`

Purpose: future fixtures ready for prediction and simulation.

Expected columns:

| Column | Type | Required | Notes |
| --- | --- | --- | --- |
| `fixture_id` | string | Yes | Stable fixture key. |
| `match_no` | integer nullable | Yes for WC26 | FIFA match number if available. |
| `date` | date nullable | P0 | Known or estimated fixture date. |
| `stage` | string | P0 | `group`, `round_of_32`, etc. |
| `group` | string nullable | P0 for group fixtures | Group label. |
| `team_a` | string | Yes | Actual team or seed slot. |
| `team_b` | string | Yes | Actual team or seed slot. |
| `neutral_site` | boolean | Yes | Context. |
| `venue` | string nullable | P0 | Venue. |
| feature columns | mixed | P0 | Same feature names expected by model. |

#### `model_predictions`

Purpose: model output table independent of simulation.

Expected columns:

| Column | Type | Required | Notes |
| --- | --- | --- | --- |
| `prediction_id` | string | Yes | Stable output ID. |
| `model_name` | string | Yes | Baseline v1/v2/Bayesian. |
| `model_version` | string | Yes | Manual semantic label. |
| `fixture_id` | string | Yes | Input fixture. |
| `team_a` | string | Yes | Team A. |
| `team_b` | string | Yes | Team B. |
| `lambda_a` | float | Yes | Mean score rate. |
| `lambda_b` | float | Yes | Mean score rate. |
| `p_team_a_win` | float | Yes | 90-minute outcome unless specified. |
| `p_draw` | float | Yes | 90-minute draw probability. |
| `p_team_b_win` | float | Yes | 90-minute outcome unless specified. |
| `draw_id` | integer nullable | Future | Posterior draw index. |
| `created_at_utc` | string | Yes | Metadata. |

#### `simulation_outputs`

Purpose: normalized simulation outputs for downstream analysis.

Expected tables:

| Table | Purpose |
| --- | --- |
| `simulation_stage_rates` | Team-level stage probabilities. |
| `simulation_champion_rates` | Champion probabilities. |
| `simulation_path_samples` | Optional sample-level paths for diagnostics. |
| `simulation_match_samples` | Optional simulated match outcomes. |
| `simulation_diagnostics` | Sanity checks, upset rates, path concentration, probability sums. |

## 5. Feature Engineering Plan

### P0 Features To Implement In Sprint 2

- `team_match_long` transformation from canonical match rows.
- Generalized rolling goals for/against from team-match long format.
- Opponent-adjusted rolling goals:
  - Attack proxy: team goals for relative to opponent recent goals allowed.
  - Defense proxy: team goals allowed relative to opponent recent goals scored.
- Recency weighting:
  - Exponential decay by days since match.
  - Configurable half-life in `configs/features.yaml`.
- Match importance weighting placeholder:
  - Default `1.0`.
  - Configurable weights by competition/stage.
  - Do not tune importance weights deeply in Sprint 2.
- Preserve neutral-site/home flag and venue/stage context through feature tables.
- Rating/ranking feature contract:
  - Latest known pre-match rating joined by team and date.
  - Rating difference columns for match-level model rows.
- Feature leakage checks:
  - Rolling features must use matches strictly before the current match date.
  - Rating joins must use rating snapshots at or before the match date.
  - Future fixture features must use an explicit `as_of_date`.

### P1 Features If Time Permits

- Optional `xg_a`, `xg_b`, `xg_for`, `xg_against` columns if source data already provides xG.
- Basic StatsBomb event aggregation contract:
  - Shots.
  - xG if already present in event data.
  - Set-piece shots.
  - Penalty xG separated from open-play xG.
- Venue/weather hooks:
  - Host country.
  - Travel region.
  - Rest days.
- Confederation features:
  - Team confederation.
  - Cross-confederation match flag.
- Competition-tier feature:
  - Friendly, qualifier, continental tournament, World Cup.

### Sprint 3+ Features

- Player and squad strength.
- Injuries, suspensions, expected lineups.
- Market odds and closing-line benchmarks.
- Full event-derived xG model.
- Player embeddings or player contribution model.
- Travel fatigue and climate/weather model.
- Tactical style features from event data.

## 6. Modeling Plan

### Common Model Interface

Sprint 2 should define a small model protocol in `src/wc26/models/interface.py` or similar.

Expected methods:

```python
class MatchModel(Protocol):
    def fit(self, matches: pd.DataFrame) -> "MatchModel": ...

    def predict_score_rates(
        self,
        team_a: str,
        team_b: str,
        *,
        match_context: Mapping[str, object] | None = None,
    ) -> tuple[float, float]: ...

    def predict_match_outcome_probs(
        self,
        team_a: str,
        team_b: str,
        *,
        match_context: Mapping[str, object] | None = None,
    ) -> dict[str, float]: ...

    def sample_score_rates(
        self,
        fixtures: pd.DataFrame,
        *,
        n_draws: int,
        rng: np.random.Generator,
    ) -> pd.DataFrame: ...
```

`sample_score_rates()` should be optional in Sprint 2 and required only for future posterior-aware models.

### Baseline V2

Sprint 2 should add a feature-aware baseline v2 that remains simple and replaceable.

Expected behavior:

- Consumes match-level feature rows.
- Uses rating difference and rolling/opponent-adjusted form features.
- Produces score rates and outcome probabilities through the common interface.
- Uses deterministic fitting with no heavy dependencies.
- Keeps `BaselinePoissonModel` available for Sprint 1 compatibility.

Possible implementation direction:

- Use lightweight regularized linear formulas over existing pandas/numpy data.
- Avoid scikit-learn unless the team explicitly accepts adding it later.
- Calibrate only enough to prove the interface and evaluation harness.

### Bayesian Skeleton For Sprint 3

Sprint 2 may add a small placeholder module such as `src/wc26/models/bayesian_dynamic.py` only if it contains:

- A class stub with docstrings.
- Expected input table names.
- Expected posterior output shape.
- Explicit `NotImplementedError` for inference methods.

It should not add PyMC, NumPyro, JAX, or ArviZ dependencies.

### PyMC vs NumPyro Planning

- PyMC is likely easier for iterative statistical modeling, readability, and teaching/debugging in notebooks while still keeping implementation in `src/`.
- NumPyro is likely better for larger state-space models, faster HMC/NUTS with JAX, and scalable posterior draws once the data/model design stabilizes.
- Recommendation:
  - Sprint 2: no dependency.
  - Sprint 3: prototype static Bayesian Poisson/negative-binomial model in one framework after the interface and data tables are stable.
  - If Colab simplicity and interpretability dominate, start with PyMC.
  - If dynamic state-space performance and vectorized posterior simulation dominate, evaluate NumPyro.

### Modeling Roadmap

- Sprint 2: interface, feature-aware baseline v2, evaluation/backtesting harness.
- Sprint 3: static Bayesian Poisson or negative-binomial model.
- Sprint 4: dynamic team attack/defense state-space model.
- Sprint 5: xG/player/context extensions.

## 7. Simulation Upgrade Plan

### Current State

- `src/wc26/simulation/rules_2026.py` handles core 2026 rules and bracket construction.
- `src/wc26/simulation/monte_carlo.py` simulates group and knockout stages.
- Knockout simulation currently calls `model.predict_score_rates(team_a, team_b, neutral_site=True)`.
- Stage-rate and champion-rate outputs exist, but output schemas and diagnostics are still lightweight.

### Sprint 2 Improvements

- Decouple simulator type hints from `BaselinePoissonModel`.
- Accept the common model protocol.
- Pass fixture-level context into model predictions:
  - `date`
  - `stage`
  - `group`
  - `neutral_site`
  - `venue`
  - `match_no`
  - precomputed feature columns
- Add a fixture prediction input table and validate required columns.
- Keep current bracket/rules functions stable unless interface changes require small adapters.
- Add deterministic reproducibility tests:
  - Same seed and same model gives identical stage rates.
  - Different seeds may change simulation samples.
- Add simulation output schema docs/tests:
  - Stage rates sum constraints.
  - Champion rates sum to `1.0` for full tournament simulations.
  - No team has a later-stage rate higher than an earlier-stage rate.
- Add diagnostics:
  - Upset rate by rating/rank difference.
  - Path probability samples for selected teams.
  - Group advancement sanity checks.
  - Stage probability monotonicity checks.

### Posterior-Aware Simulation API Plan

Future Bayesian models should expose posterior score-rate draws:

```text
fixture_id, draw_id, lambda_a, lambda_b
```

Simulation should support two modes:

- `mean_rate`: use posterior mean rates per fixture.
- `posterior_draw`: sample or index a posterior draw per simulation run.

Sprint 2 should plan and test the shape of this API, but it does not need to generate real Bayesian posterior draws.

## 8. Evaluation Plan

### Historical Evaluation

- Add chronological train/test splits:
  - Sort by date.
  - Fit on matches before cutoff.
  - Evaluate on matches at or after cutoff.
- Add rolling-origin backtests:
  - Multiple cutoffs.
  - Same metrics at each cutoff.
- Add leave-one-tournament-out backtesting:
  - Train without a tournament.
  - Evaluate on that tournament.
  - Start with synthetic tournament labels and documented assumptions if source labels are incomplete.

### Metrics

- Log loss for 3-way outcome probabilities.
- Brier score for 3-way outcome probabilities.
- Calibration curves:
  - Bin predicted win probabilities.
  - Compare predicted vs observed frequencies.
- Ranked probability score if cumulative ordinal treatment becomes useful.
- Mean absolute error for expected goals as a secondary diagnostic.
- Stage-probability sanity checks for tournament simulation:
  - Champion probabilities sum to `1.0`.
  - Stage probabilities are monotonic by stage.
  - Top-ranked teams do not get systematically impossible paths.

### Ablation Plan

- Baseline goals only.
- Baseline goals plus rolling form.
- Baseline goals plus rolling form plus ratings/rankings.
- Add xG when available.
- Add Bayesian posterior uncertainty later.

### Evaluation Outputs

Recommended processed outputs:

- `data/processed/backtest_predictions.csv`
- `data/processed/backtest_metrics.csv`
- `data/processed/calibration_bins.csv`
- `data/processed/evaluation_summary.json`

All should use existing artifact metadata sidecar conventions.

## 9. Two-Person Work Split

### Person A: Data + Features

Responsibilities:

- Extend data contracts.
- Add rating/ranking covariate plan and loader.
- Add configurable 2026 fixture/group/venue contract.
- Implement `team_match_long`.
- Implement opponent-adjusted and recency-weighted features.
- Add feature validation/leakage tests.

Likely files:

- `docs/data_contracts.md`
- `configs/data_sources.yaml`
- `configs/features.yaml`
- `configs/world_cup_2026.yaml`
- `src/wc26/ingestion/ratings.py`
- `src/wc26/ingestion/fixtures.py`
- `src/wc26/features/team_match_long.py`
- `src/wc26/features/team_state.py`
- `src/wc26/features/validation.py`
- `tests/test_ratings_ingestion.py`
- `tests/test_fixture_ingestion.py`
- `tests/test_team_match_long.py`
- `tests/test_feature_validation.py`

Acceptance criteria:

- Synthetic canonical matches transform into exactly two long rows per match.
- Rolling features use only prior matches.
- Rating joins use only rating snapshots at or before match date.
- Future fixture input can be generated without scored outcomes.
- Existing Sprint 1 smoke pipeline still passes.

### Person B: Model + Evaluation + Simulation Interfaces

Responsibilities:

- Define model protocol.
- Add feature-aware baseline v2 plan/implementation.
- Add chronological and tournament backtesting harness.
- Add simulator interface plan and small protocol-compatible adapter.
- Add reproducibility and output schema tests.

Likely files:

- `src/wc26/models/interface.py`
- `src/wc26/models/baseline_v2.py`
- `src/wc26/models/evaluation.py` or `src/wc26/evaluation/backtesting.py`
- `src/wc26/simulation/monte_carlo.py`
- `src/wc26/simulation/outputs.py`
- `configs/simulation.yaml`
- `tests/test_model_interface.py`
- `tests/test_baseline_v2.py`
- `tests/test_backtesting.py`
- `tests/test_simulation_outputs.py`
- `tests/test_simulation_reproducibility.py`

Acceptance criteria:

- Existing baseline remains usable.
- New baseline v2 conforms to the model protocol.
- Backtesting returns metrics and prediction rows for synthetic data.
- Simulator can call a protocol-compatible fake model.
- Same seed simulation is reproducible.
- Full-tournament champion probabilities sum to `1.0`.

### Parallel Tasks

- Person A can define table contracts and `team_match_long` while Person B defines the model protocol.
- Person A can build rating/fixture feature inputs while Person B builds evaluation split utilities.
- Person A and Person B integrate at `fixture_prediction_input` and `model_predictions`.

### Integration Checkpoints

- Checkpoint 1: Table contracts agreed and documented.
- Checkpoint 2: `team_match_long` and model protocol merged.
- Checkpoint 3: Feature-ready training rows accepted by baseline v2.
- Checkpoint 4: Backtesting harness evaluates baseline v1 and v2.
- Checkpoint 5: Simulator accepts protocol model and fixture context.

### Handoff Artifacts

- Person A hands off:
  - `team_match_long`
  - `match_features`
  - `team_state_features`
  - `fixture_prediction_input`
- Person B hands off:
  - `model_predictions`
  - `backtest_metrics`
  - `simulation_outputs`
  - interface tests and fake model fixtures

## 10. Milestones

### Milestone 1: Contracts And Interfaces

- Update data contracts for all Sprint 2 tables.
- Add model protocol design.
- Add simulation output schema design.

Exit criteria:

- Issue-ready docs updated.
- No implementation dependency on Bayesian libraries.

### Milestone 2: Team-Level Feature Layer

- Add `team_match_long`.
- Add generalized rolling and opponent-adjusted features.
- Add leakage tests.

Exit criteria:

- Synthetic feature tests pass.
- Existing Sprint 1 tests pass.

### Milestone 3: Ratings And Fixture Inputs

- Add rating/ranking contract and loader.
- Add 2026 fixture/group/venue contract.
- Produce `fixture_prediction_input`.

Exit criteria:

- Future fixtures can be scored by a model without goals present.

### Milestone 4: Model/Evaluation Interface

- Add model protocol.
- Add feature-aware baseline v2.
- Add chronological backtesting.
- Add ablation-ready evaluation output.

Exit criteria:

- Baseline v1 and v2 can be evaluated through the same harness.

### Milestone 5: Simulation Interface Upgrade

- Simulator accepts protocol-compatible models and fixture context.
- Add reproducibility and output schema tests.
- Add basic diagnostics.

Exit criteria:

- Tournament simulation still works with Sprint 1 baseline.
- Protocol-compatible fake model works in tests.

## 11. Risks / Assumptions

- Public historical international data may have inconsistent team names and competition labels; harmonization needs ongoing maintenance.
- FIFA rankings and Elo-style ratings may have different dates/frequencies; Sprint 2 must define as-of joins clearly.
- 2026 final teams/groups may be incomplete until qualification is final; fixture inputs must support seed slots/placeholders.
- StatsBomb open data may not cover enough international matches for xG-based Sprint 2 MVP; treat event data as optional.
- Baseline v2 may improve interfaces more than predictive quality; that is acceptable for Sprint 2.
- Dynamic Bayesian modeling will require careful dependency choice; Sprint 2 should avoid committing too early.
- Colab compatibility is useful for demos, but notebooks must not become the implementation surface.

## 12. Definition of Done

- Sprint 2 table contracts are documented and mapped to concrete file paths.
- `team_match_long` exists with tests proving two rows per match and no leakage.
- Rating/ranking and 2026 fixture inputs have documented schemas and synthetic tests.
- Feature generation preserves context columns and supports future fixtures.
- Model protocol exists and baseline v1/v2 can be evaluated through a common path.
- Chronological backtesting outputs predictions and metrics.
- Simulation can use a protocol-compatible model and fixture context.
- Simulation output schemas and reproducibility checks are tested.
- Existing Sprint 1 quickstart and tests continue to pass.
- No heavy Bayesian dependencies are added.
- Notebooks remain thin wrappers only.
