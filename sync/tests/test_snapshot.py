import json
from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from app.cycle import Cycle
from app.snapshot import SCHEMA_VERSION, build_snapshot, encode_snapshot

NOW = datetime(2026, 3, 5, 7, 30, tzinfo=UTC)


def cycle(start: date, predicted: bool = False, fertile_start: int | None = 10) -> Cycle:
    return Cycle(
        start=start,
        length=28,
        period_length=5,
        fertile_start=fertile_start,
        fertile_length=7,
        predicted=predicted,
    )


def test_snapshot_carries_the_schema_version_and_the_sync_time() -> None:
    snapshot = build_snapshot([], NOW)
    assert snapshot == {"schema": SCHEMA_VERSION, "synced_at": "2026-03-05T07:30:00Z", "cycles": []}


def test_sync_time_is_converted_to_utc() -> None:
    paris = timezone(timedelta(hours=2))
    snapshot = build_snapshot([], datetime(2026, 3, 5, 9, 30, tzinfo=paris))
    assert snapshot["synced_at"] == "2026-03-05T07:30:00Z"


def test_a_sync_time_without_timezone_is_rejected() -> None:
    with pytest.raises(ValueError):
        build_snapshot([], datetime(2026, 3, 5, 7, 30))  # noqa: DTZ001 - naive on purpose


def test_cycles_are_listed_oldest_first_with_their_facts() -> None:
    later = cycle(date(2026, 2, 1), predicted=True, fertile_start=None)
    earlier = cycle(date(2026, 1, 4))
    snapshot = build_snapshot([later, earlier], NOW)
    assert [c["start"] for c in snapshot["cycles"]] == ["2026-01-04", "2026-02-01"]
    assert snapshot["cycles"][1] == {
        "start": "2026-02-01",
        "length": 28,
        "period_length": 5,
        "fertile_start": None,
        "fertile_length": 7,
        "predicted": True,
    }


def test_predicted_and_confirmed_cycles_stay_distinguishable() -> None:
    snapshot = build_snapshot(
        [cycle(date(2026, 1, 4)), cycle(date(2026, 2, 1), predicted=True)], NOW
    )
    assert [c["predicted"] for c in snapshot["cycles"]] == [False, True]


def test_encoding_is_compact_and_deterministic() -> None:
    snapshot = build_snapshot([cycle(date(2026, 1, 4))], NOW)
    encoded = encode_snapshot(snapshot)
    assert b" " not in encoded
    assert encoded == encode_snapshot(snapshot)
    assert json.loads(encoded) == snapshot
