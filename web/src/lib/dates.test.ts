import { describe, expect, it } from "vitest";
import { addDays, daysBetween, fromEpochDay, localDate, toEpochDay } from "./dates";

describe("dates", () => {
  it("round-trips a date through epoch days", () => {
    expect(fromEpochDay(toEpochDay("2026-03-05"))).toBe("2026-03-05");
  });

  it("adds days across month and year ends", () => {
    expect(addDays("2026-01-31", 1)).toBe("2026-02-01");
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(addDays("2026-03-01", -1)).toBe("2026-02-28");
  });

  it("counts whole days between two dates, negative when going back", () => {
    expect(daysBetween("2026-01-01", "2026-01-29")).toBe(28);
    expect(daysBetween("2026-01-29", "2026-01-01")).toBe(-28);
    expect(daysBetween("2026-05-05", "2026-05-05")).toBe(0);
  });

  it("is not shifted by daylight-saving changes", () => {
    expect(daysBetween("2026-03-28", "2026-03-30")).toBe(2);
    expect(daysBetween("2026-10-24", "2026-10-26")).toBe(2);
  });

  it("rejects malformed and impossible dates without echoing them", () => {
    for (const bad of ["2026-2-1", "2026-02-30", "not a date", "2026-13-01", ""]) {
      expect(() => toEpochDay(bad)).toThrowError(/^invalid date$/);
    }
  });

  it("reads the local calendar date of an instant", () => {
    expect(localDate(new Date(2026, 2, 5, 23, 59))).toBe("2026-03-05");
    expect(localDate(new Date(2026, 2, 5, 0, 1))).toBe("2026-03-05");
  });
});
