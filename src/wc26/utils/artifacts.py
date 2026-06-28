"""Helpers for writing data artifacts with lightweight metadata sidecars."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from wc26.utils.io import ensure_parent_dir
from wc26.utils.paths import project_root

UTC = timezone.utc


def metadata_path_for(path: str | Path) -> Path:
    """Return the metadata sidecar path for a tabular artifact."""
    artifact_path = Path(path)
    return artifact_path.with_suffix(f"{artifact_path.suffix}.metadata.json")


def _project_relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(project_root()).as_posix()
    except ValueError:
        return str(path.resolve())


def write_csv_artifact(
    df: pd.DataFrame,
    path: str | Path,
    *,
    artifact_type: str,
    source_paths: list[str | Path] | None = None,
    config_path: str | Path | None = None,
    params: dict[str, Any] | None = None,
    overwrite: bool = True,
    index: bool = False,
) -> dict[str, Any]:
    """Write a CSV artifact and a minimal JSON metadata sidecar."""
    artifact_path = Path(path)
    metadata_path = metadata_path_for(artifact_path)
    if not overwrite and (artifact_path.exists() or metadata_path.exists()):
        raise FileExistsError(f"Artifact already exists and overwrite is disabled: {artifact_path}")

    ensure_parent_dir(artifact_path)
    df.to_csv(artifact_path, index=index)

    metadata = {
        "artifact_type": artifact_type,
        "path": _project_relative(artifact_path),
        "format": "csv",
        "rows": int(len(df)),
        "columns": list(df.columns),
        "created_at_utc": datetime.now(UTC).isoformat(),
        "overwrite": overwrite,
        "source_paths": [_project_relative(Path(p)) for p in source_paths or []],
        "config_path": _project_relative(Path(config_path)) if config_path else None,
        "params": params or {},
    }
    with metadata_path.open("w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, sort_keys=True)
        f.write("\n")
    return metadata
