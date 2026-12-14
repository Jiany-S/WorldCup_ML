"""Identify completed European group matches in the frozen international results."""

from collections import Counter, defaultdict

import pandas as pd


# Fixed membership, not inferred from future match appearances. See docs/regulation_targets.md.
ASSOCIATIONS = frozenset(
    "Albania|Andorra|Armenia|Austria|Azerbaijan|Belarus|Belgium|Bosnia and Herzegovina|Bulgaria|"
    "Croatia|Cyprus|Czech Republic|Denmark|England|Estonia|Faroe Islands|Finland|France|Georgia|"
    "Germany|Gibraltar|Greece|Hungary|Iceland|Israel|Italy|Kazakhstan|Kosovo|Latvia|Liechtenstein|"
    "Lithuania|Luxembourg|Malta|Moldova|Montenegro|Netherlands|North Macedonia|Northern Ireland|"
    "Norway|Poland|Portugal|Republic of Ireland|Romania|Russia|San Marino|Scotland|Serbia|Slovakia|"
    "Slovenia|Spain|Sweden|Switzerland|Turkey|Ukraine|Wales".split("|")
)

# Edition, competition, first and last group dates inclusive, teams, scheduled matches.
PHASES = (
    ("wcq_2018", "FIFA World Cup qualification", "2016-09-04", "2017-10-10", 54, 270),
    ("unl_2018", "UEFA Nations League", "2018-09-06", "2018-11-20", 55, 138),
    ("euroq_2020", "UEFA Euro qualification", "2019-03-21", "2019-11-19", 55, 250),
    ("unl_2020", "UEFA Nations League", "2020-09-03", "2020-11-18", 55, 162),
    ("wcq_2022", "FIFA World Cup qualification", "2021-03-24", "2021-11-16", 55, 250),
    ("unl_2022", "UEFA Nations League", "2022-06-01", "2022-09-27", 54, 156),
    ("euroq_2024", "UEFA Euro qualification", "2023-03-23", "2023-11-21", 53, 230),
    ("unl_2024", "UEFA Nations League", "2024-09-05", "2024-11-19", 54, 156),
    ("wcq_2026", "FIFA World Cup qualification", "2025-03-21", "2025-11-18", 54, 192),
)
EXCEPTIONS = {
    ("2020-11-15", "Romania", "Norway"): "administrative_result",
    ("2020-11-17", "Switzerland", "Ukraine"): "administrative_result",
    ("2023-10-16", "Belgium", "Sweden"): "abandoned",
    ("2024-11-15", "Romania", "Kosovo"): "forfeit",
}


def _check_phase(rows: pd.DataFrame, name: str, teams: int, matches: int) -> None:
    # A host can be on the same side twice. Check unordered pairs and complete groups.
    pairs = Counter(tuple(sorted(pair)) for pair in zip(rows.team_a, rows.team_b))
    opponents = defaultdict(set)
    for a, b in pairs:
        opponents[a].add(b)
        opponents[b].add(a)
    if len(rows) != matches or len(opponents) != teams or set(pairs.values()) != {2}:
        raise ValueError(f"Incomplete double round robin in {name}")
    for a, b in pairs:
        if a == b or opponents[a] | {a} != opponents[b] | {b}:
            raise ValueError(f"Group membership mismatch in {name}")


def apply_group_rules(targets: pd.DataFrame) -> pd.DataFrame:
    """Derive group targets from format and source agreement. Keep exceptions visible."""
    out = targets.copy()
    out["phase"] = pd.Series(index=out.index, dtype="string")
    europe = out.team_a.isin(ASSOCIATIONS) & out.team_b.isin(ASSOCIATIONS)
    for name, competition, start, end, teams, matches in PHASES:
        mask = europe & out.competition.eq(competition) & out.date.between(start, end)
        _check_phase(out[mask], name, teams, matches)
        out.loc[mask, "phase"] = name

    group = out.phase.notna()
    for (date, a, b), reason in EXCEPTIONS.items():
        exception = group & out.date.eq(pd.Timestamp(date)) & out.team_a.eq(a) & out.team_b.eq(b)
        if exception.sum() != 1:
            raise ValueError(f"Missing or ambiguous exception for {date} {a} v {b}")
        out.loc[exception, ["event_status", "label_status"]] = reason
        out.loc[exception, "candidate_available"] = False
        out.loc[exception, ["candidate_a", "candidate_b"]] = pd.NA
        group &= ~exception

    if not out.loc[group, "candidate_available"].all() or out.loc[group, "verified"].any():
        raise ValueError("Missing event evidence or conflicting source in group phase")
    for side in ("a", "b"):
        if not out.loc[group, f"candidate_{side}"].eq(out.loc[group, f"stored_{side}"]).fillna(False).all():
            raise ValueError("Group score and event totals disagree")
        out.loc[group, f"goals_{side}"] = out.loc[group, f"stored_{side}"]
    out.loc[group, "label_status"] = "group_rules"
    out["eligible"] = out.verified | group
    if not out.eligible.equals(out[["goals_a", "goals_b"]].notna().all(axis=1)):
        raise ValueError("Label availability and eligibility differ")
    return out
