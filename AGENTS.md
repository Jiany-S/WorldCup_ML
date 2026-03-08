# AGENTS.md

## Project Conventions
- Source of truth is `src/`, not notebooks.
- Keep sprint tasks small, composable, and easy to test.
- Do not introduce broad refactors unless required by the current task.
- Prefer simple Python modules with clear interfaces over notebook logic.
- Add TODOs when details are uncertain; keep forward progress.

## Code Style
- Small functions with docstrings on public functions.
- Type hints where reasonable.
- Minimal, useful comments only.
- Avoid heavy abstractions in early sprints.

## Testing
- Add targeted tests for core rules and interfaces.
- Keep smoke tests synthetic and fast.
