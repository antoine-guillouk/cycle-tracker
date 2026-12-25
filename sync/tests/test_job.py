import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest

from app.envelope import encode_key, generate_key, unseal
from app.job import Outcome, fetch_cycles, run_sync
from app.secret_store import DATA_KEY, GARMIN_TOKENS, MemoryStore

NOW = datetime(2026, 3, 10, 7, 30, tzinfo=UTC)
TODAY = date(2026, 3, 10)


def summary(start: str, predicted: bool = False) -> dict[str, Any]:
    """Cycle summary in the Garmin calendar format, with invented values."""
    return {
        "startDate": start,
        "periodLength": 5,
        "fertileWindowStart": 10,
        "lengthOfFertileWindow": 7,
        "predictedCycleLength": 28,
        "predictedCycle": predicted,
    }


SUMMARIES = [
    summary("2026-01-04"),
    summary("2026-02-01"),
    summary("2026-03-03"),
    summary("2026-03-31", predicted=True),
    summary("2026-04-28", predicted=True),
]


class FakeSource:
    """Stands in for GarminReader: serves invented summaries and records the calls."""

    def __init__(self, last_confirmed: str = "2026-03-03", tokens: str = "tokens-v1") -> None:
        self.last = last_confirmed
        self.tokens = tokens
        self.windows: list[tuple[date, date]] = []
        self.fail = False

    def day(self, day: date) -> dict[str, Any]:
        return {"daySummary": {"predictedCycleLength": 29}}

    def calendar(self, start: date, end: date) -> dict[str, Any]:
        if self.fail:
            raise RuntimeError("garmin unavailable")
        self.windows.append((start, end))
        inside = [s for s in SUMMARIES if start <= date.fromisoformat(s["startDate"]) <= end]
        return {"cycleSummaries": inside}

    def last_confirmed(self, day: date) -> dict[str, Any]:
        return {"periodStartDate": self.last}

    def dump_tokens(self) -> str:
        return self.tokens


class CountingStore(MemoryStore):
    def __init__(self, values: dict[str, str]) -> None:
        super().__init__(values)
        self.writes: list[str] = []

    def set(self, name: str, value: str) -> None:
        self.writes.append(name)
        super().set(name, value)


@pytest.fixture
def key() -> bytes:
    return generate_key()


@pytest.fixture
def store(key: bytes) -> CountingStore:
    return CountingStore({DATA_KEY: encode_key(key), GARMIN_TOKENS: "tokens-v1"})


def test_one_window_around_today_covers_a_normal_cycle() -> None:
    source = FakeSource()
    cycles = fetch_cycles(source, TODAY)
    assert source.windows == [(date(2026, 1, 24), date(2026, 4, 23))]
    assert [(c.start.isoformat(), c.length, c.predicted) for c in cycles] == [
        ("2026-02-01", 30, False),
        ("2026-03-03", 28, False),
        ("2026-03-31", 29, True),
    ]


def test_the_last_cycle_takes_garmins_predicted_length() -> None:
    last = fetch_cycles(FakeSource(), TODAY)[-1]
    assert last.length == 29


def test_a_cycle_older_than_the_window_is_fetched_with_a_second_window() -> None:
    source = FakeSource(last_confirmed="2026-03-03")
    cycles = fetch_cycles(source, date(2026, 4, 20))
    assert len(source.windows) == 2
    assert source.windows[1][0] == date(2026, 3, 3)
    assert date(2026, 3, 3) in [c.start for c in cycles]


def test_cycles_seen_in_both_windows_are_not_duplicated() -> None:
    cycles = fetch_cycles(FakeSource(last_confirmed="2026-03-03"), date(2026, 4, 20))
    starts = [c.start for c in cycles]
    assert len(starts) == len(set(starts))


def test_every_window_stays_within_garmins_90_day_limit() -> None:
    source = FakeSource(last_confirmed="2026-03-03")
    fetch_cycles(source, date(2026, 4, 20))
    assert all((end - start).days + 1 <= 90 for start, end in source.windows)


def test_the_written_file_decrypts_to_the_snapshot(
    tmp_path: Path, key: bytes, store: CountingStore
) -> None:
    out = tmp_path / "cycle-data.bin"
    assert run_sync(FakeSource(), store, out, NOW, TODAY) is Outcome.SYNCED
    payload = json.loads(unseal(key, out.read_bytes()))
    assert payload["schema"] == 1
    assert payload["synced_at"] == "2026-03-10T07:30:00Z"
    assert [c["start"] for c in payload["cycles"]] == ["2026-02-01", "2026-03-03", "2026-03-31"]


def test_without_a_data_key_nothing_is_fetched_or_written(tmp_path: Path) -> None:
    source = FakeSource()
    out = tmp_path / "cycle-data.bin"
    assert run_sync(source, MemoryStore(), out, NOW, TODAY) is Outcome.NO_KEY
    assert source.windows == []
    assert not out.exists()


def test_refreshed_tokens_are_written_back(tmp_path: Path, store: CountingStore) -> None:
    run_sync(FakeSource(tokens="tokens-v2"), store, tmp_path / "d.bin", NOW, TODAY)
    assert store.get(GARMIN_TOKENS) == "tokens-v2"


def test_unchanged_tokens_are_not_rewritten(tmp_path: Path, store: CountingStore) -> None:
    run_sync(FakeSource(tokens="tokens-v1"), store, tmp_path / "d.bin", NOW, TODAY)
    assert store.writes == []


def test_a_failed_fetch_keeps_the_previous_file_but_still_saves_refreshed_tokens(
    tmp_path: Path, store: CountingStore
) -> None:
    out = tmp_path / "cycle-data.bin"
    out.write_bytes(b"previous")
    source = FakeSource(tokens="tokens-v2")
    source.fail = True
    with pytest.raises(RuntimeError):
        run_sync(source, store, out, NOW, TODAY)
    assert out.read_bytes() == b"previous"
    assert store.get(GARMIN_TOKENS) == "tokens-v2"
