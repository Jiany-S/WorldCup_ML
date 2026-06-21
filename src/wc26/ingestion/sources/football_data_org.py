"""Optional football-data.org API adapter for cached participation data."""

from __future__ import annotations

from pathlib import Path

from wc26.ingestion.sources.base import ensure_cache_dir, require_dependency, require_token


class FootballDataOrgAdapter:
    """Small explicit adapter for football-data.org cache checks."""

    source_name = "football_data_org"
    token_env_var = "FOOTBALL_DATA_API_TOKEN"
    base_url = "https://api.football-data.org/v4"

    def __init__(self, cache_dir: str | Path = "data/raw/football_data_org") -> None:
        self.cache_dir = Path(cache_dir)

    def check_available(self) -> bool:
        """Return whether a token and requests are available."""
        try:
            require_dependency("requests")
            require_token(self.token_env_var)
            return True
        except RuntimeError:
            return False

    def fetch_raw(self, endpoint: str | None = None, **params: object) -> Path:
        """Prepare cache and require access; broad downloads are intentionally not automatic."""
        require_dependency("requests")
        require_token(self.token_env_var)
        ensure_cache_dir(self.cache_dir)
        raise NotImplementedError("Implement explicit endpoint-specific football-data.org fetches before downloading data.")

    def normalize_raw(self, raw_path: Path, output_path: Path) -> Path:
        """Placeholder for normalizing cached API JSON."""
        raise NotImplementedError("Normalize cached football-data.org data after accessible person-match fields are verified.")

    def source_metadata(self) -> dict[str, object]:
        """Return adapter metadata."""
        return {
            "source_name": self.source_name,
            "base_url": self.base_url,
            "token_env_var": self.token_env_var,
            "cache_dir": str(self.cache_dir),
            "optional": True,
        }
