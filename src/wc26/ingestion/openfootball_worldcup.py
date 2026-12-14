"""Local OpenFootball World Cup snapshot normalization."""

from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Iterable, Mapping

import pandas as pd

from wc26.ingestion.harmonize import normalize_team_columns
from wc26.utils.parsing import parse_bool


DEFAULT_TOURNAMENTS = (1986, 1990, 1994, 1998, 2002, 2006, 2010, 2014, 2018, 2022)
REQUIRED_RAW_COLUMNS = ("tournament_year", "date", "stage", "team_a", "team_b", "goals_a", "goals_b")
OUTPUT_COLUMNS = [
    "tournament_year",
    "date",
    "stage",
    "group",
    "team_a",
    "team_b",
    "goals_a",
    "goals_b",
    "neutral_site",
    "source",
    "source_match_id",
]
MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}
DATE_ONLY_RE = re.compile(
    r"^(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+)?(?:(?P<day1>\d{1,2})\s+(?P<month1>[A-Za-z]+)|(?P<month2>[A-Za-z]+)\s+(?P<day2>\d{1,2}))\s*$",
    re.IGNORECASE,
)
INLINE_DATE_RE = re.compile(
    r"^(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+)?(?:(?P<day1>\d{1,2})\s+(?P<month1>[A-Za-z]+)|(?P<month2>[A-Za-z]+)\s+(?P<day2>\d{1,2}))\s+",
    re.IGNORECASE,
)
TIME_RE = re.compile(r"^\d{1,2}:\d{2}(?:\s+UTC[+-]\d+)?\s+")
SCORE_RE = re.compile(r"(?P<goals_a>\d+)\s*-\s*(?P<goals_b>\d+)")
EXTRA_TIME_RE = re.compile(
    r"^\s*a\.e\.t\.?\s*\((\d+)-(\d+)(?:,\s*\d+-\d+)?\)"
    r"(?:,\s*(\d+)-(\d+)\s*pen\.?)?",
    re.IGNORECASE,
)
GROUP_HEADER_RE = re.compile(r"Group\s+(?P<group>[A-Z])(?:\s+\||\b)", re.IGNORECASE)


def _empty_world_cup_matches() -> pd.DataFrame:
    return pd.DataFrame(columns=OUTPUT_COLUMNS)


def _clean_optional_text(value: object) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _source_match_id(row: pd.Series, source: str) -> str:
    existing = _clean_optional_text(row.get("source_match_id"))
    if existing:
        return existing
    parts = [source, row.get("tournament_year"), row.get("date"), row.get("stage"), row.get("team_a"), row.get("team_b")]
    digest = hashlib.sha1("|".join("" if pd.isna(part) else str(part) for part in parts).encode("utf-8")).hexdigest()[:16]
    return f"{source}_{digest}"


def _parse_neutral(value: object) -> bool:
    if pd.isna(value) or str(value).strip() == "":
        return True
    return parse_bool(value)


def _candidate_files(raw_dir: Path, tournaments: Iterable[int]) -> list[Path]:
    candidates = [raw_dir / "world_cup_matches_raw.csv"]
    for year in tournaments:
        candidates.extend(
            [
                raw_dir / f"{year}.csv",
                raw_dir / f"worldcup_{year}.csv",
                raw_dir / f"world_cup_{year}.csv",
            ]
        )
    return candidates


def _openfootball_tournament_dirs(raw_dir: Path, tournaments: Iterable[int]) -> list[Path]:
    years = {int(year) for year in tournaments}
    if not raw_dir.exists():
        return []
    dirs = []
    for child in raw_dir.iterdir():
        if not child.is_dir():
            continue
        match = re.match(r"(?P<year>\d{4})--", child.name)
        if match and int(match.group("year")) in years:
            dirs.append(child)
    return sorted(dirs)


def _parse_year_from_dir(path: Path) -> int:
    match = re.match(r"(?P<year>\d{4})--", path.name)
    if not match:
        raise ValueError(f"Cannot infer tournament year from OpenFootball directory: {path}")
    return int(match.group("year"))


