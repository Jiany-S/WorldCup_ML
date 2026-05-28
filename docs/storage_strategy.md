# Storage Strategy

Sprint 1 remains file-based. A database is not needed yet because the current pipeline is small, append frequency is low, and tests/smoke runs benefit from transparent CSV artifacts.

## Decision

- Use versioned code and configs as the source of truth for transformations.
- Keep raw source samples under `data/raw/`.
- Write canonical, loader-normalized outputs under `data/interim/`.
- Write model-ready features and simulation outputs under `data/processed/`.
- Use CSV for tabular artifacts and JSON sidecars for minimal metadata.

## Rationale

- CSV is sufficient for Sprint 1 ingestion, feature, baseline, and simulation tasks.
- File outputs are easy to inspect in notebooks without moving logic into notebooks.
- JSON metadata sidecars capture lineage without introducing orchestration infrastructure.
- SQLite can be reconsidered when the project needs indexed historical snapshots, multi-source joins at larger scale, or repeatable experiment tracking.

## Expected Formats

- `data/raw/`: source-shaped CSV or JSON files.
- `data/interim/`: canonical match CSVs validated against `MatchRecord`.
- `data/processed/`: feature, evaluation, and simulation CSVs.
- Metadata sidecars use `<artifact>.metadata.json`.
