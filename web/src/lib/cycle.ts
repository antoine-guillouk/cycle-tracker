// Cycle logic: day number, phase and next period. Pure functions on plain data, a port of
// sync/app/cycle.py; sync/tests/test_cycle.py and cycle.test.ts share the same cases.
// Cycle days are numbered from 1; day 1 is the first day of the period.

import { addDays, daysBetween, type IsoDate } from "./dates";

export type Phase = "menstrual" | "follicular" | "fertile" | "luteal";

export interface PhaseSpan {
  phase: Phase;
  firstDay: number;
  lastDay: number;
}

export interface Cycle {
  start: IsoDate;
  /** Real length if the next cycle is known, the predicted length otherwise. */
  length: number;
  periodLength: number;
  /** Cycle day where the fertile window opens; null when Garmin gives none. */
  fertileStart: number | null;
  fertileLength: number;
  /** True while the start of the cycle is a Garmin prediction, not confirmed. */
  predicted: boolean;
}

export function dayOn(cycle: Cycle, day: IsoDate): number {
  return daysBetween(cycle.start, day) + 1;
}

export function phases(cycle: Cycle): PhaseSpan[] {
  const spans: PhaseSpan[] = [{ phase: "menstrual", firstDay: 1, lastDay: cycle.periodLength }];
  if (cycle.fertileStart !== null && cycle.fertileStart > 0 && cycle.fertileLength > 0) {
    const fertileFirst = Math.max(cycle.fertileStart, cycle.periodLength + 1);
    const fertileLast = cycle.fertileStart + cycle.fertileLength - 1;
    spans.push(
      { phase: "follicular", firstDay: cycle.periodLength + 1, lastDay: fertileFirst - 1 },
      { phase: "fertile", firstDay: fertileFirst, lastDay: fertileLast },
      { phase: "luteal", firstDay: fertileLast + 1, lastDay: cycle.length },
    );
  }
  return spans.filter((span) => span.lastDay - span.firstDay + 1 > 0);
}

/** Phase on a date, or null when unknown (no fertile window to place the phases). */
export function phaseOn(cycle: Cycle, day: IsoDate): PhaseSpan | null {
  const cycleDay = dayOn(cycle, day);
  const spans = phases(cycle);
  const found = spans.find((span) => span.firstDay <= cycleDay && cycleDay <= span.lastDay);
  if (found) return found;
  // Late period: the luteal phase carries on past the predicted length.
  const last = spans.at(-1);
  if (last && last.phase === "luteal" && cycleDay > last.lastDay) return last;
  return null;
}

/** The cycle in progress on a date: the latest one started on or before it. */
export function cycleOn(cycles: readonly Cycle[], day: IsoDate): Cycle | null {
  // ISO dates sort the same as calendar dates.
  return cycles.reduce<Cycle | null>(
    (latest, cycle) =>
      cycle.start <= day && (latest === null || cycle.start > latest.start) ? cycle : latest,
    null,
  );
}

/**
 * Start of the next period after `day`. With no known upcoming cycle it is deduced from the
 * length of the current one, and may already be past if the period is late.
 */
export function nextPeriodStart(cycles: readonly Cycle[], day: IsoDate): IsoDate | null {
  const upcoming = cycles.filter((cycle) => cycle.start > day).map((cycle) => cycle.start);
  if (upcoming.length > 0) return upcoming.reduce((a, b) => (a < b ? a : b));
  const current = cycleOn(cycles, day);
  return current ? addDays(current.start, current.length) : null;
}
