"""Build 2026 squad-quality features from the Mominul World Cup 2026 dataset."""

from __future__ import annotations

import argparse
import math
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "src"))

from wc26.utils.artifacts import write_csv_artifact
from wc26.utils.script_runner import run_script


OUTPUT_COLUMNS = [
    "team",
    "fifa_code",
    "group_letter",
    "confederation",
    "manager_name",
    "fifa_ranking_pre_tournament",
    "elo_rating",
    "squad_size",
    "squad_value_total",
    "squad_value_mean",
    "squad_value_median",
    "squad_value_top5_sum",
    "squad_value_top10_sum",
    "average_age",
    "u23_players",
    "over30_players",
    "total_caps",
    "average_caps",
    "total_international_goals",
    "average_height_cm",
    "gk_count",
    "def_count",
    "mid_count",
    "fwd_count",
    "club_diversity",
    "top5_league_players",
    "domestic_league_players",
    "squad_quality_score",
    "squad_experience_score",
    "squad_age_balance_score",
    "squad_depth_score",
    "fifa_rank_score",
    "elo_rating_score",
    "overall_squad_prior_score",
    "coverage_score",
]
FORBIDDEN_INPUT_NAMES = {
    "matches.csv",
    "matches_detailed.csv",
    "match_events.csv",
    "match_lineups.csv",
    "match_team_stats.csv",
    "player_stats.csv",
}
SOURCE_NAME_ALIASES = {
    "cabo verde": "Cape Verde",
    "congo dr": "Democratic Republic of the Congo",
    "czechia": "Czech Republic",
    "cote d ivoire": "Ivory Coast",
    "cote divoire": "Ivory Coast",
    "ir iran": "Iran",
    "turkiye": "Turkey",
    "usa": "United States",
}


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--teams", default=str(ROOT / "data" / "external" / "mominul_wc2026" / "teams.csv"))
    parser.add_argument("--players", default=str(ROOT / "data" / "external" / "mominul_wc2026" / "squads_and_players.csv"))
    parser.add_argument("--fixture-input", default=str(ROOT / "data" / "processed" / "fixture_prediction_input_sportmonks_national_enriched_h2h.csv"))
    parser.add_argument("--club-tiers", default=str(ROOT / "data" / "config" / "club_league_tiers.yaml"))
    parser.add_argument("--output", default=str(ROOT / "data" / "processed" / "squad_quality_features_2026.csv"))
    parser.add_argument("--report", default=str(ROOT / "reports" / "tables" / "squad_quality_features_2026.md"))
    return parser


