"""StatsBomb event aggregation placeholder.

Sprint 2 documents the event-data contract but does not implement full event
aggregation or an xG model.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def load_statsbomb_event_aggregates(path: str | Path) -> pd.DataFrame:
    """Placeholder for future StatsBomb event-derived match/team aggregates."""
    raise NotImplementedError(
        "StatsBomb event aggregation is planned for a later sprint. "
        "Sprint 2 only supports the documented contract and match metadata ingestion."
    )
