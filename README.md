# FIFA World Cup 2026 Prediction (Sprint 1 Foundation)

This repository provides the Sprint 1 baseline for a production-minded 2026 FIFA World Cup prediction project.

Long-term direction:
- dynamic Bayesian match model
- Monte Carlo tournament simulation
- modern football feature set (xG, form, context, squad strength)

Sprint 1 intentionally keeps scope tight: establish a clean, testable foundation.

## Sprint 1 Includes
- Package-first repo layout under `src/wc26/`
- Canonical schemas and config files
- Ingestion stubs plus one working CSV-based ingestion path
- Basic feature engineering skeleton (including rolling goals form features)
- Replaceable baseline match model (simple Poisson/rating-style)
- 2026 tournament rules helpers and group-stage simulation skeleton
- Lightweight tests for core logic and smoke pipeline
- Thin notebooks that call Python modules (no core business logic in notebooks)

## Sprint 1 Excludes
- Full dynamic Bayesian model/training
- Rich data orchestration and production pipelines
- UI/frontend work
- Heavy probabilistic dependencies

## Repo Layout
```text
configs/
data/{raw,interim,processed}/
notebooks/
scripts/
src/wc26/
tests/
```

## Quickstart
1. Create and activate a Python 3.11 environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the minimal pipeline:
   ```bash
   python scripts/ingest_sample.py
   python scripts/build_features.py
   python scripts/run_simulation.py
   ```
4. Run tests:
   ```bash
   pytest -q
   ```

## Notes
- `src/` is the source of truth; notebooks are wrappers for setup/smoke use.
- Current model/simulation interfaces are designed to be upgraded in Sprint 2+.