def build_2026_squad_quality_features(
    teams_path: str | Path,
    players_path: str | Path,
    fixture_input_path: str | Path,
    output_path: str | Path,
    report_path: str | Path,
    *,
    club_tiers_path: str | Path = ROOT / "data" / "config" / "club_league_tiers.yaml",
) -> pd.DataFrame:
    """Build squad-quality features for 2026 fixtures."""
    _reject_forbidden_inputs([teams_path, players_path])
    teams = pd.read_csv(teams_path)
    players = pd.read_csv(players_path)
    fixture_input = pd.read_csv(fixture_input_path)
    tiers = load_club_tiers(club_tiers_path)

    _validate_source_columns(teams, players)
    teams = teams.copy()
    players = players.copy()
    teams["team"] = teams["team_name"].map(canonical_team_name)
    players = players.merge(teams[["team_id", "team"]], on="team_id", how="left")
    players["age"] = _age_on(players["date_of_birth"], "2026-06-11")
    players["club_tier"] = players["club_team"].map(lambda club: classify_club(club, tiers))

    rows = []
    for team, group in players.groupby("team", dropna=False):
        team_meta = teams[teams["team"].astype(str).eq(str(team))].iloc[0].to_dict()
        values = pd.to_numeric(group["market_value_eur"], errors="coerce").dropna().sort_values(ascending=False)
        caps = pd.to_numeric(group["caps"], errors="coerce")
        goals = pd.to_numeric(group["goals"], errors="coerce")
        heights = pd.to_numeric(group["height_cm"], errors="coerce")
        positions = group["position"].astype(str).str.upper()
        rows.append(
            {
                "team": team,
                "fifa_code": team_meta.get("fifa_code"),
                "group_letter": team_meta.get("group_letter"),
                "confederation": team_meta.get("confederation"),
                "manager_name": team_meta.get("manager_name"),
                "fifa_ranking_pre_tournament": _numeric(team_meta.get("fifa_ranking_pre_tournament")),
                "elo_rating": _numeric(team_meta.get("elo_rating")),
                "squad_size": int(len(group)),
                "squad_value_total": float(values.sum()) if not values.empty else np.nan,
                "squad_value_mean": float(values.mean()) if not values.empty else np.nan,
                "squad_value_median": float(values.median()) if not values.empty else np.nan,
                "squad_value_top5_sum": float(values.head(5).sum()) if not values.empty else np.nan,
                "squad_value_top10_sum": float(values.head(10).sum()) if not values.empty else np.nan,
                "average_age": float(group["age"].mean()),
                "u23_players": int((group["age"] < 23).sum()),
                "over30_players": int((group["age"] > 30).sum()),
                "total_caps": float(caps.sum(skipna=True)),
                "average_caps": float(caps.mean(skipna=True)),
                "total_international_goals": float(goals.sum(skipna=True)),
                "average_height_cm": float(heights.mean(skipna=True)),
                "gk_count": int(positions.eq("GK").sum()),
                "def_count": int(positions.eq("DEF").sum()),
                "mid_count": int(positions.eq("MID").sum()),
                "fwd_count": int(positions.eq("FWD").sum()),
                "club_diversity": int(group["club_team"].dropna().astype(str).nunique()),
                "top5_league_players": int(group["club_tier"].eq("top5_league").sum()),
                "domestic_league_players": int(group["club_tier"].eq("domestic_league").sum()),
                "unknown_club_players": int(group["club_tier"].eq("unknown").sum()),
            }
        )
    features = pd.DataFrame(rows)
    features = _score_features(features)
    features = _align_to_fixture_teams(features, fixture_input)
    features = features[OUTPUT_COLUMNS + [col for col in features.columns if col not in OUTPUT_COLUMNS]]
    write_csv_artifact(
        features,
        output_path,
        artifact_type="squad_quality_features_2026",
        source_paths=[teams_path, players_path, fixture_input_path, club_tiers_path],
        params={"source": "mominullptr/FIFA-World-Cup-2026-Dataset", "forbidden_inputs_excluded": sorted(FORBIDDEN_INPUT_NAMES)},
    )
    write_squad_quality_report(features, players, fixture_input, report_path)
    return features


def load_club_tiers(path: str | Path) -> dict[str, set[str]]:
    """Load club tier config as normalized club-name sets."""
    config_path = Path(path)
    if not config_path.exists():
        return {}
    data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    tiers: dict[str, set[str]] = {}
    for tier, payload in data.items():
        clubs = payload.get("clubs", []) if isinstance(payload, dict) else []
        tiers[str(tier)] = {_normalize_name(club) for club in clubs}
    return tiers


def classify_club(club: Any, tiers: dict[str, set[str]]) -> str:
    """Classify a club with the configured tier lists."""
    key = _normalize_name(club)
    if not key:
        return "unknown"
    for tier in ("top5_league", "elite_club", "domestic_league", "other"):
        if key in tiers.get(tier, set()):
            return tier
    return "unknown"


def canonical_team_name(name: Any) -> str:
    """Map source team names to fixture-canonical names."""
    raw = str(name).strip()
    return SOURCE_NAME_ALIASES.get(_normalize_name(raw), raw)


