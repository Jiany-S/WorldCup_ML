"""Simulate the 32- and 48-team formats from a frozen regulation score distribution."""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.special import expit, pdtr
from scipy.stats import poisson

from wc26.evaluation.metrics import PROBABILITY_COLUMNS, validate_probability_columns
from wc26.models.research import FEATURES, forecast
from wc26.simulation import rules_2026 as rules


HOSTS = {2010: "South Africa", 2014: "Brazil", 2018: "Russia", 2022: "Qatar"}
STAGES = ("reach_round_of_32", "reach_round_of_16", "reach_quarter_final",
          "reach_semi_final", "reach_final", "champion")
HISTORICAL_SEEDS = [("A1", "B2"), ("C1", "D2"), ("E1", "F2"), ("G1", "H2"),
                    ("B1", "A2"), ("D1", "C2"), ("F1", "E2"), ("H1", "G2")]


def country(year, venue):
    """Return the match country, rejecting unknown sites on the audited path."""
    if year in HOSTS:
        return HOSTS[year]
    value = rules.venue_country(venue)
    if year != 2026 or value is None:
        raise ValueError(f"Unknown tournament venue: {year}, {venue}")
    return value


@dataclass
class FrozenCup:
    """One pair table shared by published fixtures and generated opponents."""

    year: int
    teams: list[str]
    groups: pd.DataFrame
    pairs: pd.DataFrame
    rates: np.ndarray
    fit: dict

    def listed(self, fixtures: pd.DataFrame, neutral=False) -> pd.DataFrame:
        """Resolve static or conditional fixtures at the same rates as a generated game."""
        keys = ["team_a", "team_b", "venue_sign"]
        # Discard stale values even when the caller supplies a previously rated fixture.
        frame = fixtures.drop(columns=self.pairs.columns.difference(keys), errors="ignore").copy()
        frame["country"] = [country(self.year, v) for v in frame.venue]
        frame["venue_sign"] = 0 if neutral else (
            frame.team_a.eq(frame.country).astype(int) - frame.team_b.eq(frame.country).astype(int)
        )
        frame["neutral_site"] = frame.venue_sign.eq(0)
        out = frame.merge(self.pairs, on=keys, validate="m:1", how="left")
        validate_probability_columns(out)
        return out


