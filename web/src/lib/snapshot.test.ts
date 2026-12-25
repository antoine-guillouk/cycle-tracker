import { describe, expect, it } from "vitest";
import { SnapshotError, parseSnapshot } from "./snapshot";

const CYCLE = {
  start: "2026-01-04",
  length: 28,
  period_length: 5,
  fertile_start: 10,
  fertile_length: 7,
  predicted: false,
};

function payload(overrides: Record<string, unknown> = {}): Uint8Array {
  return new TextEncoder().encode(
    JSON.stringify({ schema: 1, synced_at: "2026-03-05T07:30:00Z", cycles: [CYCLE], ...overrides }),
  );
}

function failure(bytes: Uint8Array): SnapshotError {
  try {
    parseSnapshot(bytes);
  } catch (error) {
    expect(error).toBeInstanceOf(SnapshotError);
    return error as SnapshotError;
  }
  throw new Error("expected parsing to fail");
}

describe("snapshot", () => {
  it("reads the facts of a valid payload", () => {
    expect(parseSnapshot(payload())).toEqual({
      syncedAt: "2026-03-05T07:30:00Z",
      cycles: [
        {
          start: "2026-01-04",
          length: 28,
          periodLength: 5,
          fertileStart: 10,
          fertileLength: 7,
          predicted: false,
        },
      ],
    });
  });

  it("accepts a cycle without a fertile window", () => {
    const bare = { ...CYCLE, fertile_start: null, fertile_length: 0, predicted: true };
    const [cycle] = parseSnapshot(payload({ cycles: [bare] })).cycles;
    expect(cycle?.fertileStart).toBeNull();
    expect(cycle?.predicted).toBe(true);
  });

  it("lists cycles oldest first whatever the order received", () => {
    const later = { ...CYCLE, start: "2026-02-01" };
    const starts = parseSnapshot(payload({ cycles: [later, CYCLE] })).cycles.map((c) => c.start);
    expect(starts).toEqual(["2026-01-04", "2026-02-01"]);
  });

  it("refuses a schema version it does not know", () => {
    expect(failure(payload({ schema: 2 })).message).toMatch(/schema/);
  });

  it.each([
    ["start", { start: "2026-02-30" }],
    ["start", { start: 20260104 }],
    ["length", { length: 0 }],
    ["period_length", { period_length: "5" }],
    ["fertile_start", { fertile_start: -1 }],
    ["fertile_length", { fertile_length: 1.5 }],
    ["predicted", { predicted: "no" }],
  ])("names the invalid field %s without echoing its value", (field, bad) => {
    const error = failure(payload({ cycles: [{ ...CYCLE, ...bad }] }));
    expect(error.message).toBe(`cycles[0].${field} is invalid`);
  });

  it.each([
    ["a malformed sync time", { synced_at: "yesterday" }],
    ["cycles that are not a list", { cycles: {} }],
  ])("rejects %s", (_name, overrides) => {
    failure(payload(overrides));
  });

  it("rejects bytes that are not JSON", () => {
    expect(failure(new Uint8Array([0xff, 0xfe])).message).toMatch(/JSON/);
    expect(failure(new TextEncoder().encode("[]")).message).toMatch(/object/);
  });
});
