# Fixture Prediction Input Sources

Compiled: 2026-06-21

## Purpose

This file documents the curated static fixture data in `data/processed/fixture_prediction_input.csv`.
The CSV contains FIFA World Cup 2026 group-stage fixtures only. Knockout fixtures are not included because the project simulator generates knockout paths from group-stage outcomes.

## Source Priority

FIFA official schedule pages were treated as the source of truth. Wikipedia group pages were used only as cross-checks for group membership, fixture ordering, dates, pairings, and venue text.

## FIFA Official Sources

- FIFA match schedule article: https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/match-schedule-fixtures-results-teams-stadiums
- FIFA scores and fixtures page: https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/scores-fixtures

## Wikipedia Cross-Checks

- Tournament page: https://en.wikipedia.org/wiki/2026_FIFA_World_Cup
- Group pages: `https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_Group_A` through `https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_Group_L`

## Manual Normalization Notes

- Team names use project-style English names where applicable.
- `United States` is used instead of `USA`.
- `South Korea` is used instead of FIFA-style `Korea Republic`.
- `Iran` is used instead of FIFA-style `IR Iran`.
- `Ivory Coast` is used instead of French-accented variants.
- `Cape Verde` is used consistently with the Wikipedia group pages.
- `Turkey` is used consistently with the Wikipedia group pages.
- Venue values use FIFA-style stadium labels with city text, for example `Mexico City Stadium, Mexico City`.

## Scope Notes

- The file contains exactly 72 group-stage fixtures.
- The file contains 12 groups, A through L, with 6 fixtures per group.
- No rows intentionally contain `TBD`, seed labels such as `A1`, `Winner Group`, `example`, or `placeholder` values.
- `neutral_site` is set to `true` for all fixtures.
