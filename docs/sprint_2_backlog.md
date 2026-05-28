# Sprint 2 Backlog

## P0 Tasks

### 1. Document Sprint 2 Table Contracts

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `docs/data_contracts.md`
  - `docs/sprint_2_plan.md`
- Description:
  - Extend the current Sprint 1 data contracts with explicit schemas for `team_match_long`, `team_state_features`, `fixture_prediction_input`, `model_predictions`, and `simulation_outputs`.
- Acceptance criteria:
  - Each table has required columns, optional columns, types, and intended storage path.
  - Contracts distinguish historical scored rows from future unscored fixture rows.
  - Contracts explain as-of-date behavior for features and ratings.
- Tests to add/update:
  - No code tests required for the documentation-only issue.
  - Later implementation issues should reference these contracts.

### 2. Add Team-Match Long Transformation

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/features/team_match_long.py`
  - `src/wc26/features/__init__.py`
  - `tests/test_team_match_long.py`
- Description:
  - Convert canonical match rows into one row per team per match for feature construction and model state tracking.
- Acceptance criteria:
  - Every input match produces exactly two output rows.
  - Output includes `match_id`, `date`, `team`, `opponent`, `is_team_a`, `goals_for`, `goals_against`, `result`, `neutral_site`, `venue`, `competition`, `stage`, and `match_weight`.
  - Future fixtures with missing goals are supported with null result fields.
  - Same-team matches remain rejected upstream by schema validation.
- Tests to add/update:
  - Synthetic scored match creates correct two-row output.
  - Synthetic future fixture creates two rows with null goals/result.
  - Context columns are preserved.

### 3. Add Stable Match ID Utility

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/schemas/match.py`
  - `src/wc26/utils/ids.py`
  - `tests/test_match_ids.py`
- Description:
  - Define a deterministic internal `match_id` when source IDs are missing, without changing source IDs.
- Acceptance criteria:
  - ID is stable across runs for the same source/date/teams/competition.
  - ID is safe for CSV joins.
  - Source-provided IDs can still be preserved in `source_match_id`.
- Tests to add/update:
  - Same input creates same ID.
  - Different teams/date/source creates different ID.
  - Missing source ID still produces a non-empty internal ID.

### 4. Generalize Rolling Features From Team-Match Long

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/features/rolling_form.py`
  - `src/wc26/features/team_state.py`
  - `tests/test_team_state_features.py`
- Description:
  - Build rolling team-state features from `team_match_long` instead of duplicating side-specific logic.
- Acceptance criteria:
  - Rolling goals for/against are computed from prior matches only.
  - Feature windows are configurable.
  - First-observation fallback is deterministic and documented.
  - Existing `build_match_features()` behavior remains compatible.
- Tests to add/update:
  - Leakage test where current-match goals cannot affect current rolling values.
  - Window-size test with synthetic data.
  - Existing smoke pipeline still passes.

### 5. Add Opponent-Adjusted Rolling Features

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/features/team_state.py`
  - `configs/features.yaml`
  - `tests/test_team_state_features.py`
- Description:
  - Add simple opponent-adjusted attack/defense features using opponent prior defensive/attacking state.
- Acceptance criteria:
  - Features are computed only from information available before the match.
  - Missing opponent history falls back to global historical averages.
  - Output includes clear names such as `opp_adjusted_attack` and `opp_adjusted_defense`.
- Tests to add/update:
  - Synthetic opponent-strength scenario produces expected directionality.
  - Missing-history fallback test.
  - Leakage test.

### 6. Add Recency And Match Importance Weights

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/features/weights.py`
  - `configs/features.yaml`
  - `tests/test_feature_weights.py`
- Description:
  - Add recency decay weights and a placeholder competition/stage importance weighting map.
- Acceptance criteria:
  - Recency weights are deterministic for a supplied `as_of_date`.
  - Competition/stage weights default to `1.0`.
  - Config supports a half-life parameter without requiring model changes.
- Tests to add/update:
  - Older matches receive lower weights than newer matches.
  - Unknown competition uses default weight.
  - Same inputs produce same weights.

### 7. Add Rating/Ranking Covariate Contract And Loader

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/ingestion/ratings.py`
  - `configs/data_sources.yaml`
  - `docs/data_contracts.md`
  - `tests/test_ratings_ingestion.py`
- Description:
  - Add a small CSV loader for team rating/ranking snapshots.
- Acceptance criteria:
  - Required source columns include `date`, `team`, and at least one rating/ranking value.
  - Team names are normalized through centralized harmonization.
  - Duplicate team-date records are rejected or deterministically resolved.
  - Loader outputs canonical columns suitable for as-of joins.
- Tests to add/update:
  - Valid synthetic rating CSV loads.
  - Missing required columns raise clear errors.
  - Team aliases normalize correctly.
  - Duplicate behavior is tested.

