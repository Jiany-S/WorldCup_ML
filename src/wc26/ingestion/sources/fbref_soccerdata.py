"""Optional FBref adapter via soccerdata cache."""

from __future__ import annotations

from pathlib import Path

from wc26.ingestion.sources.base import ensure_cache_dir, require_dependency


class FBrefSoccerdataAdapter:
    """Small explicit adapter for FBref data through soccerdata."""

    source_name = "fbref_via_soccerdata"

    def __init__(self, cache_dir: str | Path = "data/raw/soccerdata/fbref") -> None:
        self.cache_dir = Path(cache_dir)

    def check_available(self) -> bool:
        """Return whether soccerdata is installed."""
        try:
            __import__("soccerdata")
            return True
        except ImportError:
            return False

    def fetch_raw(self, *args: object, **kwargs: object) -> Path:
        """Prepare the local cache directory; broad fetching must be explicitly implemented by users."""
        require_dependency("soccerdata")
        return ensure_cache_dir(self.cache_dir)

    def normalize_raw(self, raw_path: Path, output_path: Path) -> Path:
        """Placeholder for normalizing cached FBref files."""
        raise NotImplementedError("Normalize cached FBref data only after exact fields and seasons are selected.")

    def source_metadata(self) -> dict[str, object]:
        """Return adapter metadata."""
        return {
            "source_name": self.source_name,
            "cache_dir": str(self.cache_dir),
            "optional": True,
            "provides": ["player_season_stats", "player_match_stats", "lineups", "schedules", "events"],
        }
