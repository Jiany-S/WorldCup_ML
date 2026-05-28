from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from wc26.utils.artifacts import metadata_path_for, write_csv_artifact


def test_write_csv_artifact_creates_metadata_sidecar(tmp_path: Path) -> None:
    artifact_path = tmp_path / "example.csv"
    frame = pd.DataFrame([{"team": "A", "rate": 0.5}])

    metadata = write_csv_artifact(
        frame,
        artifact_path,
        artifact_type="test_artifact",
        source_paths=[tmp_path / "source.csv"],
        config_path=tmp_path / "config.yaml",
        params={"n": 1},
    )

    sidecar_path = metadata_path_for(artifact_path)
    saved_metadata = json.loads(sidecar_path.read_text(encoding="utf-8"))

    assert artifact_path.exists()
    assert sidecar_path.exists()
    assert metadata["rows"] == 1
    assert saved_metadata["artifact_type"] == "test_artifact"
    assert saved_metadata["columns"] == ["team", "rate"]
    assert saved_metadata["params"] == {"n": 1}


def test_write_csv_artifact_respects_no_overwrite(tmp_path: Path) -> None:
    artifact_path = tmp_path / "example.csv"
    frame = pd.DataFrame([{"team": "A"}])
    write_csv_artifact(frame, artifact_path, artifact_type="test_artifact")

    with pytest.raises(FileExistsError, match="overwrite is disabled"):
        write_csv_artifact(frame, artifact_path, artifact_type="test_artifact", overwrite=False)