### 8. Add As-Of Rating Join

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/features/ratings.py`
  - `tests/test_rating_features.py`
- Description:
  - Join latest known rating/ranking snapshots to matches and fixtures without looking into the future.
- Acceptance criteria:
  - Match dated `D` uses rating snapshot with date `<= D`.
  - Both teams receive rating columns and a rating difference column.
  - Missing ratings are handled by documented fallback/null behavior.
- Tests to add/update:
  - Future rating snapshot is not used.
  - Latest prior snapshot is selected.
  - Missing rating case is covered.

### 9. Add 2026 Fixture/Group/Venue Contract

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `configs/world_cup_2026.yaml`
  - `docs/data_contracts.md`
  - `tests/test_fixture_contract.py`
- Description:
  - Define the expected configurable input for 2026 groups, fixtures, match numbers, dates, and venues.
- Acceptance criteria:
  - Supports known teams and placeholder/seed slots.
  - Supports group-stage fixtures and knockout match metadata.
  - Does not require final qualified teams to be known.
- Tests to add/update:
  - Config schema test with synthetic groups.
  - Missing group/team/venue fields raise clear errors in later loader issue.

### 10. Add Fixture Prediction Input Builder

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/ingestion/fixtures.py`
  - `src/wc26/features/fixture_inputs.py`
  - `tests/test_fixture_prediction_input.py`
- Description:
  - Build future fixture rows with context and team-state features for model prediction.
- Acceptance criteria:
  - Output contains `fixture_id`, `date`, `stage`, `group`, `team_a`, `team_b`, `neutral_site`, `venue`, and feature columns.
  - Future rows do not require goals.
  - Uses explicit `as_of_date` for team-state features.
- Tests to add/update:
  - Synthetic fixture input builds without goals.
  - Feature columns are present.
  - Unknown team behavior is documented and tested.

### 11. Add Feature Leakage Validation

- Owner: Person A
- Priority: P0
- Files likely touched:
  - `src/wc26/features/validation.py`
  - `tests/test_feature_validation.py`
- Description:
  - Add validation helpers to catch future-dated feature joins and current-match leakage.
- Acceptance criteria:
  - Validation can run on `match_features` and `fixture_prediction_input`.
  - Raises clear errors when feature dates exceed match/fixture date.
  - Synthetic tests cover failure and success paths.
- Tests to add/update:
  - No-leakage pass case.
  - Future rating leak fail case.
  - Current-match rolling leak fail case if feature provenance columns are available.

### 12. Define Common Match Model Protocol

- Owner: Person B
- Priority: P0
- Files likely touched:
  - `src/wc26/models/interface.py`
  - `src/wc26/models/__init__.py`
  - `tests/test_model_interface.py`
- Description:
  - Define a small protocol for models used by prediction, evaluation, and simulation.
- Acceptance criteria:
  - Protocol includes `fit()`, `predict_score_rates()`, `predict_match_outcome_probs()`, and optional `sample_score_rates()`.
  - Protocol accepts fixture/match context without requiring a concrete model class.
  - Existing baseline can be adapted without breaking existing tests.
- Tests to add/update:
  - Fake model conforms to expected call shape.
  - Existing baseline can be used through adapter or compatibility path.

### 13. Add Feature-Aware Baseline V2

- Owner: Person B
- Priority: P0
- Files likely touched:
  - `src/wc26/models/baseline_v2.py`
  - `configs/simulation.yaml`
  - `tests/test_baseline_v2.py`
- Description:
  - Add a deterministic feature-aware baseline that consumes engineered match rows and fixture context.
- Acceptance criteria:
  - Uses rolling form and rating/ranking features if present.
  - Falls back gracefully when optional features are missing.
  - Outputs valid positive score rates and normalized outcome probabilities.
  - Does not replace `BaselinePoissonModel`.
- Tests to add/update:
  - Valid probabilities sum to `1.0`.
  - Missing optional features still predict.
  - Stronger feature row changes expected goal direction in a synthetic scenario.

### 14. Add Chronological Backtesting Harness

- Owner: Person B
- Priority: P0
- Files likely touched:
  - `src/wc26/models/evaluation.py`
  - `src/wc26/evaluation/backtesting.py`
  - `tests/test_backtesting.py`
- Description:
  - Add reusable chronological splits and backtest evaluation over one or more cutoff dates.
- Acceptance criteria:
  - Splits are strictly chronological.
  - Output includes prediction rows and metric rows.
  - Works with any protocol-compatible model.
  - Handles too-small train/test windows with clear errors.
- Tests to add/update:
  - Cutoff split excludes future rows from training.
  - Backtest returns expected row counts.
  - Too-small data raises clear error.

