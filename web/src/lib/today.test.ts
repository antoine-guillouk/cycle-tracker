import { describe, expect, it } from "vitest";
import { todayOverride } from "./today";

describe("today override", () => {
  it("reads a date from the URL", () => {
    expect(todayOverride("?today=2026-03-12")).toBe("2026-03-12");
  });

  it("ignores a missing, malformed or impossible date", () => {
    expect(todayOverride("")).toBeNull();
    expect(todayOverride("?other=1")).toBeNull();
    expect(todayOverride("?today=tomorrow")).toBeNull();
    expect(todayOverride("?today=2026-02-30")).toBeNull();
  });
});
