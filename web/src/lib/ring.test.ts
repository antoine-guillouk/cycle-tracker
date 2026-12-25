import { describe, expect, it } from "vitest";
import type { Cycle } from "./cycle";
import { RING, arcPath, buildRing } from "./ring";

// Invented cycles, same shape as contract/fixtures.
function cycle(overrides: Partial<Cycle> = {}): Cycle {
  return {
    start: "2026-01-04",
    length: 28,
    periodLength: 5,
    fertileStart: 10,
    fertileLength: 7,
    predicted: false,
    ...overrides,
  };
}

const PER_DAY = (360 - RING.overflowAngle) / 28;

describe("ring", () => {
  it("lays out the four phases in cycle order with their days and calendar dates", () => {
    const ring = buildRing(cycle(), 3);
    expect(
      ring.arcs.map((a) => [a.phase, a.firstDay, a.lastDay, a.days, a.firstDate, a.lastDate]),
    ).toEqual([
      ["menstrual", 1, 5, 5, "2026-01-04", "2026-01-08"],
      ["follicular", 6, 9, 4, "2026-01-09", "2026-01-12"],
      ["fertile", 10, 16, 7, "2026-01-13", "2026-01-19"],
      ["luteal", 17, 28, 12, "2026-01-20", "2026-01-31"],
    ]);
    expect(ring.length).toBe(28);
  });

  it("starts day 1 at 12 o'clock and sizes each arc in proportion to its days", () => {
    const { arcs } = buildRing(cycle(), 3);
    expect(arcs[0]?.startAngle).toBe(0);
    for (const arc of arcs) {
      expect(arc.endAngle - arc.startAngle).toBeCloseTo(arc.days * PER_DAY, 1);
    }
    for (let i = 1; i < arcs.length; i++) {
      expect(arcs[i]?.startAngle).toBeCloseTo(arcs[i - 1]?.endAngle ?? NaN, 1);
    }
  });

  it("leaves the open stretch before 12 o'clock free of phases", () => {
    const { arcs } = buildRing(cycle(), 3);
    expect(arcs.at(-1)?.endAngle).toBeCloseTo(360 - RING.overflowAngle, 1);
  });

  it("puts the marker in the middle of today's day", () => {
    const ring = buildRing(cycle(), 1);
    expect(ring.marker.angle).toBeCloseTo(0.5 * PER_DAY, 1);
    expect(ring.marker.overflow).toBe(false);
    expect(ring.overflowTravelled).toBeNull();
    // Just right of 12 o'clock: x slightly above the centre, y near the top.
    expect(ring.marker.x).toBeGreaterThan(RING.size / 2);
    expect(ring.marker.y).toBeLessThan(RING.size / 2 - RING.radius + 5);
  });

  it("places the marker on the arc of the current phase", () => {
    const ring = buildRing(cycle(), 12);
    const fertile = ring.arcs.find((a) => a.phase === "fertile");
    expect(ring.marker.angle).toBeGreaterThan(fertile?.startAngle ?? NaN);
    expect(ring.marker.angle).toBeLessThan(fertile?.endAngle ?? NaN);
  });

  it("keeps the marker on the last day of the cycle inside the luteal arc", () => {
    const ring = buildRing(cycle(), 28);
    expect(ring.marker.overflow).toBe(false);
    expect(ring.marker.angle).toBeLessThan(ring.arcs.at(-1)?.endAngle ?? NaN);
  });

  it("shows only the period and an unknown stretch when there is no fertile window", () => {
    const ring = buildRing(cycle({ fertileStart: null, fertileLength: 0, predicted: true }), 8);
    expect(ring.arcs.map((a) => [a.phase, a.firstDay, a.lastDay])).toEqual([
      ["menstrual", 1, 5],
      ["unknown", 6, 28],
    ]);
    expect(ring.arcs[1]?.firstDate).toBe("2026-01-09");
    expect(ring.arcs[1]?.lastDate).toBe("2026-01-31");
  });

  it("has no unknown stretch when the phases cover the whole cycle", () => {
    expect(buildRing(cycle(), 3).arcs.some((a) => a.phase === "unknown")).toBe(false);
  });

  it("stops the ring at the cycle length when Garmin's phases run past it", () => {
    const ring = buildRing(cycle({ length: 20, fertileStart: 18, fertileLength: 7 }), 5);
    expect(ring.arcs.at(-1)).toMatchObject({ phase: "fertile", firstDay: 18, lastDay: 20 });
    expect(ring.arcs.every((a) => a.endAngle <= 360 - RING.overflowAngle + 0.01)).toBe(true);
  });

  it("puts a late marker past the end of the last arc, in the open stretch", () => {
    const ring = buildRing(cycle(), 31);
    const end = ring.arcs.at(-1)?.endAngle ?? NaN;
    expect(ring.marker.overflow).toBe(true);
    expect(ring.marker.angle).toBeGreaterThan(end);
    expect(ring.marker.angle).toBeLessThan(360);
    expect(ring.overflowTravelled).not.toBeNull();
  });

  it("moves the late marker further for each day of delay", () => {
    const one = buildRing(cycle(), 29).marker.angle;
    const two = buildRing(cycle(), 30).marker.angle;
    expect(two).toBeGreaterThan(one);
  });

  it("never wraps a very late marker back onto day 1", () => {
    for (const day of [40, 100, 1000]) {
      const { marker } = buildRing(cycle(), day);
      expect(marker.angle).toBeGreaterThan(360 - RING.overflowAngle);
      // Clear of the day 1 arc, whose first dot sits at 0 degrees.
      expect(marker.angle).toBeLessThan(360 - 8);
    }
  });

  it("keeps a late marker clear of the last arc, even on the first day past the end", () => {
    const end = buildRing(cycle(), 29).arcs.at(-1)?.endAngle ?? NaN;
    expect(buildRing(cycle(), 29).marker.angle - end).toBeGreaterThan(5);
  });

  it("keeps a short phase as a dot instead of inverting its arc", () => {
    const ring = buildRing(cycle({ length: 40, periodLength: 1, fertileStart: 2, fertileLength: 1 }), 1);
    for (const arc of ring.arcs) {
      expect(arc.path).toMatch(/^M [\d.]+ [\d.]+ A 156 156 0 [01] 1 [\d.]+ [\d.]+$/);
    }
  });

  it("draws an arc of less than half a turn with the small-arc flag, more with the large", () => {
    expect(arcPath(0, 90)).toContain("0 0 1");
    expect(arcPath(0, 270)).toContain("0 1 1");
  });

  it("starts a path at 12 o'clock at the top of the ring", () => {
    expect(arcPath(0, 90)).toBe(
      `M ${RING.size / 2} ${RING.size / 2 - RING.radius} A ${RING.radius} ${RING.radius} 0 0 1 ${RING.size / 2 + RING.radius} ${RING.size / 2}`,
    );
  });

  it("shortens each arc so rounded ends leave a gap between neighbours", () => {
    const { arcs } = buildRing(cycle(), 3);
    const [first, second] = arcs;
    // The stroke ends before the boundary between the two phases, on both sides.
    const boundary = first?.endAngle ?? NaN;
    expect(first?.path).not.toBe(arcPath(first?.startAngle ?? NaN, boundary));
    expect(second?.path).not.toBe(arcPath(boundary, second?.endAngle ?? NaN));
  });
});