### 15. Add Evaluation Metrics And Calibration Bins

- Owner: Person B
- Priority: P0
- Files likely touched:
  - `src/wc26/evaluation/metrics.py`
  - `src/wc26/evaluation/calibration.py`
  - `tests/test_evaluation_metrics.py`
- Description:
  - Add reusable log loss, Brier score, and calibration-bin helpers.
- Acceptance criteria:
  - Metrics operate on `model_predictions`-style tables.
  - Probabilities are validated before scoring.
  - Calibration bins include predicted mean, observed frequency, and row count.
- Tests to add/update:
  - Perfect prediction has lower loss than poor prediction.
  - Invalid probability sums raise clear errors.
  - Calibration bins handle empty bins deterministically.

### 16. Decouple Simulation From BaselinePoissonModel

- Owner: Person B
- Priority: P0
- Files likely touched:
  - `src/wc26/simulation/monte_carlo.py`
  - `src/wc26/models/interface.py`
  - `tests/test_simulation_model_protocol.py`
- Description:
  - Update simulation type expectations to call the common model protocol rather than the concrete baseline class.
- Acceptance criteria:
  - Existing baseline simulation still works.
  - A fake protocol-compatible model can simulate a full tournament.
  - Fixture context is passed to model prediction calls where available.
- Tests to add/update:
  - Fake model captures received context.
  - Full tournament simulation returns champion rates with fake model.
  - Existing smoke pipeline still passes.

### 17. Add Simulation Output Schema And Diagnostics

- Owner: Person B
- Priority: P0
- Files likely touched:
  - `src/wc26/simulation/outputs.py`
  - `docs/artifact_conventions.md`
  - `tests/test_simulation_outputs.py`
- Description:
  - Normalize simulation outputs and add basic diagnostics for stage probabilities.
- Acceptance criteria:
  - Stage-rate output has stable expected columns.
  - Champion probabilities sum to `1.0` for full tournament runs.
  - Stage probabilities are monotonic by stage for each team.
  - Diagnostics include probability-sum checks and optional upset-rate placeholders.
- Tests to add/update:
  - Schema columns test.
  - Champion sum test.
  - Stage monotonicity test.

### 18. Add Simulation Reproducibility Tests

- Owner: Person B
- Priority: P0
- Files likely touched:
  - `tests/test_simulation_reproducibility.py`
- Description:
  - Add deterministic tests around simulation seeds and fake models.
- Acceptance criteria:
  - Same seed and same inputs produce identical stage/champion rates.
  - Different seeds are allowed to produce different outputs.
  - Test uses small synthetic data and remains fast.
- Tests to add/update:
  - New reproducibility test file.

## P1 Tasks

### 19. Add Optional xG Column Contract

- Owner: Person A
- Priority: P1
- Files likely touched:
  - `docs/data_contracts.md`
  - `src/wc26/schemas/match.py`
  - `tests/test_match_schema.py`
- Description:
  - Define optional `xg_a` and `xg_b` columns if source data already provides xG.
- Acceptance criteria:
  - xG fields are optional and non-negative when present.
  - Sprint 1 loaders are not forced to provide xG.
  - Feature code can pass xG columns through if present.
- Tests to add/update:
  - Valid xG fields pass.
  - Negative xG fails.
  - Missing xG remains valid.

### 20. Add StatsBomb Event Aggregation Contract

- Owner: Person A
- Priority: P1
- Files likely touched:
  - `docs/data_contracts.md`
  - `src/wc26/ingestion/statsbomb_events.py`
  - `tests/test_statsbomb_event_contract.py`
- Description:
  - Document and stub the optional future event aggregation layer without making it mandatory for Sprint 2.
- Acceptance criteria:
  - Contract distinguishes event JSON from match metadata JSON.
  - Proposed output columns are documented.
  - Any code added is a small stub with clear `NotImplementedError`.
- Tests to add/update:
  - Stub raises clear error if called.

### 21. Add Tournament Leave-One-Out Backtest Plan

- Owner: Person B
- Priority: P1
- Files likely touched:
  - `src/wc26/evaluation/backtesting.py`
  - `tests/test_backtesting.py`
- Description:
  - Add helper design or implementation for training without a target tournament and evaluating on that tournament.
- Acceptance criteria:
  - Requires a competition/tournament label.
  - Does not leak target tournament rows into training.
  - Returns the same prediction/metric table shape as chronological backtests.
- Tests to add/update:
  - Synthetic two-tournament data split test.
  - Missing tournament label error test.

### 22. Add Confederation And Host Context Hooks

- Owner: Person A
- Priority: P1
- Files likely touched:
  - `configs/data_sources.yaml`
  - `src/wc26/features/context.py`
  - `tests/test_context_features.py`
- Description:
  - Add optional team confederation and host-country context features.
