from datetime import date
from typing import Any

from app.cycle import cycles_from_garmin

# The cycle logic itself (days, phases, next period) is tested in web/src/lib/cycle.test.ts.


def summary(start: str, predicted: bool = False, **overrides: Any) -> dict[str, Any]:
    """Cycle summary in the Garmin calendar format, with invented values."""
    return {
        "startDate": start,
        "periodLength": 5,
        "fertileWindowStart": 10,
        "lengthOfFertileWindow": 7,
        "educationContentMod": 0,
        "predictedCycle": predicted,
        **overrides,
    }


CALENDAR = [summary("2026-01-01"), summary("2026-01-29"), summary("2026-02-26", predicted=True)]


def test_cycle_length_is_the_gap_to_the_next_cycle() -> None:
    cycles = cycles_from_garmin(CALENDAR, fallback_length=30)
    assert [c.start for c in cycles] == [date(2026, 1, 1), date(2026, 1, 29), date(2026, 2, 26)]
    assert [c.length for c in cycles] == [28, 28, 30]
    assert [c.predicted for c in cycles] == [False, False, True]


def test_cycles_seen_in_several_calendar_windows_are_merged() -> None:
    overlapping = [*CALENDAR[1:], *CALENDAR[:2]]
    assert cycles_from_garmin(overlapping, 30) == cycles_from_garmin(CALENDAR, 30)


def test_the_fertile_window_is_kept_when_garmin_gives_one() -> None:
    [cycle] = cycles_from_garmin([summary("2026-01-01")], 28)
    assert (cycle.fertile_start, cycle.fertile_length) == (10, 7)


def test_a_missing_or_zero_fertile_window_becomes_none_and_zero() -> None:
    for overrides in (
        {"fertileWindowStart": None, "lengthOfFertileWindow": None},
        {"fertileWindowStart": 0, "lengthOfFertileWindow": 0},
    ):
        [cycle] = cycles_from_garmin([summary("2026-01-01", **overrides)], 28)
        assert (cycle.fertile_start, cycle.fertile_length) == (None, 0)
