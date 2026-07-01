"""Small optional Sportmonks Football API v3 client."""

from __future__ import annotations

import csv
import json
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

from wc26.utils.io import ensure_parent_dir

DEFAULT_BASE_URL = "https://api.sportmonks.com/v3/football"
USAGE_LOG_COLUMNS = ["timestamp_utc", "endpoint", "entity", "remaining", "reset_seconds", "status"]
RETRY_STATUSES = {429, 500, 502, 503, 504}
DEFAULT_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "WorldCup_ML/0.1 SportmonksProvider",
}


@dataclass(frozen=True)
class SportmonksResponse:
    """A decoded API response plus status and headers."""

    status: int
    payload: dict[str, Any]
    headers: dict[str, str]


Transport = Callable[[str, dict[str, str]], SportmonksResponse]


class SportmonksClient:
    """Minimal Sportmonks client with pagination, retry, raw persistence, and usage logging."""

    def __init__(
        self,
        *,
        api_token_env: str = "SPORTMONKS_API_TOKEN",
        base_url: str = DEFAULT_BASE_URL,
        raw_output_dir: str | Path | None = None,
        usage_log_path: str | Path = "data/processed/sportmonks_api_usage_log.csv",
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        backoff_seconds: float = 1.0,
        transport: Transport | None = None,
    ) -> None:
        self.api_token_env = api_token_env
        self.base_url = base_url.rstrip("/")
        self.raw_output_dir = Path(raw_output_dir) if raw_output_dir else None
        self.usage_log_path = Path(usage_log_path)
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.transport = transport

    def token(self) -> str:
        """Read the API token from the configured environment variable."""
        token = os.getenv(self.api_token_env, "").strip()
        if not token:
            raise RuntimeError(f"{self.api_token_env} is not set. Configure it locally; never commit API tokens.")
        return token

    def planned_url(self, endpoint: str, params: dict[str, Any] | None = None, includes: list[str] | None = None) -> str:
        """Return a redacted URL useful for dry-run output."""
        query = self._request_params(params, includes, include_token=False)
        suffix = f"?{urlencode(query, doseq=True)}" if query else ""
        return f"{self.base_url}/{endpoint.strip('/')}{suffix}"

    def get(
        self,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
        includes: list[str] | None = None,
        entity: str | None = None,
        paginate: bool = True,
    ) -> list[dict[str, Any]]:
        """GET an endpoint and return decoded page payloads."""
        pages: list[dict[str, Any]] = []
        page = 1
        while True:
            request_params = dict(params or {})
            if paginate:
                request_params.setdefault("page", page)
            payload = self._get_one(endpoint, params=request_params, includes=includes, entity=entity or endpoint)
            pages.append(payload)
            next_page = self._next_page(payload, current_page=page)
            if not paginate or next_page is None:
                break
            page = next_page
        return pages

    def _get_one(
        self,
        endpoint: str,
        *,
        params: dict[str, Any],
        includes: list[str] | None,
        entity: str,
    ) -> dict[str, Any]:
        clean_endpoint = endpoint.strip("/")
        query = self._request_params(params, includes, include_token=True)
        url = f"{self.base_url}/{clean_endpoint}?{urlencode(query, doseq=True)}"
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = self._request(url)
                self._write_usage(clean_endpoint, entity, response.payload, response.status, response.headers)
                if response.status in RETRY_STATUSES and attempt < self.max_retries:
                    time.sleep(self.backoff_seconds * (2**attempt))
                    continue
                if response.status >= 400:
                    raise RuntimeError(f"Sportmonks request failed with status {response.status}: {clean_endpoint}")
                self._write_raw(clean_endpoint, params, response.payload)
                return response.payload
            except (HTTPError, URLError, RuntimeError) as exc:
                last_error = exc
                status = exc.code if isinstance(exc, HTTPError) else None
                if status not in RETRY_STATUSES or attempt >= self.max_retries:
                    break
                time.sleep(self.backoff_seconds * (2**attempt))
        if isinstance(last_error, HTTPError):
            details = _http_error_details(last_error)
            suffix = f" Sportmonks message: {details}" if details else ""
            raise RuntimeError(
                f"Sportmonks request failed with HTTP {last_error.code} for endpoint '{clean_endpoint}'. "
                "Check token scope, requested IDs, and subscription access to requested includes."
                f"{suffix}"
            ) from last_error
        raise RuntimeError(f"Sportmonks request failed: {clean_endpoint}") from last_error

    def _request(self, url: str) -> SportmonksResponse:
        headers = dict(DEFAULT_HEADERS)
        if self.transport is not None:
            return self.transport(url, headers)
        request = Request(url, headers=headers)
        with urlopen(request, timeout=self.timeout_seconds) as response:  # nosec B310 - user-configured API endpoint
            body = response.read().decode("utf-8")
            payload = json.loads(body) if body else {}
            headers = {key: value for key, value in response.headers.items()}
            return SportmonksResponse(status=int(response.status), payload=payload, headers=headers)

    def _request_params(
        self,
        params: dict[str, Any] | None,
        includes: list[str] | None,
        *,
        include_token: bool,
    ) -> dict[str, Any]:
        query = {key: value for key, value in (params or {}).items() if value is not None and value != ""}
        if includes:
            query["include"] = ";".join(includes)
        if include_token:
            query["api_token"] = self.token()
        return query

    def _write_raw(self, endpoint: str, params: dict[str, Any], payload: dict[str, Any]) -> None:
        if self.raw_output_dir is None:
            return
        safe_endpoint = endpoint.replace("/", "_")
        page = params.get("page", "1")
        raw_path = self.raw_output_dir / f"{safe_endpoint}_page_{page}.json"
        ensure_parent_dir(raw_path)
        with raw_path.open("w", encoding="utf-8") as f:
            json.dump(_scrub_sensitive(payload), f, indent=2, sort_keys=True)
            f.write("\n")

    def _write_usage(
        self,
        endpoint: str,
        entity: str,
        payload: dict[str, Any],
        status: int,
        headers: dict[str, str],
    ) -> None:
        rate_limit = _rate_limit(payload, headers)
        ensure_parent_dir(self.usage_log_path)
        write_header = not self.usage_log_path.exists() or self.usage_log_path.stat().st_size == 0
        with self.usage_log_path.open("a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=USAGE_LOG_COLUMNS)
            if write_header:
                writer.writeheader()
            writer.writerow(
                {
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "endpoint": endpoint,
                    "entity": entity,
                    "remaining": rate_limit.get("remaining"),
                    "reset_seconds": rate_limit.get("reset_seconds"),
                    "status": status,
                }
            )

    @staticmethod
    def _next_page(payload: dict[str, Any], *, current_page: int) -> int | None:
        pagination = payload.get("pagination")
        if not isinstance(pagination, dict):
            meta = payload.get("meta")
            pagination = meta.get("pagination") if isinstance(meta, dict) else None
        if not isinstance(pagination, dict):
            return None
        has_more = pagination.get("has_more")
        total_pages = pagination.get("total_pages") or pagination.get("last_page")
        next_page = pagination.get("next_page")
        if next_page:
            parsed_next_page = _parse_page_number(next_page)
            if parsed_next_page is not None:
                return parsed_next_page
        if has_more is True:
            return current_page + 1
        if total_pages is not None and current_page < int(total_pages):
            return current_page + 1
        return None


def _parse_page_number(value: Any) -> int | None:
    """Parse numeric or URL-style Sportmonks pagination pointers."""
    if isinstance(value, int):
        return value
    text = str(value)
    if text.isdigit():
        return int(text)
    parsed = urlparse(text)
    query = parse_qs(parsed.query)
    page_values = query.get("page")
    if page_values and str(page_values[0]).isdigit():
        return int(page_values[0])
    return None


def _rate_limit(payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    rate = payload.get("rate_limit")
    if not isinstance(rate, dict):
        meta = payload.get("meta")
        rate = meta.get("rate_limit") if isinstance(meta, dict) else {}
    if not isinstance(rate, dict):
        rate = {}
    return {
        "remaining": rate.get("remaining") or headers.get("x-ratelimit-remaining"),
        "reset_seconds": rate.get("reset_seconds") or rate.get("resets_in_seconds") or headers.get("x-ratelimit-reset"),
    }


def _scrub_sensitive(value: Any) -> Any:
    """Return a copy with token-like fields redacted before local raw persistence."""
    sensitive_markers = ("token", "api_token", "authorization", "secret", "key")
    if isinstance(value, dict):
        clean: dict[str, Any] = {}
        for key, child in value.items():
            if any(marker in str(key).lower() for marker in sensitive_markers):
                clean[key] = "[REDACTED]"
            else:
                clean[key] = _scrub_sensitive(child)
        return clean
    if isinstance(value, list):
        return [_scrub_sensitive(item) for item in value]
    return value


def _http_error_details(error: HTTPError) -> str:
    """Return a short redacted API error body, when Sportmonks provides one."""
    try:
        body = error.read().decode("utf-8", errors="replace")
    except Exception:
        return ""
    if not body:
        return ""
    try:
        payload = json.loads(body)
        scrubbed = _scrub_sensitive(payload)
        text = json.dumps(scrubbed, sort_keys=True)
    except json.JSONDecodeError:
        text = body
    return text[:500]
