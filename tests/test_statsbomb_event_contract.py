from __future__ import annotations

import pytest

from wc26.ingestion.statsbomb_events import load_statsbomb_event_aggregates


def test_statsbomb_event_aggregation_stub_raises_clear_error() -> None:
    with pytest.raises(NotImplementedError, match="planned for a later sprint"):
        load_statsbomb_event_aggregates("unused.json")
