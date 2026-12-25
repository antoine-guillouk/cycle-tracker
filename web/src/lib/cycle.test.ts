import { describe, expect, it } from "vitest";
import { addDays, type IsoDate } from "./dates";
import { type Cycle, type Phase, cycleOn, dayOn, nextPeriodStart, phaseOn, phases } from "./cycle";

// The cycle logic lives here only (ADR 0005). The cases come from the Python implementation it
// replaced, with the same invented values. Building cycles from Garmin's calendar stays in
// sync/app/cycle.py and is tested in sync/tests/test_cycle.py.

function cycle(start: IsoDate, overrides: Partial<Cycle> = {}): Cycle {
  return {
    start,
    length: 28,
    periodLength: 5,
    fertileStart: 10,
    fertileLength: 7,
    predicted: false,
    ...overrides,
  };
}

// The cycles that cycles_from_garmin builds from CALENDAR with a fallback length of 30.
const CYCLES = [
  cycle("2026-01-01"),
  cycle("2026-01-29"),
  cycle("2026-02-26", { length: 30, predicted: true }),
];
const CYCLE = cycle("2026-01-01");

function phaseOnDay(c: Cycle, cycleDay: number): Phase | null {
  return phaseOn(c, addDays(c.start, cycleDay - 1))?.phase ?? null;
}

function shape(c: Cycle): [Phase, number, number][] {
  return phases(c).map((s) => [s.phase, s.firstDay, s.lastDay]);
}

describe("cycle", () => {
  it("numbers cycle days from 1 on the first day of the period", () => {
    expect(dayOn(CYCLE, "2026-01-01")).toBe(1);
    expect(dayOn(CYCLE, "2026-01-28")).toBe(28);
  });

  it("phases cover the whole cycle", () => {
    expect(shape(CYCLE)).toEqual([
      ["menstrual", 1, 5],
      ["follicular", 6, 9],
      ["fertile", 10, 16],
      ["luteal", 17, 28],
    ]);
  });

  it.each([
    [1, "menstrual"],
    [5, "menstrual"],
    [6, "follicular"],
    [9, "follicular"],
    [10, "fertile"],
    [16, "fertile"],
    [17, "luteal"],
    [28, "luteal"],
  ] as const)("phase at the boundary of cycle day %i is %s", (cycleDay, phase) => {
    expect(phaseOnDay(CYCLE, cycleDay)).toBe(phase);
  });

  it("late period extends the luteal phase", () => {
    expect(phaseOnDay(CYCLE, 31)).toBe("luteal");
  });

  it.each([null, 0])(
    "without a fertile window (start %s) only the period is known",
    (fertileStart) => {
      const c = cycle("2026-01-01", { fertileStart, fertileLength: 0 });
      expect(phases(c).map((s) => s.phase)).toEqual(["menstrual"]);
      expect(phaseOnDay(c, 5)).toBe("menstrual");
      expect(phaseOnDay(c, 6)).toBeNull();
      expect(phaseOnDay(c, 40)).toBeNull();
    },
  );

  it("period takes precedence over an overlapping fertile window", () => {
    const c = cycle("2026-01-01", { periodLength: 7, fertileStart: 6, fertileLength: 6 });
    expect(shape(c)).toEqual([
      ["menstrual", 1, 7],
      ["fertile", 8, 11],
      ["luteal", 12, 28],
    ]);
  });

  it("cycle_on returns the latest cycle already started", () => {
    expect(cycleOn(CYCLES, "2025-12-31")).toBeNull();
    expect(cycleOn(CYCLES, "2026-01-01")?.start).toBe("2026-01-01");
    expect(cycleOn(CYCLES, "2026-01-28")?.start).toBe("2026-01-01");
    expect(cycleOn(CYCLES, "2026-01-29")?.start).toBe("2026-01-29");
  });

  it("next period uses the next known cycle", () => {
    expect(nextPeriodStart(CYCLES, "2026-01-10")).toBe("2026-01-29");
    expect(nextPeriodStart(CYCLES, "2026-01-29")).toBe("2026-02-26");
  });

  it("next period falls back to the current cycle length", () => {
    expect(nextPeriodStart(CYCLES, "2026-03-01")).toBe("2026-03-28");
    // Late period: the expected date is already past.
    expect(nextPeriodStart(CYCLES, "2026-04-02")).toBe("2026-03-28");
    expect(nextPeriodStart([], "2026-01-01")).toBeNull();
  });
});
