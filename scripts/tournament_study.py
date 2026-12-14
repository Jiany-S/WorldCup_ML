"""Frozen 32-team replay checks and a retrospective 48-team simulation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd
import scipy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts import build_team_elo_ratings
from scripts.replay_historical_world_cups import load_world_cup_inputs
from wc26.evaluation.metrics import PROBABILITY_COLUMNS
from wc26.evaluation.research import join_cohort
from wc26.evaluation.tournament_replay_metrics import match_replay_metrics, stage_scores
from wc26.models.research import FEATURES, forecast
from wc26.simulation.frozen import freeze, simulate


FREEZES = ["1998-06-09", "2002-05-30", "2006-06-08", "2010-06-10", "2014-06-11",
           "2018-06-13", "2022-11-19", "2026-06-10"]
SEED = 1729
ALIASES = {"Bosnia-Herzegovina": "Bosnia and Herzegovina"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def past_groups(raw, ratings):
    """Supply explicit early replay training years using completed WC group games."""
    games = pd.read_csv(raw)
    frames = []
    for date, last in zip(FREEZES[:4], ["1998-06-26", "2002-06-14", "2006-06-23", "2010-06-25"]):
        group = games[games.tournament.eq("FIFA World Cup") & games.date.gt(date) & games.date.le(last)]
        if len(group) != 48:
            raise ValueError("Incomplete early World Cup group history")
        data = group.rename(columns={"home_team": "team_a", "away_team": "team_b",
                                     "home_score": "goals_a", "away_score": "goals_b"}).copy()
        state = ratings[ratings.date.eq(date)].set_index("team")
        for key in ("rating", "rating_rank"):
            data[key + "_diff"] = data.team_a.map(state[key]) - data.team_b.map(state[key])
        data["venue_sign"] = (~data.neutral).astype(int)
        data["date"] = pd.to_datetime(data.date)
        frames.append(data)
    return pd.concat(frames, ignore_index=True)


def _inputs(root, out, rebuild):
    raw = root / "data/raw/international_results/results.csv"
    targets = root / "runs/research/targets"
    fixtures = root / "runs/research/fixture_prediction_input_rated.csv"
    labels, predictors = targets / "labels.csv", targets / "predictors.csv"
    config = root / "configs/data_sources.yaml"
    manifest = json.loads((targets / "manifest.json").read_text())
    base = json.loads((targets.parent / "inputs.json").read_text())
    for p in (raw, config, fixtures):
        if digest(p) != base["sha256"][p.relative_to(root).as_posix()]:
            raise ValueError(f"Changed research source: {p.name}")
    for p in (labels, predictors):
        if digest(p) != manifest["output_sha256"][p.name]:
            raise ValueError(f"Changed target source: {p.name}")
    snapshots = out / "snapshots.csv"
    dates = out / "freezes.csv"
    if rebuild:
        pd.DataFrame({"snapshot_date": FREEZES}).to_csv(dates, index=False)
        build_team_elo_ratings.main(["--matches", str(raw), "--config", str(config), "--snapshot-dates",
                                    str(dates), "--end-date", FREEZES[-1], "--output", str(snapshots)])
    sources = [raw, config, fixtures, predictors, labels, snapshots, dates,
               root / "src/wc26/simulation/third_place_combinations.json"]
    ratings = pd.read_csv(snapshots)
    if sorted(ratings.date.unique()) != FREEZES:
        raise ValueError("Missing rating freeze")
    training = join_cohort(pd.read_csv(labels), pd.read_csv(predictors))
    return ratings, training, past_groups(raw, ratings), sources


def _replay(root, year, sources):
    packs = root / "data/historical/world_cups"
    inputs, message = load_world_cup_inputs(packs, year)
    if not inputs:
        raise ValueError(message)
    sources.extend(sorted((packs / str(year)).glob("*.csv")))
    sources.extend(sorted((root / "data/raw/openfootball_worldcup").glob(f"{year}--*/cup*.txt")))
    frames = []
    for key in ("fixtures", "actual"):
        data = inputs[key].copy()
        for col in ("team_a", "team_b", "knockout_winner"):
            if col in data:
                data[col] = data[col].replace(ALIASES)
        frames.append(data)
    return frames


def _conditional(cup, fixtures, truth, neutral):
    predicted = cup.listed(fixtures, neutral)
    host = cup.listed(fixtures).venue_sign.ne(0)
    masks = {"group": predicted.stage.eq("group"), "host_group": predicted.stage.eq("group") & host,
             "conditional_knockout": predicted.stage.ne("group")}
    rows = []
    for subset, mask in masks.items():
        part = predicted.loc[mask]
        actual = truth[truth.fixture_id.isin(part.fixture_id)]
        metrics = match_replay_metrics(part, actual)
        rows.append(dict(subset=subset, matches=len(part), log_loss=metrics["match_log_loss"],
                         brier=metrics["match_brier_score"]))
    return predicted, pd.DataFrame(rows)


def _refits(train, fixtures, state, count, paths):
    rng = np.random.default_rng(SEED + 1)
    cohorts = [g for _, g in train.groupby(train.date.dt.year)]
    draws = []
    for i in range(count):
        selected = rng.integers(0, len(cohorts), size=len(cohorts))
        sample = pd.concat([cohorts[j] for j in selected], ignore_index=True)
        cup = freeze(2026, sample, fixtures, state)
        stages, _, _ = simulate(cup, paths, SEED + 2)
        draws.append(stages[["team", "champion_rate"]].assign(
            draw=i, paths=paths, years=",".join(str(cohorts[j].date.dt.year.iloc[0]) for j in selected),
            gradient=cup.fit["max_gradient"]))
    return pd.concat(draws, ignore_index=True)


def run(root=ROOT, *, rebuild=True, paths=20000, replay_paths=5000, refits=32, refit_paths=1500):
    """Regenerate all study tables together, with an input and output manifest."""
    out = root / "runs/tournament"
    out.mkdir(parents=True, exist_ok=True)
    ratings, training, early, sources = _inputs(root, out, rebuild)
    stages, scores, conditional, metrics, diagnostics, examples, fits = [], [], [], [], [], [], []
    for year in (2010, 2014, 2018, 2022, 2026):
        if year == 2026:
            rated = pd.read_csv(root / "runs/research/fixture_prediction_input_rated.csv")
            fixtures = rated[["fixture_id", "date", "stage", "group", "team_a", "team_b", "venue"]].copy()
        else:
            fixtures, truth = _replay(root, year, sources)
        cutoff = pd.Timestamp(fixtures.date.min())
        state = ratings[ratings.date.eq(str((cutoff - pd.Timedelta(days=1)).date()))]
        history = early if year <= 2014 else training
        train = history[history.date < cutoff][["date", "goals_a", "goals_b", *FEATURES]].copy()
        if train.isna().any().any():
            raise ValueError(f"Incomplete training input in {year}")
        cup = freeze(year, train, fixtures, state)
        fits.append(dict(year=year, source="prior WC groups" if year <= 2014 else "audited labels",
                         cutoff=cutoff.date(), rows=len(train), first=train.date.min().date(),
                         last=train.date.max().date(), **cup.fit))
        policies = {"primary": {}, "neutral": {"neutral": True}}
        if year == 2026:
            policies.update(shorter_extra={"extra": .25}, tilted_penalties={"penalty_alpha": .15})
        for policy, kwargs in policies.items():
            n = paths if year == 2026 else replay_paths
            tags = dict(year=year, policy=policy)
            stage, details, trace = simulate(cup, n, SEED, **kwargs)
            stages.append(stage.assign(**tags))
            examples.append(trace.assign(**tags))
            diagnostics.append(dict(**tags, n=n, **details))
            if year != 2026:
                scores.append(stage_scores(stage, truth).assign(**tags))
                rows, losses = _conditional(cup, fixtures, truth, policy == "neutral")
                conditional.append(rows.assign(**tags))
                metrics.append(losses.assign(**tags))
        print(f"{year}: {len(train)} training rows, {n} simulations per policy", flush=True)

    # Last fit is 2026. Independently construct the listed predictors and check
    # that the pair lookup and the benchmark model produce the same distribution.
    listed = cup.listed(fixtures)
    direct = rated[["team_a", "team_b", "rating_diff", "rating_rank_diff"]].copy()
    direct["venue_sign"] = listed.venue_sign
    p, rates, _ = forecast("poisson_elo", train, direct, cutoff)
    np.testing.assert_allclose(listed.rating_diff, direct.rating_diff, rtol=0, atol=0)
    np.testing.assert_allclose(listed[PROBABILITY_COLUMNS], p, rtol=0, atol=1e-12)
    np.testing.assert_allclose(listed[["lambda_a", "lambda_b"]], rates, rtol=0, atol=1e-12)
    state = state.set_index("team")
    rank_changes = 0
    for side in ("a", "b"):
        name = "team_" + side
        listed["rating_" + side] = listed[name].map(state.rating)
        listed["rating_rank_" + side] = listed[name].map(state.rating_rank)
        rank_changes += int(listed["rating_rank_" + side].ne(rated["rating_rank_" + side]).sum())
    draws = _refits(train, fixtures, state.reset_index(), refits, refit_paths)
    all_stages = pd.concat(stages, ignore_index=True)
    champions = all_stages[all_stages.year.eq(2026)].pivot(index="team", columns="policy", values="champion_rate")
    champions["mc_se"] = np.sqrt(champions.primary * (1 - champions.primary) / paths)
    champions["refit_sd"] = draws.groupby("team").champion_rate.std()
    all_scores = pd.concat(scores, ignore_index=True)
    briers = all_scores.groupby(["year", "policy", "stage"]).squared_error.mean().unstack()
    briers["mean_brier"] = briers.mean(axis=1)
    tables = dict(fixtures=listed, generated_pairs=cup.pairs, stages=all_stages, fits=pd.DataFrame(fits),
                  champions=champions.sort_values("primary", ascending=False).reset_index(),
                  stage_events=all_scores, stage_brier=briers.reset_index(), refits=draws,
                  replay_predictions=pd.concat(conditional), replay_scores=pd.concat(metrics),
                  sample_paths=pd.concat(examples), diagnostics=pd.DataFrame(diagnostics).fillna(0))
    record = dict(seed=SEED, paths=paths, replay_paths=replay_paths, refits=refits, refit_paths=refit_paths,
                  rating_rank_changes=rank_changes, model="poisson_elo", temperature=1.,
                  python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                  scipy=scipy.__version__, input_sha256={p.relative_to(root).as_posix(): digest(p) for p in sources},
                  output_sha256={})
    for name, frame in tables.items():
        path = out / (name + ".csv")
        frame.to_csv(path, index=False, lineterminator="\n")
        record["output_sha256"][path.name] = digest(path)
    (out / "manifest.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(tables["champions"].head(5).to_string(index=False))
    print(briers.mean_brier.unstack().to_string())


if __name__ == "__main__":
    run()