def _score_features(features: pd.DataFrame) -> pd.DataFrame:
    out = features.copy()
    out["squad_value_score"] = _robust_z(out["squad_value_total"])
    out["fifa_rank_score"] = _robust_z(-pd.to_numeric(out["fifa_ranking_pre_tournament"], errors="coerce"))
    out["elo_rating_score"] = _robust_z(out["elo_rating"])
    capped_caps = np.log1p(pd.to_numeric(out["total_caps"], errors="coerce"))
    capped_goals = np.log1p(pd.to_numeric(out["total_international_goals"], errors="coerce"))
    out["squad_experience_score"] = _robust_z(capped_caps * 0.75 + capped_goals * 0.25)
    age = pd.to_numeric(out["average_age"], errors="coerce")
    raw_age_balance = -(age - 26.5).abs()
    out["squad_age_balance_score"] = _robust_z(raw_age_balance)
    depth_raw = (
        _robust_z(out["squad_value_top5_sum"])
        + _robust_z(out["squad_value_top10_sum"])
        + _robust_z(out["squad_value_median"])
        + _robust_z(out["club_diversity"])
        + _robust_z(out["top5_league_players"])
    ) / 5.0
    out["squad_depth_score"] = np.clip(depth_raw, -3.0, 3.0)
    out["squad_quality_score"] = np.clip(
        0.40 * out["squad_value_score"]
        + 0.20 * out["squad_depth_score"]
        + 0.15 * out["top5_league_players"].pipe(_robust_z)
        + 0.15 * out["elo_rating_score"]
        + 0.10 * out["fifa_rank_score"],
        -3.0,
        3.0,
    )
    out["overall_squad_prior_score"] = np.clip(
        0.35 * out["squad_quality_score"]
        + 0.15 * out["squad_experience_score"]
        + 0.10 * out["squad_age_balance_score"]
        + 0.15 * out["squad_depth_score"]
        + 0.15 * out["fifa_rank_score"]
        + 0.10 * out["elo_rating_score"],
        -3.0,
        3.0,
    )
    coverage_cols = [
        "squad_value_total",
        "average_age",
        "total_caps",
        "average_height_cm",
        "fifa_ranking_pre_tournament",
        "elo_rating",
    ]
    out["coverage_score"] = out[coverage_cols].notna().mean(axis=1)
    return out


def _align_to_fixture_teams(features: pd.DataFrame, fixture_input: pd.DataFrame) -> pd.DataFrame:
    fixture_teams = sorted(set(fixture_input["team_a"].astype(str)).union(set(fixture_input["team_b"].astype(str))))
    out = features.copy()
    missing = sorted(set(fixture_teams) - set(out["team"].astype(str)))
    if missing:
        blank = pd.DataFrame({"team": missing})
        out = pd.concat([out, blank], ignore_index=True)
    return out[out["team"].astype(str).isin(fixture_teams)].sort_values("team", ignore_index=True)


def write_squad_quality_report(features: pd.DataFrame, players: pd.DataFrame, fixture_input: pd.DataFrame, path: str | Path) -> None:
    """Write 2026 squad-quality diagnostics."""
    report = Path(path)
    report.parent.mkdir(parents=True, exist_ok=True)
    fixture_teams = sorted(set(fixture_input["team_a"].astype(str)).union(set(fixture_input["team_b"].astype(str))))
    covered = features[pd.to_numeric(features["coverage_score"], errors="coerce").fillna(0).gt(0)].copy()
    missing = sorted(set(fixture_teams) - set(covered["team"].astype(str)))
    watched = ["Belgium", "Morocco", "France", "Spain", "Argentina", "Brazil", "England", "Portugal"]
    ranked = features.sort_values("overall_squad_prior_score", ascending=False).reset_index(drop=True).copy()
    ranked["squad_rank"] = ranked.index + 1
    watched_rows = ranked[ranked["team"].isin(watched)][
        ["team", "squad_rank", "overall_squad_prior_score", "squad_quality_score", "fifa_rank_score", "elo_rating_score", "coverage_score"]
    ]
    unknown_source = players[players.get("club_tier", pd.Series(dtype=str)).astype(str).eq("unknown")].copy()
    unknown_clubs = (
        unknown_source.assign(club_key=unknown_source["club_team"].astype(str))
        .groupby("club_key", as_index=False)
        .size()
        .sort_values("size", ascending=False)
        .head(30)
    )
    lines = [
        "# 2026 Squad Quality Features",
        "",
        "Diagnostic only. This uses the local Mominul World Cup 2026 dataset allowlist: teams and squads/players only.",
        "Completed-match, event, lineup, team-stat, and player-stat files are intentionally excluded.",
        "",
        f"- teams covered out of 48: `{len(covered)}/48`",
        f"- fixture teams expected: `{len(fixture_teams)}`",
        f"- missing teams: `{', '.join(missing) if missing else 'none'}`",
        "- Warning: this external data source should be independently verified before final research use.",
        "",
        "## Squad Size By Team",
        "",
        _markdown_table(features[["team", "squad_size", "coverage_score"]].sort_values("team"), max_rows=60),
        "",
        "## Top 15 Squad Values",
        "",
        _markdown_table(features.sort_values("squad_value_total", ascending=False)[["team", "squad_value_total", "squad_value_mean", "squad_value_top10_sum"]], max_rows=15),
        "",
        "## Top 15 Squad Quality Scores",
        "",
        _markdown_table(ranked[["team", "squad_rank", "overall_squad_prior_score", "squad_quality_score", "squad_depth_score", "fifa_rank_score", "elo_rating_score"]], max_rows=15),
        "",
        "## Oldest Squads",
        "",
        _markdown_table(features.sort_values("average_age", ascending=False)[["team", "average_age", "over30_players", "u23_players"]], max_rows=15),
        "",
        "## Youngest Squads",
        "",
        _markdown_table(features.sort_values("average_age")[["team", "average_age", "over30_players", "u23_players"]], max_rows=15),
        "",
        "## Most Experienced Squads",
        "",
        _markdown_table(features.sort_values("total_caps", ascending=False)[["team", "total_caps", "average_caps", "total_international_goals"]], max_rows=15),
        "",
        "## Watched Team Squad Ranks",
        "",
        _markdown_table(watched_rows.sort_values("squad_rank"), max_rows=20),
        "",
        "## Club Classification Diagnostics",
        "",
        "Unknown clubs are not guessed; add them to `data/config/club_league_tiers.yaml` if they should count toward a tier.",
        "",
        _markdown_table(unknown_clubs, max_rows=30),
        "",
    ]
    report.write_text("\n".join(lines), encoding="utf-8")


