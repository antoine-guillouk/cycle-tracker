import { describe, expect, it } from "vitest";
import { shouldReload } from "./refresh";

const TODAY = "2026-03-12";

describe("coming back to the app", () => {
  it("loads again when the last load failed", () => {
    expect(shouldReload({ step: "load-failed" }, TODAY)).toBe(true);
  });

  it("loads again when the dashboard was built for an earlier day", () => {
    expect(shouldReload({ step: "ready", shownOn: "2026-03-11" }, TODAY)).toBe(true);
  });

  it("leaves a dashboard built for today alone", () => {
    expect(shouldReload({ step: "ready", shownOn: TODAY }, TODAY)).toBe(false);
  });

  it("leaves the key form, a load in progress and an unreadable file alone", () => {
    expect(shouldReload({ step: "needs-key" }, TODAY)).toBe(false);
    expect(shouldReload({ step: "loading" }, TODAY)).toBe(false);
    expect(shouldReload({ step: "error" }, TODAY)).toBe(false);
  });
});
