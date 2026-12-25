// Development-only override of "today", to look at every state of the dashboard with the
// fixture. The caller must only use it when `import.meta.env.DEV` is true, so that the
// production bundle neither contains this code nor honours the URL parameter.

import { type IsoDate, toEpochDay } from "./dates";

/** The date asked for with `?today=YYYY-MM-DD`, or null when absent or not a real date. */
export function todayOverride(search: string): IsoDate | null {
  const asked = new URLSearchParams(search).get("today");
  if (asked === null) return null;
  try {
    toEpochDay(asked);
    return asked;
  } catch {
    return null;
  }
}
