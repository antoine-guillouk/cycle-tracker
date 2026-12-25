"""Cycle facts as the sync ships them, and how they are built from Garmin's calendar.

Pure data: no network, no storage. Cycle days, phases and the next period are derived in the web
app (``web/src/lib/cycle.ts``) from these facts (ADR 0005); the sync only collects them.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class Cycle:
    start: date
    # Real length if the next cycle is known, Garmin's predicted length otherwise.
    length: int
    period_length: int
    # Cycle day where the fertile window opens; None if Garmin does not predict one.
    fertile_start: int | None
    fertile_length: int
    # True while the start of the cycle is a Garmin prediction, not confirmed.
    predicted: bool


def cycles_from_garmin(summaries: Iterable[dict[str, Any]], fallback_length: int) -> list[Cycle]:
    """Build cycles from the ``cycleSummaries`` of the Garmin calendar.

    Garmin does not give the cycle length there: it is the gap to the start of the next cycle,
    and ``fallback_length`` (the predicted length) for the last one. Cycles that appear in
    several calendar windows are merged.
    """
    by_start = {date.fromisoformat(s["startDate"]): s for s in summaries}
    starts = sorted(by_start)
    cycles = []
    for start, next_start in zip(starts, [*starts[1:], None]):
        summary = by_start[start]
        cycles.append(
            Cycle(
                start=start,
                length=(next_start - start).days if next_start else fallback_length,
                period_length=summary["periodLength"],
                fertile_start=summary.get("fertileWindowStart") or None,
                fertile_length=summary.get("lengthOfFertileWindow") or 0,
                predicted=summary["predictedCycle"],
            )
        )
    return cycles
