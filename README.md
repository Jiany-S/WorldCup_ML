# Can a goal model beat Elo?

**Football forecasting · Jiany Samara · Retrospective study, 14 December 2026**

[Read the illustrated report](https://jiany-s.github.io/WorldCup_ML/) · [Three-page PDF](docs/football-study.pdf) · [Reproduce the results](#rebuild-the-research-tables) · [Tournament study](docs/tournament_study.md)

Direct Elo had the lowest raw log loss over **530 European group matches**. After calibration, a Poisson model using Elo and venue came first. The apparent advantage depended on how we adjusted the probabilities. Adding separate attack and defence parameters to the Poisson model gave **no clear improvement** in win, draw or loss forecasts.

| Model, all with venue | Raw log loss | Calibrated log loss |
|---|---:|---:|
| Direct Elo | **0.75700** | 0.76577 |
| Poisson with Elo | 0.76029 | **0.75859** |
| Poisson with Elo and team effects | 0.76076 | 0.75936 |

Lower is better. Each match counts once. The [full comparison](https://jiany-s.github.io/WorldCup_ML/#results) includes six models, Brier scores, ranked probability scores and calibration plots.

**What changed the ranking?** Calibration raised direct Elo’s loss by 0.00876. After calibration the team model beat direct Elo by 0.00641 on average, but the paired 95% interval for team model minus Elo ran from −0.01694 to +0.00292. The difference changed sign in the second of three windows.

**What did the extra parameters buy?** Compared with Poisson using Elo alone, team effects raised calibrated loss by 0.00077 (95% interval −0.00340 to +0.00419). They reduced raw exact-score loss from 2.84996 to 2.83661. The outcome benchmark remains direct Elo. The tournament simulator uses Poisson with Elo and venue because it needs scorelines.

## A result that could predict itself

An earlier join allowed the Elo update from a match to enter that match’s predictors. Both teams’ ratings and ranks matched same-match records in 3,368 of 3,372 rows examined from June 2023. The [regression test](tests/test_elo_cutoff.py) flips the result and reverses the teams. Both historical join paths now use internal updates only from earlier days.

| Synthetic second match | Old difference | Repaired difference |
|---|---:|---:|
| A beats B 3–0 | +51 | +20 |
| A loses to B 0–3 | −18 | +20 |

The kickoff ratings should be identical under either outcome. The earlier report also reused matches across test windows and mixed regulation and extra-time scores. Its archived figures are unsuitable for accuracy claims.

## Experimental design

- **Outcome.** Predict the result at 90 minutes including stoppage time. Record advancement separately. No bookmaker or market odds enter prediction, tuning or simulation.
- **Population.** The [target audit](docs/regulation_targets.md) supports regulation scores for 1,928 of 9,952 historical games. The first training set contains 1,398 games. The later windows cover 530 of 3,372 fixtures (15.7%), all European group games. Every model scored the same IDs without fallback.
- **Timing.** Refit on 1 June 2023, 2024 and 2025. Each window stops before the next and the final cutoff is 10 June 2026. Fit one temperature per model from forecasts of the preceding year made with an earlier model. Use a 730-day half-life for training weights.
- **Uncertainty.** Resample paired match losses in three-month calendar blocks, 5,000 draws with seed 1729. Only 12 months contain evaluated matches. These intervals condition on the fitted forecasts. They omit refit and sample-selection uncertainty. All dates have been explored.
- **Scope.** Earlier World Cup replays are development checks. The 2026 fixture file was compiled after kickoff. Tournament simulations describe a retrospective scenario and cannot establish a pre-tournament performance record.

## Quickstart

Use a fresh Python 3.11 environment at the repository root. The smoke pipeline uses four fictional teams and writes only under `runs/smoke/`. No provider account is required.

```bash
python -m pip install -c constraints-core.txt -r requirements.txt -e .
python scripts/run_final_pipeline.py --config configs/final_pipeline_smoke.yaml
python -m pytest tests -q -rs
```

## Rebuild the research tables

```bash
python scripts/prepare_research.py
python scripts/prepare_targets.py
python scripts/benchmark_regulation.py
python scripts/report_figures.py --check
```

The fourth command compares five figures recreated from the hashed benchmark outputs with the published charts. Omit `--check` to replace the SVG files. The [reference environment](constraints-core.txt) pins the core packages.

| Inspect | Location |
|---|---|
| Input hashes, cutoff and missing prior ratings | `runs/research/inputs.json` |
| Eligibility, exclusions and separated predictors | `runs/research/targets/` |
| Forecast ledger, fits, scores, reliability, paired intervals and sensitivity | `runs/benchmark/` |
| Model definitions and rolling evaluation | [Estimators](src/wc26/models/research.py) · [Evaluation](src/wc26/evaluation/research.py) |

For the separate [tournament study](docs/tournament_study.md), run `python scripts/tournament_study.py` after the target rebuild. It writes to `runs/tournament/`. See the [reproduction checklist](docs/reproducibility_checklist.md) for rebuilding Elo, optional dependencies and archive commands.

## Project notes

The original WorldCup_ML toolkit includes additional scoring models, optional [event data](docs/event_xg_layer.md), [provider experiments](docs/sportmonks_provider.md) and an app. The [archived methodology](docs/final_methodology.md) and [results guide](docs/final_results_guide.md) describe that workflow. Its app and report defaults are separate from the study above.

Keep provider exports, generated match records, tokens and local environment files out of version control. See [data contracts](docs/data_contracts.md). Codex assisted with the leakage audit, implementation, retrospective experiments and report.
