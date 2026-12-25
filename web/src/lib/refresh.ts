// An app installed on the Home Screen is not reloaded when it is opened again: it comes back as it
// was left. This decides whether what is on screen needs loading again. Pure.

import type { IsoDate } from "./dates";

/** What is on screen: the step, and for a dashboard the day it was built for. */
export interface Shown {
  step: string;
  shownOn?: IsoDate;
}

/**
 * True when a failed load is on screen (the network may be back), or when the dashboard was built
 * for another day than today. Anything else is left alone: a key form, or an error that loading
 * again would not fix.
 */
export function shouldReload(shown: Shown, today: IsoDate): boolean {
  if (shown.step === "load-failed") return true;
  return shown.step === "ready" && shown.shownOn !== today;
}
