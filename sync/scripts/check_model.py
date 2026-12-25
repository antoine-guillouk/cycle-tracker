"""Check the sync's model (``app.cycle``) against the real Garmin responses.

Run from ``sync/`` after ``scripts.garmin_spike``:

    uv run python -m scripts.check_model

Reads ``.local/garmin_dump.json`` and prints only true/false results, never a value, so the output
can be shared without exposing health data. The phase logic lives in the web app and is checked
against the same dump by ``npm run check:garmin`` in ``web/``.
"""

import json
import traceback
from collections.abc import Callable
from datetime import date, datetime
from itertools import pairwise
from typing import Any

from app.cycle import cycles_from_garmin
from scripts.garmin_spike import DUMP_FILE


def check(label: str, test: Callable[[], Any]) -> None:
    try:
        print(f"  {'ok    ' if test() else 'FAIL  '} {label}")
    except Exception as err:
        # An exception message may contain a value: only its type is printed.
        print(f"  error   {label} ({type(err).__name__})")


def info(label: str, value: Callable[[], Any]) -> None:
    try:
        print(f"  info    {label}: {value()}")
    except Exception as err:
        print(f"  error   {label} ({type(err).__name__})")


def iso(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def main() -> None:
    dump = json.loads(DUMP_FILE.read_text(encoding="utf-8"))
    # The dump does not carry its date: use the file's.
    as_of = date.fromtimestamp(DUMP_FILE.stat().st_mtime)
    today = dump["day"]["daySummary"]
    calendar = dump["calendar"]["cycleSummaries"]
    history = sorted(dump["reports"]["cycleSummaries"], key=lambda s: s["startDate"])

    print("Format")
    check(
        "all dates use the YYYY-MM-DD format",
        lambda: (
            all(iso(s["startDate"]) for s in [today, *calendar, *history])
            and iso(dump["last_confirmed"]["periodStartDate"])
        ),
    )
    check("cycle_summary is identical to day.daySummary", lambda: dump["cycle_summary"] == today)
    check(
        "dayInCycle = days elapsed since startDate + 1",
        lambda: today["dayInCycle"] == (as_of - iso(today["startDate"])).days + 1,
    )

    print("Calendar")
    starts = [s["startDate"] for s in calendar]
    check("one cycle per start date", lambda: len(set(starts)) == len(starts))
    check("today's cycle is in it", lambda: today["startDate"] in starts)
    check(
        "... with the same period and fertile window",
        lambda: all(
            s[key] == today[key]
            for s in calendar
            if s["startDate"] == today["startDate"]
            for key in ("periodLength", "fertileWindowStart", "lengthOfFertileWindow")
        ),
    )
    upcoming = [s for s in calendar if iso(s["startDate"]) > as_of]
    started = [s for s in calendar if iso(s["startDate"]) <= as_of]
    info("upcoming cycles in the 90-day window", lambda: len(upcoming))
    check(
        "upcoming cycles are all marked predicted",
        lambda: all(s["predictedCycle"] for s in upcoming),
    )
    check(
        "no cycle already started is marked predicted",
        lambda: not any(s["predictedCycle"] for s in started),
    )
    check(
        "last_confirmed = the last non-predicted cycle of the calendar",
        lambda: (
            dump["last_confirmed"]["periodStartDate"]
            == max(s["startDate"] for s in calendar if not s["predictedCycle"])
        ),
    )

    print("Model (app.cycle)")
    cycles = cycles_from_garmin(calendar, today["predictedCycleLength"])
    current = next((c for c in cycles if c.start == iso(today["startDate"])), None)
    check("today's cycle is among the built cycles", lambda: current is not None)
    check(
        "its length (start of the next cycle) = predictedCycleLength",
        lambda: current is not None and current.length == today["predictedCycleLength"],
    )
    check(
        "a fertile window is given for every cycle",
        lambda: all(c.fertile_start for c in cycles),
    )
    check(
        "the period and the fertile window never overlap",
        lambda: all(c.fertile_start > c.period_length for c in cycles if c.fertile_start),
    )

    print("History (reports)")
    check(
        "cycleLength = gap between two cycle starts",
        lambda: all(
            (iso(after["startDate"]) - iso(before["startDate"])).days == before["cycleLength"]
            for before, after in pairwise(history)
        ),
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        # No traceback: its message could contain a value from the dump.
        lines = [
            f.lineno for f in traceback.extract_tb(err.__traceback__) if f.filename == __file__
        ]
        raise SystemExit(f"Stopped: {type(err).__name__}, line {lines[-1]}") from None
