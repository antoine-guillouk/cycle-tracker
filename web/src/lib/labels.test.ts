import { describe, expect, it } from "vitest";
import { buildDashboard } from "./dashboard";
import {
  LOAD_FAILURE_TEXT,
  PHASE_DEFINITIONS,
  PHASE_LABELS,
  formatDate,
  formatRange,
  lateText,
  nextPeriodText,
  ringDescription,
  ringPhaseLabel,
  staleText,
} from "./labels";
import type { Snapshot } from "./snapshot";

// Invented cycles, same shape as contract/fixtures.
const SNAPSHOT: Snapshot = {
  syncedAt: "2026-03-05T12:00:00Z",
  cycles: [
    { start: "2026-02-01", length: 30, periodLength: 6, fertileStart: 12, fertileLength: 6, predicted: false },
    { start: "2026-03-03", length: 29, periodLength: 5, fertileStart: null, fertileLength: 0, predicted: true },
  ],
};

describe("labels", () => {
  it("has a French label for every phase", () => {
    expect(Object.values(PHASE_LABELS)).toEqual([
      "Règles",
      "Phase folliculaire",
      "Fenêtre de fertilité",
      "Phase lutéale",
    ]);
  });

  it("writes dates as day and month in French", () => {
    expect(formatDate("2026-03-14")).toBe("14 mars");
    expect(formatDate("2026-02-01")).toMatch(/^1(er)? février$/);
  });

  it("words the next period for today, tomorrow and later", () => {
    expect(nextPeriodText(0, "2026-03-14")).toBe("Prochaines règles prévues aujourd'hui");
    expect(nextPeriodText(1, "2026-03-14")).toBe("Prochaines règles prévues demain (14 mars)");
    expect(nextPeriodText(12, "2026-03-14")).toBe("Prochaines règles dans 12 jours (14 mars)");
  });

  it("uses the singular for one day late and one day since the sync", () => {
    expect(lateText(1)).toBe("Règles en retard de 1 jour");
    expect(lateText(4)).toBe("Règles en retard de 4 jours");
    expect(staleText(1)).toBe("Dernière synchronisation il y a 1 jour");
    expect(staleText(3)).toBe("Dernière synchronisation il y a 3 jours");
  });
});

describe("load failures", () => {
  it("asks to turn Tailscale on when the server cannot be reached", () => {
    expect(LOAD_FAILURE_TEXT.unreachable).toEqual({
      title: "Serveur injoignable",
      advice: "Activez Tailscale, puis réessayez.",
    });
  });

  it("says something different for a missing file and for a server error", () => {
    expect(LOAD_FAILURE_TEXT.missing.title).toBe("Données introuvables");
    expect(LOAD_FAILURE_TEXT.server.title).toBe("Erreur du serveur");
    expect(LOAD_FAILURE_TEXT.missing.advice).not.toMatch(/Tailscale/);
    expect(LOAD_FAILURE_TEXT.server.advice).not.toMatch(/Tailscale/);
  });
});

describe("phase definitions", () => {
  it("has a one-line definition for every phase of the ring, the unknown one included", () => {
    expect(PHASE_DEFINITIONS).toEqual({
      menstrual: "Début du cycle, premier jour des règles.",
      follicular: "Le corps prépare l'ovulation.",
      fertile: "Jours où une grossesse est la plus probable.",
      luteal: "Après l'ovulation, jusqu'aux règles suivantes.",
      unknown: "Garmin ne donne pas de phase ici.",
    });
  });

  it("keeps each definition short enough for a small window", () => {
    for (const text of Object.values(PHASE_DEFINITIONS)) {
      expect(text.length).toBeGreaterThan(0);
      expect(text.length).toBeLessThanOrEqual(80);
    }
  });
});

describe("ring labels", () => {
  it("writes a range of dates within one month, across two months, and for a single day", () => {
    expect(formatRange("2026-03-12", "2026-03-18")).toBe("12 au 18 mars");
    expect(formatRange("2026-02-28", "2026-03-03")).toBe("28 février au 3 mars");
    expect(formatRange("2026-03-05", "2026-03-05")).toBe("5 mars");
    expect(formatRange("2026-03-01", "2026-03-05")).toMatch(/^1(er)? au 5 mars$/);
  });

  it("names the phases and the unknown one", () => {
    expect(ringPhaseLabel("fertile")).toBe("Fenêtre de fertilité");
    expect(ringPhaseLabel("unknown")).toBe("Phase inconnue");
    expect(ringPhaseLabel(null)).toBe("Phase inconnue");
  });

  it("describes the ring in words for a screen reader", () => {
    const d = buildDashboard(SNAPSHOT, "2026-02-12");
    if (d.kind !== "cycle") throw new Error("expected a cycle");
    expect(ringDescription(d)).toBe(
      "Jour 12 d'un cycle de 30 jours. Fenêtre de fertilité. Prochaines règles dans 19 jours (3 mars).",
    );
  });

  it("says when the period is late and when the cycle is only a prediction", () => {
    const d = buildDashboard(SNAPSHOT, "2026-04-05");
    if (d.kind !== "cycle") throw new Error("expected a cycle");
    expect(ringDescription(d)).toBe(
      "Jour 34 d'un cycle de 29 jours. Phase inconnue. Règles en retard de 4 jours. Début du cycle prévu par Garmin, non confirmé.",
    );
  });
});
