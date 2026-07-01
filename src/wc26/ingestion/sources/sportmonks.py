"""Deprecated compatibility wrapper for the Sportmonks provider client."""

from __future__ import annotations

from pathlib import Path

from wc26.ingestion.providers.sportmonks_client import DEFAULT_BASE_URL, SportmonksClient
from wc26.ingestion.sources.base import require_token


class SportmonksAdapter:
    """Compatibility adapter for older optional source-adapter callers.

    New code should use `wc26.ingestion.providers.sportmonks_client.SportmonksClient`
    and `wc26.ingestion.providers.sportmonks_transform` directly.
    """

    source_name = "sportmonks"
    token_env_var = "SPORTMONKS_API_TOKEN"
    base_url = DEFAULT_BASE_URL

    def __init__(self, cache_dir: str | Path = "data/raw/sportmonks") -> None:
        self.cache_dir = Path(cache_dir)
        self.client = SportmonksClient(raw_output_dir=None)

    def check_available(self) -> bool:
        """Return whether the Sportmonks token is available."""
        try:
            require_token(self.token_env_var)
            return True
        except RuntimeError:
            return False

    def fetch_raw(self, endpoint: str | None = None, **params: object) -> list[dict[str, object]]:
        """Fetch a scoped endpoint through the new client.

        Raw JSON is not persisted by this compatibility path. Use
        `scripts/ingest_sportmonks.py --raw-output-dir ...` for explicit raw
        persistence.
        """
        if not endpoint:
            raise ValueError("SportmonksAdapter.fetch_raw requires an explicit endpoint.")
        return self.client.get(endpoint, params=dict(params), paginate=True)

    def normalize_raw(self, raw_path: Path, output_path: Path) -> Path:
        """Deprecated no-op kept for the legacy source-adapter protocol."""
        raise ValueError(
            "SportmonksAdapter.normalize_raw is deprecated. Use scripts/ingest_sportmonks.py "
            "or wc26.ingestion.providers.sportmonks_transform."
        )

    def source_metadata(self) -> dict[str, object]:
        """Return adapter metadata."""
        return {
            "source_name": self.source_name,
            "base_url": self.base_url,
            "token_env_var": self.token_env_var,
            "cache_dir": str(self.cache_dir),
            "optional": True,
        }