- Acceptance criteria:
  - Feature generation works when context table is absent.
  - Context joins are deterministic when table is present.
  - No external API dependency is introduced.
- Tests to add/update:
  - Missing context table fallback.
  - Valid context join.

### 23. Add Colab Wrapper Plan

- Owner: Person B
- Priority: P1
- Files likely touched:
  - `docs/colab_workflow.md`
  - `notebooks/01_smoke_run.ipynb`
- Description:
  - Document how Colab should install the repo and call package modules without becoming the implementation surface.
- Acceptance criteria:
  - Colab workflow uses GitHub checkout and package imports.
  - Notebook remains a thin wrapper.
  - No source logic is implemented in notebook cells.
- Tests to add/update:
  - No automated tests required unless notebook execution is later added.

## P2 Tasks

### 24. Bayesian Skeleton Module

- Owner: Person B
- Priority: P2
- Files likely touched:
  - `src/wc26/models/bayesian_dynamic.py`
  - `docs/sprint_2_plan.md`
  - `tests/test_bayesian_skeleton.py`
- Description:
  - Add a small documented skeleton for future Bayesian modeling if the Sprint 2 interface work is complete.
- Acceptance criteria:
  - No PyMC, NumPyro, JAX, or ArviZ dependency is added.
  - Inference methods raise `NotImplementedError`.
  - Expected input and posterior output shapes are documented.
- Tests to add/update:
  - Skeleton instantiates.
  - Inference method raises clear `NotImplementedError`.

### 25. Odds Layer Contract

- Owner: Person A
- Priority: P2
- Files likely touched:
  - `docs/data_contracts.md`
  - `configs/data_sources.yaml`
- Description:
  - Document a future optional market-odds layer for calibration and benchmark comparison.
- Acceptance criteria:
  - Contract includes bookmaker/source, timestamp, market type, odds values, and implied probabilities.
  - Clearly marked as future optional input.
  - No paid API integration is added.
- Tests to add/update:
  - No tests unless a loader is implemented in a later sprint.

### 26. Posterior-Draw Simulation Adapter Stub

- Owner: Person B
- Priority: P2
- Files likely touched:
  - `src/wc26/simulation/posterior.py`
  - `tests/test_posterior_simulation_contract.py`
- Description:
  - Add a small contract/stub for posterior score-rate draws feeding tournament simulation.
- Acceptance criteria:
  - Defines expected columns `fixture_id`, `draw_id`, `lambda_a`, `lambda_b`.
  - No Bayesian inference is implemented.
  - Stub validates shape if supplied a synthetic draws table.
- Tests to add/update:
  - Valid draws table passes validation.
  - Missing draw columns fail clearly.

## Integration Issues

### 27. Integrate Feature-Ready Fixtures With Baseline V2

- Owner: Person A and Person B
- Priority: P0
- Files likely touched:
  - `src/wc26/features/fixture_inputs.py`
  - `src/wc26/models/baseline_v2.py`
  - `tests/test_prediction_pipeline.py`
- Description:
  - Connect Person A's `fixture_prediction_input` output to Person B's baseline v2 prediction path.
- Acceptance criteria:
  - Synthetic future fixtures can be transformed and predicted.
  - Output follows `model_predictions` schema.
  - Missing optional features do not crash prediction.
- Tests to add/update:
  - End-to-end synthetic prediction pipeline test.

### 28. Integrate Model Predictions With Simulation

- Owner: Person B
- Priority: P0
- Files likely touched:
  - `src/wc26/simulation/monte_carlo.py`
  - `src/wc26/simulation/outputs.py`
  - `tests/test_prediction_to_simulation.py`
- Description:
  - Allow simulation to consume model predictions or a model protocol implementation without binding to a specific concrete model.
- Acceptance criteria:
  - Existing model-object simulation path still works.
  - Prediction-table path is documented or implemented if small.
  - Full tournament output remains stable.
- Tests to add/update:
  - Synthetic prediction table drives fixture outcome probabilities.
  - Stage/champion outputs pass schema validation.

### 29. Update Quickstart Without Moving Logic Into Notebooks

- Owner: Person A and Person B
- Priority: P1
- Files likely touched:
  - `README.md`
  - `notebooks/01_smoke_run.ipynb`
  - `scripts/build_features.py`
  - `scripts/run_simulation.py`
- Description:
  - Update user-facing workflow after Sprint 2 implementation lands.
- Acceptance criteria:
  - README explains Sprint 2 data/feature/model/evaluation flow.
  - Notebook calls scripts/modules only.
  - Existing Sprint 1 quickstart remains understandable or is clearly superseded.
- Tests to add/update:
  - CLI parser tests if scripts gain new flags.
  - No notebook logic tests unless notebook execution is introduced.