def _parse_date_parts(match: re.Match[str], tournament_year: int) -> date:
    day_text = match.group("day1") or match.group("day2")
    month_text = match.group("month1") or match.group("month2")
    month = MONTHS[month_text.lower()]
    return date(tournament_year, month, int(day_text))


def _strip_inline_date(text: str, tournament_year: int) -> tuple[date | None, str]:
    match = INLINE_DATE_RE.match(text)
    if not match:
        return None, text
    return _parse_date_parts(match, tournament_year), text[match.end() :].strip()


def _date_only(text: str, tournament_year: int) -> date | None:
    match = DATE_ONLY_RE.match(text)
    if not match:
        return None
    month_text = match.group("month1") or match.group("month2")
    if month_text.lower() not in MONTHS:
        return None
    return _parse_date_parts(match, tournament_year)


def _stage_from_header(text: str) -> tuple[str | None, str | None]:
    clean = text.replace("\u25aa", "").strip()
    group_match = re.match(r"Group\s+(?P<group>[A-Z])$", clean, re.IGNORECASE)
    if group_match:
        return "group", group_match.group("group").upper()
    normalized = clean.lower().replace("-", " ")
    if normalized.startswith("round of 16"):
        return "round_of_16", None
    if normalized.startswith("quarter"):
        return "quarter_final", None
    if normalized.startswith("semi"):
        return "semi_final", None
    if "third place" in normalized:
        return "third_place", None
    if normalized == "final":
        return "final", None
    return None, None


def _teams_from_group_definitions(lines: list[str]) -> list[str]:
    teams: list[str] = []
    for line in lines:
        if "|" not in line:
            continue
        if not GROUP_HEADER_RE.match(line.strip()):
            continue
        _, team_text = line.split("|", 1)
        teams.extend(part.strip() for part in re.split(r"\s{2,}", team_text.strip()) if part.strip())
    return list(dict.fromkeys(teams))


def _match_candidate_at_end(text: str, candidates: list[str]) -> str | None:
    clean = " ".join(text.strip().split())
    for candidate in sorted(candidates, key=len, reverse=True):
        if clean == candidate or clean.endswith(f" {candidate}"):
            return candidate
    return clean or None


def _parse_match_line(
    line: str,
    *,
    tournament_year: int,
    source_file: Path,
    current_stage: str | None,
    current_group: str | None,
    current_date: date | None,
    team_candidates: list[str],
    include_periods: bool = False,
) -> dict[str, object] | None:
    score_match = SCORE_RE.search(line)
    if not score_match:
        return None

    parsed_date, left = _strip_inline_date(line[: score_match.start()].strip(), tournament_year)
    match_date = parsed_date or current_date
    if match_date is None or current_stage is None:
        return None
    left = TIME_RE.sub("", left).strip()
    team_b_from_left: str | None = None
    if re.search(r"\s+v\s+", left):
        team_a_text, team_b_text = re.split(r"\s+v\s+", left, maxsplit=1)
        team_a = _match_candidate_at_end(team_a_text, team_candidates)
        team_b_from_left = _match_candidate_at_end(team_b_text, team_candidates)
    else:
        team_a = _match_candidate_at_end(left, team_candidates)
    if not team_a:
        return None

    right = line[score_match.end() :]
    before_venue, _, venue = right.partition("@")
    team_b = team_b_from_left or _match_candidate_at_end(before_venue, team_candidates)
    if not team_b:
        return None

    line_digest = hashlib.sha1(f"{source_file.parent.name}/{source_file.name}|{match_date}|{line}".encode("utf-8")).hexdigest()[:16]
    final = (int(score_match.group("goals_a")), int(score_match.group("goals_b")))
    periods = _period_goals(before_venue, final, current_stage) if include_periods else {}
    return {
        "tournament_year": tournament_year,
        "date": match_date,
        "stage": current_stage,
        "group": current_group if current_stage == "group" else None,
        "team_a": team_a,
        "team_b": team_b,
        "goals_a": final[0],
        "goals_b": final[1],
        **periods,
        "neutral_site": True,
        "source": "openfootball_worldcup",
        "source_match_id": f"{source_file.parent.name}/{source_file.name}:{line_digest}",
        "venue": venue.strip() or None,
    }


