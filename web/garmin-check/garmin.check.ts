// Check the web app's cycle model (src/lib/cycle.ts) against the real Garmin responses.
//
// Run from web/ after the spike has written its dump:  npm run check:garmin
// Reads the local dump and reports only ok / FAIL / error per check, never a value, so the output
// can be shared without exposing health data. It complements `scripts.check_model` in sync/, which
// checks the Python side against the same dump.
//
// Safety: a failing check throws a fixed message, an error is reduced to its type name, and the
// dump is parsed inside a try/catch (a JSON syntax error message quotes a piece of the input).
// GARMIN_DUMP overrides the path, to try this harness on an invented dump.

import { readFileSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, it } from "vitest";
import { type Cycle, type Phase, cycleOn, dayOn, phaseOn, phases } from "../src/lib/cycle";
import { type IsoDate, daysBetween, localDate } from "../src/lib/dates";

const DUMP = process.env.GARMIN_DUMP ?? fileURLToPath(new URL("../../sync/.local/garmin_dump.json", import.meta.url));

// Phases in the order Garmin numbers them (currentPhase is 1 to 4).
const ORDER: Phase[] = ["menstrual", "follicular", "fertile", "luteal"];

interface CalendarSummary {
  startDate: string;
  periodLength: number;
  fertileWindowStart: number | null;
  lengthOfFertileWindow: number | null;
  predictedCycle: boolean;
}

interface DaySummary {
  startDate: string;
  dayInCycle: number;
  currentPhase: number;
  lengthOfCurrentPhase: number;
  daysUntilNextPhase: number;
  predictedCycleLength: number;
}

interface Dump {
  day: { daySummary: DaySummary };
  calendar: { cycleSummaries: CalendarSummary[] };
}

// The name is what check() reports, so it says why without carrying any content.
class DumpError extends Error {
  constructor(name: "DumpNotFound_RunTheSpikeFirst" | "DumpUnreadable") {
    super(name);
    this.name = name;
  }
}

function load(): { dump: Dump; asOf: IsoDate } {
  try {
    const dump = JSON.parse(readFileSync(DUMP, "utf-8")) as Dump;
    // The dump does not carry its date: use the file's, as scripts.check_model does.
    return { dump, asOf: localDate(statSync(DUMP).mtime) };
  } catch (error) {
    throw new DumpError(
      (error as NodeJS.ErrnoException).code === "ENOENT" ? "DumpNotFound_RunTheSpikeFirst" : "DumpUnreadable",
    );
  }
}

// Same construction as sync/app/cycle.py cycles_from_garmin.
function cyclesFromGarmin(summaries: CalendarSummary[], fallbackLength: number): Cycle[] {
  const byStart = new Map(summaries.map((s) => [s.startDate, s]));
  const starts = [...byStart.keys()].sort();
  return starts.map((start, index) => {
    const summary = byStart.get(start)!;
    const next = starts[index + 1];
    return {
      start,
      length: next ? daysBetween(start, next) : fallbackLength,
      periodLength: summary.periodLength,
      fertileStart: summary.fertileWindowStart || null,
      fertileLength: summary.lengthOfFertileWindow || 0,
      predicted: summary.predictedCycle,
    };
  });
}

function model() {
  const { dump, asOf } = load();
  const today = dump.day.daySummary;
  const cycles = cyclesFromGarmin(dump.calendar.cycleSummaries, today.predictedCycleLength);
  const current = cycleOn(cycles, asOf);
  return { today, cycles, current, asOf, span: current ? phaseOn(current, asOf) : null };
}

function check(label: string, test: () => boolean): void {
  it(label, () => {
    let passed = false;
    try {
      passed = test();
    } catch (error) {
      throw new Error(`error (${(error as Error).name})`);
    }
    if (!passed) throw new Error("FAIL");
  });
}

function info(label: string, value: () => string): void {
  it(`info: ${label}`, () => {
    try {
      console.log(`info ${label}: ${value()}`);
    } catch (error) {
      throw new Error(`error (${(error as Error).name})`);
    }
  });
}

describe("Model (web/src/lib/cycle.ts) against the Garmin dump", () => {
  check("the cycle in progress is the one of day.daySummary", () => {
    const { current, today } = model();
    return current?.start === today.startDate;
  });
  check("its length (start of the next cycle) = predictedCycleLength", () => {
    const { current, today } = model();
    return current?.length === today.predictedCycleLength;
  });
  check("the cycle day = dayInCycle", () => {
    const { current, today, asOf } = model();
    return current !== null && dayOn(current, asOf) === today.dayInCycle;
  });
  check("the derived phase = currentPhase, numbered 1 to 4 in cycle order", () => {
    const { span, today } = model();
    return span !== null && ORDER.indexOf(span.phase) + 1 === today.currentPhase;
  });
  check("the derived phase length = lengthOfCurrentPhase", () => {
    const { span, today } = model();
    return span !== null && span.lastDay - span.firstDay + 1 === today.lengthOfCurrentPhase;
  });
  info("daysUntilNextPhase counts", () => {
    const { current, span, today, asOf } = model();
    if (!current || !span) return "FAIL, no phase today";
    const remaining = span.lastDay - dayOn(current, asOf);
    if (today.daysUntilNextPhase === remaining) return "the days left, today excluded";
    if (today.daysUntilNextPhase === remaining + 1) return "the days left, today included";
    return "FAIL, neither convention";
  });
  check("every cycle has its four phases, in order", () => {
    const { cycles } = model();
    return cycles.every((cycle) => phases(cycle).map((span) => span.phase).join() === ORDER.join());
  });
});
