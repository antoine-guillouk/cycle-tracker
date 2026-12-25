// What the page shows, derived from the facts and today's date. Pure: the component only renders it.

import { type Phase, cycleOn, dayOn, nextPeriodStart, phaseOn } from "./cycle";
import { type IsoDate, daysBetween, localDate } from "./dates";
import { type Ring, buildRing } from "./ring";
import type { Snapshot } from "./snapshot";

/** The sync runs daily, so one day old is normal; two or more means it missed a run. */
export const STALE_AFTER_DAYS = 2;

export interface Freshness {
  syncedDaysAgo: number;
  stale: boolean;
}

export interface CycleDashboard extends Freshness {
  kind: "cycle";
  cycleDay: number;
  /** Null when the phase is unknown (no fertile window to place the phases). */
  phase: Phase | null;
  /** The start of this cycle is a Garmin prediction, not confirmed. */
  cyclePredicted: boolean;
  /** The next period, when it is still ahead (today counts as `inDays: 0`). */
  nextPeriod: { date: IsoDate; inDays: number } | null;
  /** Days the expected period is overdue; 0 when it is not. */
  lateByDays: number;
  /** The current cycle laid out as a ring: phase arcs with their dates, and today's marker. */
  ring: Ring;
}

export type Dashboard = CycleDashboard | (Freshness & { kind: "empty" });

export function buildDashboard(snapshot: Snapshot, today: IsoDate): Dashboard {
  const syncedDaysAgo = daysBetween(localDate(new Date(snapshot.syncedAt)), today);
  const freshness: Freshness = { syncedDaysAgo, stale: syncedDaysAgo >= STALE_AFTER_DAYS };

  const current = cycleOn(snapshot.cycles, today);
  if (!current) return { kind: "empty", ...freshness };

  const next = nextPeriodStart(snapshot.cycles, today);
  const inDays = next === null ? null : daysBetween(today, next);
  const cycleDay = dayOn(current, today);
  return {
    kind: "cycle",
    ...freshness,
    cycleDay,
    phase: phaseOn(current, today)?.phase ?? null,
    cyclePredicted: current.predicted,
    nextPeriod: next !== null && inDays !== null && inDays >= 0 ? { date: next, inDays } : null,
    lateByDays: inDays !== null && inDays < 0 ? -inDays : 0,
    ring: buildRing(current, cycleDay),
  };
}
