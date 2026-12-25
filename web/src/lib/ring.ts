// Geometry of the cycle ring: where each phase arc and today's marker go. Pure, so it is tested
// without a browser; the component only draws what it returns.
//
// Angles are degrees, clockwise, 0 at 12 o'clock, which is where cycle day 1 starts. The cycle
// fills the ring except for an open stretch just before 12 o'clock (OVERFLOW_ANGLE) where the
// marker goes when the period is late, so the ring never wraps back onto day 1 by itself.

import { type Cycle, type Phase, phases } from "./cycle";
import { type IsoDate, addDays } from "./dates";

/** Phases of the ring: the four real ones, plus the stretch whose phase Garmin does not give. */
export type RingPhase = Phase | "unknown";

/** Drawing constants, in SVG user units (the ring is drawn in a SIZE x SIZE viewBox). */
export const RING = {
  size: 360,
  radius: 156,
  strokeWidth: 16,
  /** Visible space between two arcs, after their rounded ends. */
  gap: 2,
  markerRadius: 9,
  /** Open stretch of the ring, before day 1, where a late marker sits. */
  overflowAngle: 30,
} as const;

export interface RingArc {
  phase: RingPhase;
  firstDay: number;
  lastDay: number;
  days: number;
  firstDate: IsoDate;
  lastDate: IsoDate;
  /** Where the days of the phase begin and end on the ring, before the gap and rounded ends. */
  startAngle: number;
  endAngle: number;
  /** SVG path of the stroke to draw: the arc shortened so that rounded ends leave the gap. */
  path: string;
}

export interface RingMarker {
  /** Today's position, in degrees. */
  angle: number;
  x: number;
  y: number;
  /** Today is past the last day of the cycle: the period is due today or late. */
  overflow: boolean;
}

export interface Ring {
  length: number;
  arcs: RingArc[];
  marker: RingMarker;
  /** The open stretch past the end of the cycle, as a path to draw dashed. */
  overflowTrack: string;
  /** The part of it already travelled when the period is late; null otherwise. */
  overflowTravelled: string | null;
}

/** Share of the open stretch a late marker can use, and of what is left that each day keeps. */
const OVERFLOW_REACH = 0.85;
const OVERFLOW_PACE = 0.8;

const CENTRE = RING.size / 2;
const round = (n: number): number => Math.round(n * 100) / 100;

function point(angle: number): { x: number; y: number } {
  const radians = (angle * Math.PI) / 180;
  return {
    x: round(CENTRE + RING.radius * Math.sin(radians)),
    y: round(CENTRE - RING.radius * Math.cos(radians)),
  };
}

/** SVG path of an arc of the ring between two angles (at most one turn). */
export function arcPath(from: number, to: number): string {
  const start = point(from);
  const end = point(to);
  const large = to - from > 180 ? 1 : 0;
  return `M ${start.x} ${start.y} A ${RING.radius} ${RING.radius} 0 ${large} 1 ${end.x} ${end.y}`;
}

/** Angle taken by the rounded ends and the gap, on each side of an arc. */
function endInset(): number {
  const arcLength = RING.strokeWidth / 2 + RING.gap / 2;
  return (arcLength / RING.radius) * (180 / Math.PI);
}

function insetArc(start: number, end: number): [number, number] {
  // A very short phase keeps a dot rather than vanishing or inverting.
  const inset = Math.min(endInset(), Math.max(0, (end - start) / 2 - 0.5));
  return [start + inset, end - inset];
}

export function buildRing(cycle: Cycle, cycleDay: number): Ring {
  const length = cycle.length;
  const degreesPerDay = (360 - RING.overflowAngle) / length;

  // Garmin's spans can run past the cycle's own length; the ring stops at the length.
  const spans: { phase: RingPhase; firstDay: number; lastDay: number }[] = phases(cycle)
    .map((span) => ({ ...span, lastDay: Math.min(span.lastDay, length) }))
    .filter((span) => span.lastDay >= span.firstDay);
  const covered = spans.at(-1)?.lastDay ?? 0;
  if (covered < length) spans.push({ phase: "unknown", firstDay: covered + 1, lastDay: length });

  const arcs = spans.map((span): RingArc => {
    const startAngle = (span.firstDay - 1) * degreesPerDay;
    const endAngle = span.lastDay * degreesPerDay;
    return {
      ...span,
      days: span.lastDay - span.firstDay + 1,
      firstDate: addDays(cycle.start, span.firstDay - 1),
      lastDate: addDays(cycle.start, span.lastDay - 1),
      startAngle: round(startAngle),
      endAngle: round(endAngle),
      path: arcPath(...insetArc(startAngle, endAngle)),
    };
  });

  const cycleEnd = length * degreesPerDay;
  const overflow = cycleDay > length;
  // Past the end of the cycle the marker moves along the open stretch, a little less for each day
  // (a fixed share of the distance left), so it never reaches the stretch's far edge and never
  // looks like day 1 however late the period is.
  const margin = (RING.markerRadius / RING.radius) * (180 / Math.PI) + 2;
  const room = RING.overflowAngle - 2 * margin;
  const daysPast = Math.max(cycleDay - length - 1, 0);
  const travelled = overflow ? room * OVERFLOW_REACH * (1 - OVERFLOW_PACE ** (daysPast + 1)) : 0;
  const angle = overflow ? cycleEnd + margin + travelled : (cycleDay - 0.5) * degreesPerDay;
  const trackInset = endInset();

  return {
    length,
    arcs,
    marker: { angle: round(angle), ...point(angle), overflow },
    overflowTrack: arcPath(cycleEnd + trackInset, 360 - trackInset),
    overflowTravelled: overflow ? arcPath(cycleEnd + trackInset, angle) : null,
  };
}
