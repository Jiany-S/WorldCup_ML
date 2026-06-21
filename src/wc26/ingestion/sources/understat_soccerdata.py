"""Optional Understat adapter via soccerdata cache."""

from __future__ import annotations

from pathlib import Path

from wc26.ingestion.sources.base import ensure_cache_dir, require_dependency


class UnderstatSoccerdataAdapter:
    """Small explicit adapter for Understat data through soccerdata."""

    source_name = "understat_via_soccerdata"

    def __init__(self, cache_dir: str | Path = "data/raw/soccerdata/understat") -> None:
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
        """Placeholder for normalizing cached Understat files."""
        raise NotImplementedError("Normalize cached Understat data only after exact xG/xA fields are verified.")

    def source_metadata(self) -> dict[str, object]:
        """Return adapter metadata."""
        return {
            "source_name": self.source_name,
            "cache_dir": str(self.cache_dir),
            "optional": True,
            "provides": ["player_xg", "player_np_xg", "player_xa", "shots", "key_passes", "xg_chain", "xg_buildup"],
        }
