"""The plaintext payload shipped to the web app: cycle facts, never a precomputed view.

Pure functions. The browser derives the cycle day, the phase and the next period from these
facts, so a skipped sync leaves the data older, never wrong. Schema: docs/contract.md.
"""

import json
from collections.abc import Iterable
from datetime import UTC, datetime
from typing import Any

from app.cycle import Cycle

SCHEMA_VERSION = 1


def build_snapshot(cycles: Iterable[Cycle], synced_at: datetime) -> dict[str, Any]:
    if synced_at.tzinfo is None:
        raise ValueError("synced_at must be timezone-aware")
    return {
        "schema": SCHEMA_VERSION,
        "synced_at": synced_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cycles": [
            {
                "start": cycle.start.isoformat(),
                "length": cycle.length,
                "period_length": cycle.period_length,
                "fertile_start": cycle.fertile_start,
                "fertile_length": cycle.fertile_length,
                "predicted": cycle.predicted,
            }
            for cycle in sorted(cycles, key=lambda c: c.start)
        ],
    }


def encode_snapshot(snapshot: dict[str, Any]) -> bytes:
    """Compact, key-sorted UTF-8 JSON, so the same facts always give the same bytes."""
    return json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode("utf-8")