def freeze(year, train, fixtures, snapshot):
    """Fit once and precompute both sides of every venue scenario at the issue cutoff."""
    cols = ["fixture_id", "date", "group", "team_a", "team_b", "venue"]
    groups = fixtures.loc[fixtures.stage.eq("group"), cols].copy()
    teams = sorted(set(groups.team_a) | set(groups.team_b))
    expected = 48 if year == 2026 else 32
    labels = list("ABCDEFGHIJKL"[:expected // 4])
    if len(teams) != expected or sorted(groups.group.unique()) != labels or not groups.fixture_id.is_unique:
        raise ValueError("Unexpected tournament population")
    for _, g in groups.groupby("group"):
        pairs = {tuple(sorted(pair)) for pair in zip(g.team_a, g.team_b)}
        names = sorted(set(g.team_a) | set(g.team_b))
        if len(names) != 4 or len(g) != 6 or pairs != set(combinations(names, 2)):
            raise ValueError("Expected every within-group pairing exactly once")
    cutoff = pd.to_datetime(groups.date).min()
    if not pd.to_datetime(snapshot.date).eq(cutoff - pd.Timedelta(days=1)).all():
        raise ValueError("Ratings must come from the day before the opening match")
    state = snapshot.set_index("team")
    if not state.index.is_unique:
        raise ValueError("Duplicate frozen rating")
    state = state.reindex(teams)
    if not np.isfinite(state[["rating", "rating_rank"]].to_numpy()).all():
        raise ValueError("Missing frozen rating or rank")
    n = len(teams)
    i, j = np.where(~np.eye(n, dtype=bool))
    i, j = np.tile(i, 3), np.tile(j, 3)
    sign = np.repeat([-1, 0, 1], n * (n - 1))
    pairs = pd.DataFrame(dict(team_a=np.array(teams)[i], team_b=np.array(teams)[j], venue_sign=sign))
    for feature in ("rating", "rating_rank"):
        values = state[feature].to_numpy()
        pairs[feature + "_diff"] = values[i] - values[j]
    p, rates, fit = forecast("poisson_elo", train, pairs[list(FEATURES)], cutoff)
    if not np.isfinite(rates).all() or (rates <= 0).any():
        raise ValueError("Invalid frozen Poisson distribution")
    pairs[PROBABILITY_COLUMNS] = p
    pairs[["lambda_a", "lambda_b"]] = rates
    table = np.full((3, n, n, 2), np.nan)
    table[sign + 1, i, j] = rates
    np.testing.assert_allclose(table[::-1].swapaxes(1, 2)[:, :, :, ::-1], table, atol=1e-12, rtol=0)
    return FrozenCup(year, teams, groups, pairs, table, fit)


def rank_groups(goals, lots, modern):
    """Rank draws of four-team score matrices. Return positions and unresolved ties."""
    other = goals.swapaxes(1, 2)
    points = (goals > other) * 3 + (goals == other)
    points[:, np.arange(4), np.arange(4)] = 0
    metrics = (points, goals - other, goals)
    total, gd, gf = (m.sum(axis=2) for m in metrics)
    keys = [total] if modern else [total, gd, gf]
    tied = np.ones(goals.shape, dtype=bool)
    for key in keys:
        tied &= key[:, :, None] == key[:, None, :]
    # Recompute the mini-table only for the teams still level after all three
    # head-to-head criteria. At most three passes can split four teams.
    for _ in range(3 if modern else 1):
        mini = [(m * tied).sum(axis=2) for m in metrics]
        keys.extend(mini)
        previous = tied.copy()
        for key in mini:
            tied &= key[:, :, None] == key[:, None, :]
        if np.array_equal(previous, tied):
            break
    if modern:
        keys.extend((gd, gf))
        for key in (gd, gf):
            tied &= key[:, :, None] == key[:, None, :]
    order = np.lexsort([lots] + [-x for x in reversed(keys)], axis=1)
    unresolved = (tied.sum(axis=(1, 2)) > 4)
    return order, (total, gd, gf), unresolved


def _group_phase(cup, n, rng, neutral, counts):
    numbers = {team: i for i, team in enumerate(cup.teams)}
    modern = cup.year == 2026
    seeds, thirds, third_scores = {}, [], []
    group_ties = np.zeros(n, bool)
    for label, rows in cup.listed(cup.groups, neutral).groupby("group", sort=True):
        names = sorted(set(rows.team_a) | set(rows.team_b))
        indices = np.array([numbers[t] for t in names])
        goals = np.zeros((n, 4, 4), dtype=np.int16)
        for row in rows.itertuples():
            a, b = names.index(row.team_a), names.index(row.team_b)
            for u, v, rate in ((a, b, row.lambda_a), (b, a, row.lambda_b)):
                cdf = pdtr(np.arange(51), rate)
                if 1 - cdf[-1] > 1e-12:
                    raise ValueError("Goal grid too short")
                goals[:, u, v] = np.searchsorted(cdf, rng.random(n))
        order, totals, unresolved = rank_groups(goals, rng.random((n, 4)), modern)
        counts["group_lot_tables"] += int(unresolved.sum())
        group_ties |= unresolved
        seeds[label + "1"] = indices[order[:, 0]]
        seeds[label + "2"] = indices[order[:, 1]]
        thirds.append(indices[order[:, 2]])
        third_scores.append(np.array([x[np.arange(n), order[:, 2]] for x in totals]))
    counts["paths_with_group_lot"] = int(group_ties.sum())
    if not modern:
        return [(seeds[a], seeds[b]) for a, b in HISTORICAL_SEEDS]

    points, gd, gf = np.stack(third_scores, axis=2)
    order = np.lexsort((rng.random((n, 12)), -gf, -gd, -points), axis=1)
    idx = np.arange(n)
    cut_tie = np.logical_and.reduce([x[idx, order[:, 7]] == x[idx, order[:, 8]] for x in (points, gd, gf)])
    counts["third_cut_lot_paths"] = int(cut_tie.sum())
    # Each bit mask denotes the eight qualifying groups, independent of third-place order.
    masks = (1 << order[:, :8]).sum(axis=1)
    hosts = rules.THIRD_PLACE_HOST_SEEDS
    lookup = np.full((4096, len(hosts)), -1, dtype=int)
    for key, row in rules._load_third_place_combination_map().items():
        lookup[sum(1 << (ord(x) - 65) for x in key)] = [ord(row[h]) - 65 for h in hosts]
    assignments = lookup[masks]
    if not np.array_equal(np.sort(assignments, axis=1), np.sort(order[:, :8], axis=1)):
        raise ValueError("Invalid third-place assignment")
    rounds = {m: (seeds[a], seeds[b]) for m, (a, b) in rules.ROUND_OF_32_FIXED_MATCHES.items()}
    thirds = np.column_stack(thirds)
    for number, host in rules.ROUND_OF_32_THIRD_PLACE_HOSTS.items():
        rounds[number] = seeds[host], thirds[idx, assignments[:, hosts.index(host)]]
    return [rounds[i] for i in range(73, 89)]


def simulate(cup: FrozenCup, n: int, seed: int, *, neutral=False, extra=1/3, penalty_alpha=0.):
    """Use matched random numbers for each match slot across all policy scenarios."""
    if n < 1 or extra <= 0:
        raise ValueError("Expected positive simulations and extra-time scale")
    counts = Counter()
    rng = np.random.default_rng(seed)
    opening = _group_phase(cup, n, rng, neutral, counts)
    nteams = len(cup.teams)
    reached = {stage: np.zeros(nteams, dtype=int) for stage in STAGES}
    winners, losers, trace = {}, {}, []
    modern = cup.year == 2026
    first = 73 if modern else 49
    for number in range(first, 105 if modern else 64):
        if number < first + len(opening):
            a, b = opening[number - first]
            stage = "round_of_32" if modern else "round_of_16"
        elif modern:
            stage, one, two = rules.KNOCKOUT_PROGRESSIONS[number]
            pool = losers if stage == "third_place" else winners
            a, b = pool[one], pool[two]
        else:
            stage = "quarter_final" if number < 61 else "semi_final" if number < 63 else "final"
            one = 49 + 2 * (number - 57)
            a, b = winners[one], winners[one + 1]
        if np.any(a == b):
            raise ValueError("Self match in knockout bracket")
        if stage != "third_place":
            reached["reach_" + stage] += np.bincount(np.r_[a, b], minlength=nteams)
        venue = rules.KNOCKOUT_MATCH_INFO[number]["venue"] if modern else ""
        host = cup.teams.index(country(cup.year, venue)) if not neutral else -1
        sign = (a == host).astype(int) - (b == host).astype(int)
        rates = cup.rates[sign + 1, a, b]
        # Draw the same dimensions even if fewer games reach extra time.
        # scipy's discrete inverse CDF returns -1 at exactly zero.
        u = np.maximum(rng.random((n, 5)), np.finfo(float).tiny)
        goals = poisson.ppf(u[:, :2], rates).astype(int)
        tied = goals[:, 0] == goals[:, 1]
        additional = np.zeros_like(goals)
        additional[tied] = poisson.ppf(u[tied, 2:4], rates[tied] * extra).astype(int)
        diff = goals[:, 0] - goals[:, 1] + additional[:, 0] - additional[:, 1]
        penalty = np.clip(expit(penalty_alpha * np.log(rates[:, 0] / rates[:, 1])), .4, .6)
        win = (diff > 0) | ((diff == 0) & (u[:, 4] < penalty))
        winners[number], losers[number] = np.where(win, a, b), np.where(win, b, a)
        counts["extra_times"] += int(tied.sum())
        counts["shootouts"] += int((diff == 0).sum())
        counts["knockout_host_games"] += int((sign != 0).sum())
        trace.append(dict(slot=number, stage=stage, team_a=cup.teams[a[0]], team_b=cup.teams[b[0]],
                          venue=venue, venue_sign=sign[0], lambda_a=rates[0, 0], lambda_b=rates[0, 1],
                          goals_a=goals[0, 0], goals_b=goals[0, 1], extra_a=additional[0, 0],
                          extra_b=additional[0, 1], penalties=diff[0] == 0, winner=cup.teams[winners[number][0]]))
    reached["champion"] = np.bincount(winners[number], minlength=nteams)
    stages = STAGES if modern else STAGES[1:]
    totals = np.stack([reached[key] for key in stages])
    expected = np.array([32, 16, 8, 4, 2, 1])[-len(stages):] * n
    if not np.array_equal(totals.sum(axis=1), expected) or (np.diff(totals, axis=0) > 0).any() or totals.max() > n:
        raise ValueError("Stage counts violate tournament progression")
    table = pd.DataFrame({"team": cup.teams, **{key + "_rate": reached[key] / n for key in stages}})
    table["qualify_rate"] = table[stages[0] + "_rate"]
    table["champion_mc_se"] = np.sqrt(table.champion_rate * (1 - table.champion_rate) / n)
    return table, dict(counts), pd.DataFrame(trace)
