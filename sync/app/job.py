"""The daily sync: read cycle facts from Garmin, seal them, write the data file.

Orchestration over plain data and small protocols, so it is tested with fakes and no network.
It never logs in: the session comes from the stored tokens or the job stops.
"""

from datetime import date, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

from app.cycle import Cycle, cycles_from_garmin
from app.datafile import write_private_atomic
from app.envelope import decode_key, seal
from app.garmin_client import MAX_CALENDAR_DAYS
from app.secret_store import DATA_KEY, GARMIN_TOKENS, SecretStore
from app.snapshot import build_snapshot, encode_snapshot


class CycleSource(Protocol):
    """The part of ``GarminReader`` the job needs."""

    def day(self, day: date) -> dict[str, Any]: ...

    def calendar(self, start: date, end: date) -> dict[str, Any]: ...

    def last_confirmed(self, day: date) -> dict[str, Any]: ...

    def dump_tokens(self) -> str: ...


class Publisher(Protocol):
    """Sends a copy of the written file to where the app is served from (the Pi, in V2).

    It only ever sees the encrypted file. It raises when the copy could not be sent.
    """

    def publish(self, path: Path) -> None: ...


class Outcome(StrEnum):
    SYNCED = "synced"
    NO_KEY = "no_key"


def fetch_cycles(source: CycleSource, today: date) -> list[Cycle]:
    """Cycles around ``today``, built from the Garmin calendar.

    One 90-day window centred on today. A cycle that started before it (long or late) is
    added with a second window from its start, so the cycle in progress is never missing.
    """
    window_start = today - timedelta(days=MAX_CALENDAR_DAYS // 2)
    window_end = window_start + timedelta(days=MAX_CALENDAR_DAYS - 1)
    fallback_length: int = source.day(today)["daySummary"]["predictedCycleLength"]
    summaries: list[dict[str, Any]] = list(
        source.calendar(window_start, window_end)["cycleSummaries"]
    )

    last_start = date.fromisoformat(source.last_confirmed(today)["periodStartDate"])
    if last_start < window_start:
        end = last_start + timedelta(days=MAX_CALENDAR_DAYS - 1)
        summaries += source.calendar(last_start, end)["cycleSummaries"]
    return cycles_from_garmin(summaries, fallback_length)


def run_sync(
    source: CycleSource,
    store: SecretStore,
    out_path: Path,
    now: datetime,
    today: date,
) -> Outcome:
    key_text = store.get(DATA_KEY)
    if key_text is None:
        return Outcome.NO_KEY
    key = decode_key(key_text)
    try:
        cycles = fetch_cycles(source, today)
        envelope = seal(key, encode_snapshot(build_snapshot(cycles, now)))
        write_private_atomic(out_path, envelope)
        return Outcome.SYNCED
    finally:
        # Garmin may have rotated the refresh token during this run. Keep the new one even if
        # the fetch failed, or the session would be lost.
        save_tokens(source, store)


def save_tokens(source: CycleSource, store: SecretStore) -> None:
    tokens = source.dump_tokens()
    if tokens != store.get(GARMIN_TOKENS):
        store.set(GARMIN_TOKENS, tokens)
