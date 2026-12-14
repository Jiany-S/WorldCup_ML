# Regulation-time targets

14 December 2026 · Local research protocol for the frozen results through 10 June 2026.

The forecast concerns the result after 90 minutes plus stoppage time. For each team estimate win, draw and loss probabilities before the match day begins. Knockout advancement is a separate question.

```bash
python scripts/prepare_research.py
python scripts/prepare_targets.py
python -m pytest tests/test_regulation_targets.py -q
```

The second command checks the hash of the rated inputs and data-source configuration. It writes the following files under `runs/research/targets/` and leaves the historical packs intact.

| File | Purpose |
|---|---|
| `labels.csv` | One row per original ID. Only `eligible` rows have research `goals_a` and `goals_b`. The `stored_*` columns preserve the original totals. |
| `predictors.csv` | Pre-match fields and an ID for joining. Exclude the ID from model inputs. Some IDs are derived in part from final results. |
| `replays.csv`, `extra_time.csv` | All four reconstructed World Cups and the 22 extra-time cases, with source IDs, separate scores and winners. |
| `coverage.csv`, `manifest.json` | Counts by competition and scoring window, source hashes and output hashes. |

## Two kinds of eligible evidence

**Period scores.** The [OpenFootball snapshots](https://github.com/openfootball/worldcup) contain the regulation score in the extra-time notation. For regular matches a number in parentheses can instead be the half-time score. The bundled replay loader matches dates, stage, ordered teams, final totals and knockout winners, and checks 64 fixtures per tournament. Extra-time goals are increments. Shootout goals are separate. For example, the 2022 final was 2–2 in regulation, 3–3 after extra time and 4–2 in the shootout. The replay scorer uses 2–2. The advancement scorer credits Argentina. Custom replay packs must already supply regulation scores.

Of 256 reconstructed fixtures from 2010–22, only the 128 fixtures from 2018 and 2022 fall inside the research history. The research join handles reversed team order. The `verified` flag denotes direct period evidence. The 2010 and 2014 fixtures stay in the replay audit only.

**European group matches.** A completed round-robin game can end in a draw. Use the [EURO qualifying group rules](https://documents.uefa.com/r/Regulations-of-the-UEFA-European-Football-Championship-2022-24/Article-14-Match-system-qualifying-group-stage-Online), [Nations League phase rules](https://documents.uefa.com/r/Regulations-of-the-UEFA-Nations-League-2024/25/Article-14-Match-system-league-phase-Online) and [European World Cup qualifying format](https://editorial.uefa.com/resources/0294-1c8d3044e53f-d2e63576fe6d-1000/2026_world_cup_qualifying_european_draw_press_kit.pdf). The [phase definitions](https://github.com/Jiany-S/WorldCup_ML/blob/main/src/wc26/evaluation/uefa_groups.py) restrict the competition, association set and dates. Play-offs, finals and cross-confederation games are outside this rule. Require the expected team and fixture counts, exactly two meetings per unordered pair and complete round robins. Match the goal log to both teams' totals and stop on conflict. These checks establish format-based eligibility, not a manual review of 1,800 individual match reports.

| Competition | Source schedules | Scheduled | Eligible |
|---|---|---:|---:|
| World Cup qualifying in Europe | [2018 start](https://www.uefa.com/european-qualifiers/news/0253-0d81ba6951b2-3215211a956d-1000--focus-switches-to-world-cup-qualifying/), [2018 conclusion](https://www.uefa.com/european-qualifiers/news/0253-0d8223be7f03-0b53fe9ad107-1000--european-qualifiers-world-cup-play-off-places-confirmed/), [2022](https://www.uefa.com/news/0258-0e2bb3490b69-0abf5d9bc2fa-1000--2022-world-cup-qualifying/), [2026](https://www.uefa.com/european-qualifiers/news/0294-1c916a81655d-47c1bac26fb9-1000/) | 712 | 712 |
| EURO qualifying | [2020](https://www.uefa.com/uefaeuro/history/news/0254-0d40efd5a52c-85c5352f1025-1000--uefa-euro-2020-qualifying-results-and-play-off-fixtures/), [2024](https://www.uefa.com/european-qualifiers/news/027a-16504c17d541-fcc23bb05e33-1000--qualifying-fixtures-and-results/) | 480 | 479 |
| Nations League | [2018](https://www.uefa.com/uefanationsleague/news/0253-0d81efc3d59b-c4e36c8646ec-1000--all-the-2018-19-uefa-nations-league-results/), [2020](https://www.uefa.com/uefanationsleague/news/025b-0ed7ed02a153-4a89ef7e7eff-1000--all-fixtures-and-results/), [2022](https://www.uefa.com/uefanationsleague/news/0270-13fa7d271b2d-786414f61047-1000--2022-23-nations-league-fixtures/), [2024](https://www.uefa.com/uefanationsleague/news/028a-1a23b4c739a8-07fe752f503f-1000--2024-25-nations-league-all-the-results/) | 612 | 609 |

Four fixtures stay in the ledger without a 90-minute target. The [2020 results](https://www.uefa.com/uefanationsleague/news/025b-0ed7ed02a153-4a89ef7e7eff-1000--all-fixtures-and-results/) flag Romania–Norway and Switzerland–Ukraine as administrative decisions. [Belgium–Sweden in 2023](https://www.uefa.com/news-media/news/0286-194079070fc0-ee97b2cd5400-1000/) ended at half-time. [Romania–Kosovo in 2024](https://www.uefa.com/uefanationsleague/news/028a-1a23b4c739a8-07fe752f503f-1000--2024-25-nations-league-all-the-results/) was a forfeit. Do not substitute awarded totals for goals played.

## Coverage and limits

| Start included | End excluded | All IDs | Period source | Group rules | Eligible |
|---|---|---:|---:|---:|---:|
| 2016-01-01 | 2023-06-01 | 6,580 | 128 | 1,270 | 1,398 |
| 2023-06-01 | 2024-06-01 | 1,151 | 0 | 183 | 183 |
| 2024-06-01 | 2025-06-01 | 1,122 | 0 | 179 | 179 |
| 2025-06-01 | 2026-06-11 | 1,099 | 0 | 168 | 168 |

The three later windows cover 530 of 3,372 matches. Any comparison using this sample concerns European group matches. Declare the sample before comparing models. All windows have been explored. A retrospective score cannot establish a prospective World Cup forecast.

The [results provider](https://github.com/martj42/international_results) includes extra time in final totals. Its goal times are a diagnostic. Count minutes 1–90 as regulation under the observed stoppage-time convention and 91–120 as possible extra time. Keep multiple goals recorded in the same minute. Treat a scoreless row without events separately. Neither missing events nor a rounded minute establishes the period of a match. The event reconstruction agrees with all 128 overlapping period records, including eight scoreless fixtures. This check cannot certify other competitions. Two Gibraltar–Cayman Islands rows share a date and pair. Both IDs survive and neither receives an event assignment.

The backtest passes only permitted pre-match columns to prediction methods. Prior-day Elo and form can summarize earlier matches whose stored scores include extra time. That is a historical feature definition. These scores never substitute for missing 90-minute responses. Source corrections and the original publication dates of the data remain a limitation. The archived report still uses overlapping test periods and mixed-duration labels. The [match benchmark](https://jiany-s.github.io/WorldCup_ML/#results) uses the audited ledger.