def _reject_forbidden_inputs(paths: list[str | Path]) -> None:
    for path in paths:
        name = Path(path).name.lower()
        if name in FORBIDDEN_INPUT_NAMES:
            raise ValueError(f"Forbidden completed-match/live-stat input is not allowed for pre-tournament features: {path}")


def _validate_source_columns(teams: pd.DataFrame, players: pd.DataFrame) -> None:
    required_teams = {"team_id", "team_name", "fifa_code", "group_letter", "confederation", "fifa_ranking_pre_tournament", "elo_rating", "manager_name"}
    required_players = {"team_id", "player_name", "position", "club_team", "market_value_eur", "caps", "date_of_birth", "height_cm", "goals"}
    missing_teams = required_teams - set(teams.columns)
    missing_players = required_players - set(players.columns)
    if missing_teams or missing_players:
        raise ValueError(f"Missing Mominul dataset columns: teams={sorted(missing_teams)} players={sorted(missing_players)}")


def _age_on(values: pd.Series, as_of: str) -> pd.Series:
    dates = pd.to_datetime(values, errors="coerce")
    cutoff = pd.Timestamp(as_of)
    return (cutoff - dates).dt.days / 365.25


def _robust_z(values: Any) -> pd.Series:
    series = pd.to_numeric(pd.Series(values), errors="coerce")
    median = float(series.median(skipna=True)) if series.notna().any() else 0.0
    q1 = float(series.quantile(0.25)) if series.notna().any() else 0.0
    q3 = float(series.quantile(0.75)) if series.notna().any() else 0.0
    scale = (q3 - q1) / 1.349
    if not math.isfinite(scale) or scale <= 1e-9:
        std = float(series.std(skipna=True))
        scale = std if math.isfinite(std) and std > 1e-9 else 1.0
    return ((series - median) / scale).clip(-3.0, 3.0).fillna(0.0)


def _normalize_name(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()
    return re.sub(r"\s+", " ", text)


def _numeric(value: Any) -> float:
    result = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    return float(result) if not pd.isna(result) else np.nan


def _markdown_table(frame: pd.DataFrame, *, max_rows: int = 20) -> str:
    if frame.empty:
        return "_No rows._"
    return frame.head(max_rows).to_markdown(index=False)


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint."""
    args = build_parser().parse_args(argv)

    def _run() -> None:
        out = build_2026_squad_quality_features(
            args.teams,
            args.players,
            args.fixture_input,
            args.output,
            args.report,
            club_tiers_path=args.club_tiers,
        )
        print(f"wrote 2026 squad-quality features: {args.output}")
        print(f"rows: {len(out)}")

    run_script("wc26.build_2026_squad_quality_features", _run)


if __name__ == "__main__":
    main()
