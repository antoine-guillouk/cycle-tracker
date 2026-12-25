import { describe, expect, it } from "vitest";
import type { Cycle } from "./cycle";
import { buildDashboard } from "./dashboard";
import type { Snapshot } from "./snapshot";

// Invented cycles, same shape as contract/fixtures. Midday UTC keeps the local sync date stable
// across timezones.
const CYCLES: Cycle[] = [
  { start: "2026-01-04", length: 28, periodLength: 5, fertileStart: 10, fertileLength: 7, predicted: false },
  { start: "2026-02-01", length: 30, periodLength: 6, fertileStart: 12, fertileLength: 6, predicted: false },
  { start: "2026-03-03", length: 29, periodLength: 5, fertileStart: null, fertileLength: 0, predicted: true },
];
const SNAPSHOT: Snapshot = { syncedAt: "2026-03-05T12:00:00Z", cycles: CYCLES };

describe("dashboard", () => {
  it("shows day 1 and the menstrual phase on the first day of a period", () => {
    expect(buildDashboard(SNAPSHOT, "2026-02-01")).toMatchObject({
      kind: "cycle",
      cycleDay: 1,
      phase: "menstrual",
      cyclePredicted: false,
      nextPeriod: { date: "2026-03-03", inDays: 30 },
      lateByDays: 0,
    });
  });

  it("shows the fertile phase inside the fertile window", () => {
    expect(buildDashboard(SNAPSHOT, "2026-02-12")).toMatchObject({
      cycleDay: 12,
      phase: "fertile",
      nextPeriod: { date: "2026-03-03", inDays: 19 },
    });
  });

  it("flags a cycle whose start is only predicted", () => {
    expect(buildDashboard(SNAPSHOT, "2026-03-10")).toMatchObject({
      cycleDay: 8,
      cyclePredicted: true,
    });
  });

  it("has no phase when the cycle has no fertile window to place it", () => {
    expect(buildDashboard(SNAPSHOT, "2026-03-10")).toMatchObject({ phase: null });
  });

  it("deduces the next period from the cycle length when none is known", () => {
    expect(buildDashboard(SNAPSHOT, "2026-03-10")).toMatchObject({
      nextPeriod: { date: "2026-04-01", inDays: 22 },
    });
  });

  it("counts the period as due today on its expected day", () => {
    expect(buildDashboard(SNAPSHOT, "2026-04-01")).toMatchObject({
      nextPeriod: { date: "2026-04-01", inDays: 0 },
      lateByDays: 0,
    });
  });

  it("reports a late period instead of a next date", () => {
    expect(buildDashboard(SNAPSHOT, "2026-04-05")).toMatchObject({
      nextPeriod: null,
      lateByDays: 4,
      phase: null,
    });
  });

  it("is empty before the first known cycle", () => {
    expect(buildDashboard(SNAPSHOT, "2025-12-31").kind).toBe("empty");
  });

  it("is empty when there are no cycles at all", () => {
    expect(buildDashboard({ ...SNAPSHOT, cycles: [] }, "2026-03-10").kind).toBe("empty");
  });

  it("treats a sync from yesterday as normal and from two days ago as stale", () => {
    expect(buildDashboard(SNAPSHOT, "2026-03-05")).toMatchObject({ syncedDaysAgo: 0, stale: false });
    expect(buildDashboard(SNAPSHOT, "2026-03-06")).toMatchObject({ syncedDaysAgo: 1, stale: false });
    expect(buildDashboard(SNAPSHOT, "2026-03-07")).toMatchObject({ syncedDaysAgo: 2, stale: true });
  });

  it("reports staleness even when there is no cycle to show", () => {
    expect(buildDashboard({ ...SNAPSHOT, cycles: [] }, "2026-03-20")).toMatchObject({
      kind: "empty",
      stale: true,
    });
  });
});

describe("dashboard ring", () => {
  function ringOn(today: string) {
    const d = buildDashboard(SNAPSHOT, today);
    if (d.kind !== "cycle") throw new Error("expected a cycle");
    return d.ring;
  }

  it("lays out the current cycle, not the others", () => {
    const ring = ringOn("2026-02-12");
    expect(ring.length).toBe(30);
    expect(ring.arcs[0]).toMatchObject({ phase: "menstrual", firstDate: "2026-02-01", lastDate: "2026-02-06" });
    expect(ring.arcs.map((a) => a.phase)).toEqual(["menstrual", "follicular", "fertile", "luteal"]);
  });

  it("gives a confirmed cycle its four phases and a predicted one only the period and the unknown", () => {
    expect(ringOn("2026-02-12").arcs).toHaveLength(4);
    expect(ringOn("2026-03-10").arcs.map((a) => a.phase)).toEqual(["menstrual", "unknown"]);
  });

  it("puts the marker past the cycle when the period is late", () => {
    const ring = ringOn("2026-04-05");
    expect(ring.marker.overflow).toBe(true);
    expect(ring.overflowTravelled).not.toBeNull();
  });

  it("keeps the marker inside the cycle until its last day, and past it from the day the period is due", () => {
    expect(ringOn("2026-03-31").marker.overflow).toBe(false);
    expect(ringOn("2026-04-01").marker.overflow).toBe(true);
  });
});
