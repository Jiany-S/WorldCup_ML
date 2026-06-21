"""Optional player-data validation, coverage, and team aggregate helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd


SQUAD_REQUIRED_COLUMNS = ("as_of_date", "team", "player_name", "position", "club", "league", "source")
SEASON_REQUIRED_COLUMNS = ("player_name", "season", "club", "league", "competition", "minutes", "goals", "assists", "source")
INTERNATIONAL_REQUIRED_COLUMNS = (
    "player_name",
    "team",
    "competition",
    "tournament_year",
    "matches",
    "starts",
    "minutes",
    "goals",
    "assists",
    "source",
)
AGGREGATE_REQUIRED_COLUMNS = (
    "team",
    "as_of_date",
    "squad_size",
    "avg_player_minutes_last_5_seasons",
    "total_goals_last_5_seasons",
    "total_assists_last_5_seasons",
    "missing_player_stats_rate",
    "source_coverage_score",
)
COVERAGE_COLUMNS = (
    "entity_type",
    "entity_name",
    "source",
    "expected_fields",
    "present_fields",
    "missing_fields",
    "coverage_score",
    "blocking_for_report",
    "notes",
)
TEMPLATE_MARKERS = ("example", "template", "placeholder")
TOP5_LEAGUE_MARKERS = ("premier league", "la liga", "serie a", "bundesliga", "ligue 1")


def _coverage_row(
    *,
    entity_type: str,
    entity_name: str,
    source: str,
    expected_fields: Iterable[str],
    present_fields: Iterable[str],
    missing_fields: Iterable[str],
    coverage_score: float,
    blocking_for_report: bool,
    notes: str,
) -> dict[str, object]:
    return {
        "entity_type": entity_type,
        "entity_name": entity_name,
        "source": source,
        "expected_fields": "|".join(expected_fields),
        "present_fields": "|".join(present_fields),
        "missing_fields": "|".join(missing_fields),
        "coverage_score": round(float(coverage_score), 4),
        "blocking_for_report": bool(blocking_for_report),
        "notes": notes,
    }


def empty_coverage_report() -> pd.DataFrame:
    """Return an empty coverage report with stable columns."""
    return pd.DataFrame(columns=list(COVERAGE_COLUMNS))


def looks_like_template(df: pd.DataFrame, path: str | Path | None = None) -> bool:
    """Return true when a player-data table appears to contain template/example rows."""
    if path is not None:
        path_text = Path(path).as_posix().lower()
        if "/data/templates/" in path_text or path_text.endswith("_template.csv"):
            return True
    if df.empty:
        return False
    text = df.astype(str).stack().str.lower()
    return text.str.contains("|".join(TEMPLATE_MARKERS), regex=True).any()


def _required_column_report(df: pd.DataFrame, required: Iterable[str], entity_type: str, source: str) -> list[dict[str, object]]:
    required_set = set(required)
    present = [col for col in required if col in df.columns]
    missing = sorted(required_set - set(df.columns))
    score = len(present) / len(required_set) if required_set else 1.0
    return [
        _coverage_row(
            entity_type=entity_type,
            entity_name="schema",
            source=source,
            expected_fields=required,
            present_fields=present,
            missing_fields=missing,
            coverage_score=score,
            blocking_for_report=bool(missing),
            notes="required columns present" if not missing else "missing required columns",
        )
    ]


def validate_player_frames(
    *,
    squads: pd.DataFrame | None = None,
    season_stats: pd.DataFrame | None = None,
    international_stats: pd.DataFrame | None = None,
    fixtures: pd.DataFrame | None = None,
    strict: bool = False,
) -> pd.DataFrame:
    """Validate optional player data and return a coverage report."""
    rows: list[dict[str, object]] = []
    if squads is None:
        rows.append(
            _coverage_row(
                entity_type="player_squads",
                entity_name="all",
                source="local_csv",
                expected_fields=SQUAD_REQUIRED_COLUMNS,
                present_fields=[],
                missing_fields=SQUAD_REQUIRED_COLUMNS,
                coverage_score=0.0,
                blocking_for_report=True,
                notes="squad file missing; player layer disabled",
            )
        )
    else:
        if looks_like_template(squads):
            raise ValueError("Player squad data appears to contain template/example rows")
        rows.extend(_required_column_report(squads, SQUAD_REQUIRED_COLUMNS, "player_squads", "local_csv"))
        if set(SQUAD_REQUIRED_COLUMNS).issubset(squads.columns):
            duplicate_count = int(squads.duplicated(subset=["as_of_date", "team", "player_name"]).sum())
            rows.append(
                _coverage_row(
                    entity_type="player_squads",
                    entity_name="duplicates",
                    source="local_csv",
                    expected_fields=["as_of_date", "team", "player_name"],
                    present_fields=["as_of_date", "team", "player_name"],
                    missing_fields=[],
                    coverage_score=1.0 if duplicate_count == 0 else 0.0,
                    blocking_for_report=duplicate_count > 0,
                    notes=f"{duplicate_count} duplicate squad player rows",
                )
            )

    if season_stats is None:
        rows.append(
            _coverage_row(
                entity_type="player_season_stats",
                entity_name="all",
                source="local_csv",
                expected_fields=SEASON_REQUIRED_COLUMNS,
                present_fields=[],
                missing_fields=SEASON_REQUIRED_COLUMNS,
                coverage_score=0.0,
                blocking_for_report=True,
                notes="season stats file missing; player features disabled",
            )
        )
    else:
        if looks_like_template(season_stats):
            raise ValueError("Player season stats appear to contain template/example rows")
        rows.extend(_required_column_report(season_stats, SEASON_REQUIRED_COLUMNS, "player_season_stats", "local_csv"))

    if international_stats is not None:
        if looks_like_template(international_stats):
            raise ValueError("Player international stats appear to contain template/example rows")
        rows.extend(
            _required_column_report(
                international_stats, INTERNATIONAL_REQUIRED_COLUMNS, "player_international_stats", "local_csv"
            )
        )

    if squads is not None and fixtures is not None and {"team_a", "team_b"}.issubset(fixtures.columns) and "team" in squads.columns:
        fixture_teams = set(fixtures["team_a"].dropna().astype(str)) | set(fixtures["team_b"].dropna().astype(str))
        squad_teams = set(squads["team"].dropna().astype(str))
        missing_teams = sorted(fixture_teams - squad_teams)
        rows.append(
            _coverage_row(
                entity_type="fixture_team_player_coverage",
                entity_name="world_cup_2026",
                source="local_csv",
                expected_fields=sorted(fixture_teams),
                present_fields=sorted(fixture_teams & squad_teams),
                missing_fields=missing_teams,
                coverage_score=(len(fixture_teams) - len(missing_teams)) / len(fixture_teams) if fixture_teams else 1.0,
                blocking_for_report=bool(missing_teams),
                notes="fixture teams missing squads" if missing_teams else "all fixture teams have squad rows",
            )
        )

    if squads is not None and season_stats is not None and {"team", "player_name"}.issubset(squads.columns):
        stats_players = set(season_stats.get("player_name", pd.Series(dtype=str)).dropna().astype(str))
        for team, group in squads.groupby("team"):
            players = set(group["player_name"].dropna().astype(str))
            missing_players = sorted(players - stats_players)
            rows.append(
                _coverage_row(
                    entity_type="team_player_stat_coverage",
                    entity_name=str(team),
                    source="local_csv",
                    expected_fields=sorted(players),
                    present_fields=sorted(players & stats_players),
                    missing_fields=missing_players,
                    coverage_score=(len(players) - len(missing_players)) / len(players) if players else 1.0,
                    blocking_for_report=False,
                    notes="player season stats coverage by squad",
                )
            )

            optional_fields = [col for col in ("xg", "np_xg", "xa", "ucl_minutes", "uel_minutes") if col in season_stats.columns]
            present_optional = [
                col
                for col in optional_fields
                if season_stats[season_stats["player_name"].isin(players)][col].notna().any()
            ]
            rows.append(
                _coverage_row(
                    entity_type="team_optional_player_stats",
                    entity_name=str(team),
                    source="local_csv",
                    expected_fields=optional_fields,
                    present_fields=present_optional,
                    missing_fields=sorted(set(optional_fields) - set(present_optional)),
                    coverage_score=len(present_optional) / len(optional_fields) if optional_fields else 0.0,
                    blocking_for_report=False,
                    notes="optional xG/xA/UCL/UEL provider coverage",
                )
            )

    report = pd.DataFrame(rows, columns=list(COVERAGE_COLUMNS))
    if strict and report["blocking_for_report"].astype(bool).any():
        blocking = report[report["blocking_for_report"].astype(bool)]
        raise ValueError(f"Player data coverage failed strict validation: {blocking['notes'].tolist()}")
    return report


def _read_csv_if_exists(path: str | Path | None) -> pd.DataFrame | None:
    if path is None:
        return None
    candidate = Path(path)
    if not candidate.exists():
        return None
    return pd.read_csv(candidate)


def validate_player_paths(
    *,
    squads_path: str | Path | None = None,
    season_stats_path: str | Path | None = None,
    international_stats_path: str | Path | None = None,
    fixtures_path: str | Path | None = None,
    strict: bool = False,
) -> pd.DataFrame:
    """Validate optional player CSV paths and return coverage rows."""
    squads = _read_csv_if_exists(squads_path)
    season_stats = _read_csv_if_exists(season_stats_path)
    international_stats = _read_csv_if_exists(international_stats_path)
    fixtures = _read_csv_if_exists(fixtures_path)
    return validate_player_frames(
        squads=squads,
        season_stats=season_stats,
        international_stats=international_stats,
        fixtures=fixtures,
        strict=strict,
    )


def build_player_feature_aggregates(
    squads: pd.DataFrame,
    season_stats: pd.DataFrame,
    international_stats: pd.DataFrame | None = None,
    *,
    as_of_date: str | None = None,
) -> pd.DataFrame:
    """Aggregate optional player-level data into team-level features."""
    missing_squad = set(SQUAD_REQUIRED_COLUMNS) - set(squads.columns)
    missing_season = set(SEASON_REQUIRED_COLUMNS) - set(season_stats.columns)
    if missing_squad:
        raise ValueError(f"Missing squad columns: {sorted(missing_squad)}")
    if missing_season:
        raise ValueError(f"Missing player season stat columns: {sorted(missing_season)}")
    if looks_like_template(squads) or looks_like_template(season_stats):
        raise ValueError("Player aggregate inputs appear to contain template/example rows")

    as_of = pd.to_datetime(as_of_date or squads["as_of_date"].max(), errors="raise").date().isoformat()
    stats = season_stats.copy()
    stats["season"] = pd.to_numeric(stats["season"], errors="coerce")
    as_of_year = int(pd.to_datetime(as_of).year)
    stats = stats[(stats["season"] >= as_of_year - 5) & (stats["season"] <= as_of_year)]
    for col in ["minutes", "goals", "assists", "xg", "np_xg", "xa", "ucl_minutes", "uel_minutes", "age"]:
        if col in stats.columns:
            stats[col] = pd.to_numeric(stats[col], errors="coerce").fillna(0.0)

    rows: list[dict[str, object]] = []
    for team, squad in squads.groupby("team"):
        players = squad["player_name"].dropna().astype(str).unique().tolist()
        team_stats = stats[stats["player_name"].astype(str).isin(players)].copy()
        players_with_stats = set(team_stats["player_name"].dropna().astype(str))
        squad_size = len(players)
        missing_rate = 1.0 - (len(players_with_stats) / squad_size if squad_size else 0.0)
        row: dict[str, object] = {
            "team": team,
            "as_of_date": as_of,
            "squad_size": squad_size,
            "avg_player_minutes_last_5_seasons": float(team_stats.groupby("player_name")["minutes"].sum().mean())
            if not team_stats.empty
            else 0.0,
            "total_goals_last_5_seasons": float(team_stats["goals"].sum()) if "goals" in team_stats.columns else 0.0,
            "total_assists_last_5_seasons": float(team_stats["assists"].sum()) if "assists" in team_stats.columns else 0.0,
            "missing_player_stats_rate": round(missing_rate, 4),
            "source_coverage_score": round(1.0 - missing_rate, 4),
        }
        optional_sums = {
            "xg": "total_xg_last_5_seasons",
            "np_xg": "total_np_xg_last_5_seasons",
            "xa": "total_xa_last_5_seasons",
            "ucl_minutes": "ucl_minutes_last_5_seasons",
            "uel_minutes": "uel_minutes_last_5_seasons",
        }
        for source_col, output_col in optional_sums.items():
            if source_col in team_stats.columns:
                row[output_col] = float(team_stats[source_col].sum())
        if "league" in team_stats.columns and "minutes" in team_stats.columns:
            top5_mask = team_stats["league"].astype(str).str.lower().apply(
                lambda value: any(marker in value for marker in TOP5_LEAGUE_MARKERS)
            )
            row["top5_league_minutes_last_5_seasons"] = float(team_stats.loc[top5_mask, "minutes"].sum())
        if "age" in squad.columns:
            row["avg_player_age"] = float(pd.to_numeric(squad["age"], errors="coerce").dropna().mean())
        rows.append(row)

    out = pd.DataFrame(rows)
    for col in AGGREGATE_REQUIRED_COLUMNS:
        if col not in out.columns:
            out[col] = 0.0 if col not in {"team", "as_of_date"} else None
    return out.sort_values("team").reset_index(drop=True)