def _period_goals(tail: str, final: tuple[int, int], stage: str) -> dict[str, object]:
    """Decode the 2010–22 notation. A plain parenthesized score is half-time."""
    match = EXTRA_TIME_RE.match(tail)
    if not match:
        if re.search(r"\b(?:a\.?e\.?t|pen|extra time)\b", tail, re.I) or (stage != "group" and final[0] == final[1]):
            raise ValueError(f"Missing or ambiguous regulation score after {final}: {tail}")
        return {"regulation_a": final[0], "regulation_b": final[1], "decided_by": "regular_time"}

    a, b, pa, pb = match.groups()
    if stage == "group" or int(a) != int(b) or int(a) > min(final):
        raise ValueError(f"Inconsistent extra-time score after {final}: {tail}")
    if (final[0] == final[1]) != (pa is not None) or (pa is not None and int(pa) == int(pb)):
        raise ValueError(f"Inconsistent shootout score after {final}: {tail}")
    return {
        "regulation_a": int(a), "regulation_b": int(b),
        "shootout_goals_a": int(pa) if pa is not None else None,
        "shootout_goals_b": int(pb) if pb is not None else None,
        "decided_by": "penalties" if pa is not None else "extra_time",
    }


def parse_openfootball_text_file(
    path: Path, tournament_year: int, team_candidates: list[str], *, include_periods: bool = False,
) -> pd.DataFrame:
    """Parse an OpenFootball cup.txt/cup_finals.txt match file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    candidates = list(dict.fromkeys(team_candidates + _teams_from_group_definitions(lines)))
    rows: list[dict[str, object]] = []
    current_stage: str | None = None
    current_group: str | None = None
    current_date: date | None = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("=") or line.startswith("#") or line.startswith("("):
            continue
        stage, group = _stage_from_header(line)
        if stage:
            current_stage = stage
            current_group = group
            continue
        parsed_date = _date_only(line, tournament_year)
        if parsed_date is not None:
            current_date = parsed_date
            continue
        row = _parse_match_line(
            line,
            tournament_year=tournament_year,
            source_file=path,
            current_stage=current_stage,
            current_group=current_group,
            current_date=current_date,
            team_candidates=candidates,
            include_periods=include_periods,
        )
        if row is not None:
            rows.append(row)

    return pd.DataFrame(rows)


def load_openfootball_text_snapshot(
    raw_dir: str | Path,
    *,
    tournaments: Iterable[int] = DEFAULT_TOURNAMENTS,
    alias_map: Mapping[str, str] | None = None,
    source: str = "openfootball_worldcup",
    include_periods: bool = False,
) -> pd.DataFrame:
    """Load OpenFootball directory snapshots containing cup.txt files."""
    frames = []
    for tournament_dir in _openfootball_tournament_dirs(Path(raw_dir), tournaments):
        year = _parse_year_from_dir(tournament_dir)
        group_lines = []
        cup_path = tournament_dir / "cup.txt"
        if cup_path.exists():
            group_lines = cup_path.read_text(encoding="utf-8").splitlines()
        team_candidates = _teams_from_group_definitions(group_lines)
        for file_name in ("cup.txt", "cup_finals.txt"):
            path = tournament_dir / file_name
            if path.exists():
                parsed = parse_openfootball_text_file(path, year, team_candidates, include_periods=include_periods)
                if not parsed.empty:
                    frames.append(parsed)
    if not frames:
        return _empty_world_cup_matches()
    raw = pd.concat(frames, ignore_index=True)
    normalized = normalize_world_cup_matches(raw, tournaments=tournaments, alias_map=alias_map, source=source)
    if not include_periods:
        return normalized
    fields = ["source_match_id", "regulation_a", "regulation_b", "decided_by", "shootout_goals_a", "shootout_goals_b"]
    return normalized.merge(raw.reindex(columns=fields), on="source_match_id", validate="1:1")


def normalize_world_cup_matches(
    raw: pd.DataFrame,
    *,
    tournaments: Iterable[int] = DEFAULT_TOURNAMENTS,
    alias_map: Mapping[str, str] | None = None,
    source: str = "openfootball_worldcup",
) -> pd.DataFrame:
    """Normalize local World Cup result rows into the world_cup_matches contract."""
    missing = [col for col in REQUIRED_RAW_COLUMNS if col not in raw.columns]
    if missing:
        raise ValueError(f"Missing required World Cup raw columns: {missing}")

    working = raw.copy()
    working["tournament_year"] = pd.to_numeric(working["tournament_year"], errors="coerce").astype("Int64")
    working["date"] = pd.to_datetime(working["date"], errors="coerce").dt.date
    working["goals_a"] = pd.to_numeric(working["goals_a"], errors="coerce")
    working["goals_b"] = pd.to_numeric(working["goals_b"], errors="coerce")
    if "group" not in working.columns:
        working["group"] = None
    if "neutral_site" in working.columns:
        working["neutral_site"] = working["neutral_site"].map(_parse_neutral)
    else:
        working["neutral_site"] = True
    if "source_match_id" not in working.columns:
        working["source_match_id"] = None

    required_non_null = ["tournament_year", "date", "stage", "team_a", "team_b", "goals_a", "goals_b"]
    working = working.dropna(subset=required_non_null).copy()
    working = working[working["tournament_year"].astype(int).isin({int(year) for year in tournaments})]
    working["stage"] = working["stage"].astype(str).str.strip()
    working["group"] = working["group"].map(_clean_optional_text)
    working["team_a"] = working["team_a"].astype(str).str.strip()
    working["team_b"] = working["team_b"].astype(str).str.strip()
    working = working[(working["stage"] != "") & (working["team_a"] != "") & (working["team_b"] != "")]
    working["goals_a"] = working["goals_a"].astype(int)
    working["goals_b"] = working["goals_b"].astype(int)
    working = normalize_team_columns(working, columns=("team_a", "team_b"), alias_map=alias_map)
    working["source"] = source
    working["source_match_id"] = working.apply(lambda row: _source_match_id(row, source), axis=1)

    if working.empty:
        return _empty_world_cup_matches()
    return working[OUTPUT_COLUMNS].sort_values(["tournament_year", "date", "source_match_id"]).reset_index(drop=True)


def load_openfootball_worldcup_snapshot(
    raw_dir: str | Path,
    *,
    tournaments: Iterable[int] = DEFAULT_TOURNAMENTS,
    allow_missing: bool = False,
    alias_map: Mapping[str, str] | None = None,
    source: str = "openfootball_worldcup",
) -> pd.DataFrame:
    """Load local World Cup snapshots, preferring a normalized fallback CSV."""
    raw_path = Path(raw_dir)
    files = [path for path in _candidate_files(raw_path, tournaments) if path.exists()]
    if not files:
        text_dirs = _openfootball_tournament_dirs(raw_path, tournaments)
        if text_dirs:
            return load_openfootball_text_snapshot(
                raw_path,
                tournaments=tournaments,
                alias_map=alias_map,
                source=source,
            )
        message = (
            f"Missing OpenFootball World Cup snapshot under {raw_path}. "
            "Place world_cup_matches_raw.csv there, per-year CSV files such as 2022.csv, "
            "or OpenFootball folders such as 2022--qatar/cup.txt."
        )
        if allow_missing:
            return _empty_world_cup_matches()
        raise FileNotFoundError(message)

    frames = [pd.read_csv(path) for path in files]
    raw = pd.concat(frames, ignore_index=True)
    return normalize_world_cup_matches(raw, tournaments=tournaments, alias_map=alias_map, source=source)
