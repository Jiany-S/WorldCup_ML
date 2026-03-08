"""Ingestion loaders and harmonization helpers."""

from wc26.ingestion.openfootball import load_openfootball_csv
from wc26.ingestion.harmonize import normalize_team_columns, normalize_team_name

__all__ = ["load_openfootball_csv", "normalize_team_columns", "normalize_team_name"]
