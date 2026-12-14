# Rebuilding the tournament simulation

Run the [research commands](https://github.com/Jiany-S/WorldCup_ML#rebuild-the-research-tables) in order.
After preparing research and targets, run `python scripts/tournament_study.py`
to rebuild all tournament outputs. The study uses no odds, network service or
saved tournament predictions. Its schedule was compiled after kickoff. The
exercise cannot establish what was forecast before the 2026 tournament.

## Which information enters the forecast?

At the opening of each tournament, use the prior day's full internal Elo table
and keep the fitted parameters and ratings fixed. For 2010 and 2014, train on
earlier World Cup group games from 1998 with ratings frozen at each opening.
For 2018, 2022 and 2026 use all eligible [regulation labels](regulation_targets.md)
before the opening. The available competitions and the volume of training data
change across these years. The final model uses 1,928 games through 18 November
2025 and ratings through 10 June 2026. Opponents in a simulated knockout game
depend only on simulated scores, group standings and the bracket.

The independent Poisson model uses the signed Elo difference and a home term
for the side playing in its own country. Each team's log goal rate is the
intercept plus the scaled own-minus-opponent Elo effect and any home effect.
Use a 730-day half-life, quadratic penalties of 20 for venue and 72 for scaled
Elo, and temperature 1. The internal Elo rank is available for auditing. It has
no coefficient here. Team-specific effects slightly improved exact-score loss
but raised raw win/draw/loss log loss on the development sample. We kept the
simpler model. The simulation needs goal rates, which the
direct three-outcome Elo benchmark does not supply.

## Tournament rules and approximations

- Follow the [2026 regulations](https://digitalhub.fifa.com/m/636f5c9c6f29771f/original/FWC2026_regulations_EN.pdf),
  articles 12–14 and Annex C, and the [FIFA knockout schedule](https://www.fifa.com/en/tournaments/mens/worldcup/2026/articles/knockout-stage-match-schedule-bracket).
  Apply head-to-head points, goal difference and goals to level teams. Repeat for
  remaining tied subsets, then compare overall goal difference and goals.
  Rank third-placed teams on overall points, goal difference and goals.
  The test digest covers all 495 sets of eight qualifying groups and all
  eight opponent positions in the order A, B, D, E, G, I, K, L.
- For 2010–22 use overall points, goal difference and goals before head-to-head
  criteria, as in the [2014 rules](https://www.uefa.com/MultimediaFiles/Download/competitions/Regulations/01/87/54/21/1875421_DOWNLOAD.pdf#page=52)
  and [2022 format](https://www.fifa.com/en/articles/world-cup-qatar-2022-group-a-guide-teams-fixtures-regulations).
  The historical tree models advancement through the final. It omits bronze
  matches and uses internal slot numbers. The 2026 tree includes the bronze match.
- Simulated conduct and official ranking histories are unavailable. Resolve
  remaining ties by seeded lot. Count each group with any such tie, paths with
  at least one group tie, and paths with a tie across the third-place cutoff.
  A group tie can affect positions even when the qualifiers remain unchanged.
- After a tied 90 minutes, draw extra-time goals at one third of each rate.
  If still level, draw a fair shootout. Change one assumption at a time in
  separate runs. Use neutral sites, one quarter of the rates for extra time,
  or a shootout win probability for A of logistic(0.15 × log(rate A / rate B))
  bounded to 40–60%. All variants reuse random numbers by match slot.

## Reading the files in `runs/tournament/`

| Files | Interpretation |
|---|---|
| `manifest.json`, `freezes.csv`, `snapshots.csv`, `fits.csv` | Hashes, versions, seeds, global rating dates and model fits. |
| `fixtures.csv`, `generated_pairs.csv` | 72 listed games and 6,768 ordered pair and venue combinations. The latter includes hypothetical venue signs. Check both against the same fitted rates. |
| `stages.csv`, `champions.csv` | Cumulative stage probabilities and 2026 title sensitivities. Qualification means reaching the first knockout round in the applicable format. |
| `sample_paths.csv`, `diagnostics.csv` | First simulated knockout path per policy, extra times, shootouts, venue adjustments and lot counts. |
| `stage_events.csv`, `stage_brier.csv` | Score each team reaching the last 16, last eight, semifinals, final and title separately. Average squared error over 32 teams, then equally across the five events. Lower is better. |
| `replay_predictions.csv`, `replay_scores.csv` | Regulation scores for groups, the host subset, and actual knockout pairings conditional on knowing the participants. Only the stage evaluation generates its own opponents. |
| `refits.csv` | Resample training years with replacement 32 times. Retain the date weights and freeze ratings. Use the same 1,500 paths per refit. |

Use 5,000 paths per earlier Cup and policy and 20,000 per 2026 policy, seed
1729. Year resampling uses seed 1730 and refit simulations use 1731.
The title simulation standard error is sqrt(p(1−p)/n) for a fixed fitted model.
The refit standard deviation also depends on finite shared draws and leaves
Elo histories and model assumptions fixed. Neither measures total uncertainty.
All historical replays are development checks. One realized tournament cannot
validate a team's title probability.
