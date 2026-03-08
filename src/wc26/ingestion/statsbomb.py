"""StatsBomb ingestion stub for future sprints."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_statsbomb_open_data(path: str | Path) -> pd.DataFrame:
    """Load StatsBomb open-data matches into canonical schema.

    TODO(Sprint 2):
    - finalize accepted StatsBomb source format
    - map metadata and match context fields into canonical match records
    """
    raise NotImplementedError(
        "StatsBomb ingestion is a Sprint 1 stub. "
        "Expected input: StatsBomb open-data match/event files."
    )
