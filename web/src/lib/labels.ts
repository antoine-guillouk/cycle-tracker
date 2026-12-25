// User-facing French text for the dashboard. Pure, so it is tested without a browser.

import type { Phase } from "./cycle";
import { type IsoDate, toEpochDay } from "./dates";
import type { CycleDashboard } from "./dashboard";
import type { LoadFailure } from "./load";
import type { RingPhase } from "./ring";

export const PHASE_LABELS: Record<Phase, string> = {
  menstrual: "Règles",
  follicular: "Phase folliculaire",
  fertile: "Fenêtre de fertilité",
  luteal: "Phase lutéale",
};

export const UNKNOWN_PHASE = "Phase inconnue";

export const PREDICTED_TEXT = "Début du cycle prévu par Garmin, non confirmé";

/** One line per ring phase, shown in the small window opened by the "?" in the legend. */
export const PHASE_DEFINITIONS: Record<RingPhase, string> = {
  menstrual: "Début du cycle, premier jour des règles.",
  follicular: "Le corps prépare l'ovulation.",
  fertile: "Jours où une grossesse est la plus probable.",
  luteal: "Après l'ovulation, jusqu'aux règles suivantes.",
  unknown: "Garmin ne donne pas de phase ici.",
};

/**
 * What to say when the encrypted file could not be loaded, and what to do about it. An unreachable
 * server almost always means the private network is off on this device.
 */
export const LOAD_FAILURE_TEXT: Record<LoadFailure, { title: string; advice: string }> = {
  unreachable: { title: "Serveur injoignable", advice: "Activez Tailscale, puis réessayez." },
  missing: {
    title: "Données introuvables",
    advice: "La synchronisation n'a pas encore déposé de fichier.",
  },
  server: { title: "Erreur du serveur", advice: "Réessayez dans un instant." },
};

export function ringPhaseLabel(phase: RingPhase | null): string {
  return phase === null || phase === "unknown" ? UNKNOWN_PHASE : PHASE_LABELS[phase];
}

const DAY_AND_MONTH = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", timeZone: "UTC" });

export function formatDate(date: IsoDate): string {
  return DAY_AND_MONTH.format(new Date(toEpochDay(date) * 86_400_000));
}

/** "12 au 18 mars", "28 février au 3 mars", or a single date. */
export function formatRange(first: IsoDate, last: IsoDate): string {
  if (first === last) return formatDate(first);
  const firstText = formatDate(first);
  const lastText = formatDate(last);
  const monthOf = (text: string): string => text.slice(text.indexOf(" ") + 1);
  if (monthOf(firstText) !== monthOf(lastText)) return `${firstText} au ${lastText}`;
  return `${firstText.slice(0, firstText.indexOf(" "))} au ${lastText}`;
}

function plural(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`;
}

export function nextPeriodText(inDays: number, date: IsoDate): string {
  if (inDays === 0) return "Prochaines règles prévues aujourd'hui";
  if (inDays === 1) return `Prochaines règles prévues demain (${formatDate(date)})`;
  return `Prochaines règles dans ${inDays} jours (${formatDate(date)})`;
}

export function lateText(days: number): string {
  return `Règles en retard de ${plural(days, "jour", "jours")}`;
}

export function staleText(daysAgo: number): string {
  return `Dernière synchronisation il y a ${plural(daysAgo, "jour", "jours")}`;
}

/** The number of days of a phase, as shown in the legend. */
export function daysText(days: number): string {
  return plural(days, "jour", "jours");
}

/** The whole ring in words, for screen readers: the ring itself is a picture. */
export function ringDescription(d: CycleDashboard): string {
  const parts = [
    `Jour ${d.cycleDay} d'un cycle de ${daysText(d.ring.length)}`,
    ringPhaseLabel(d.phase),
  ];
  if (d.lateByDays > 0) parts.push(lateText(d.lateByDays));
  else if (d.nextPeriod) parts.push(nextPeriodText(d.nextPeriod.inDays, d.nextPeriod.date));
  if (d.cyclePredicted) parts.push(PREDICTED_TEXT);
  return `${parts.join(". ")}.`;
}
