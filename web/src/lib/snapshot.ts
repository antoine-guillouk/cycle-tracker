// The decrypted payload: cycle facts shipped by the sync (sync/app/snapshot.py, docs/contract.md).
// Parsing is strict. Error messages name a field, never a value.

import type { Cycle } from "./cycle";
import { toEpochDay } from "./dates";

export const SCHEMA_VERSION = 1;

export interface Snapshot {
  /** UTC instant of the sync, `YYYY-MM-DDTHH:MM:SSZ`. */
  syncedAt: string;
  /** Oldest first. */
  cycles: Cycle[];
}

export class SnapshotError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SnapshotError";
  }
}

const SYNCED_AT = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/;

type Fields = Record<string, unknown>;

function isRecord(value: unknown): value is Fields {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function integer(fields: Fields, name: string, where: string, min: number): number {
  const value = fields[name];
  if (typeof value !== "number" || !Number.isInteger(value) || value < min) {
    throw new SnapshotError(`${where}${name} is invalid`);
  }
  return value;
}

function parseCycle(raw: unknown, index: number): Cycle {
  const where = `cycles[${index}].`;
  if (!isRecord(raw)) throw new SnapshotError(`cycles[${index}] is invalid`);
  const start = raw.start;
  try {
    if (typeof start !== "string") throw new RangeError();
    toEpochDay(start);
  } catch {
    throw new SnapshotError(`${where}start is invalid`);
  }
  if (typeof raw.predicted !== "boolean") throw new SnapshotError(`${where}predicted is invalid`);
  const fertileStart = raw.fertile_start === null ? null : integer(raw, "fertile_start", where, 0);
  return {
    start: start as string,
    length: integer(raw, "length", where, 1),
    periodLength: integer(raw, "period_length", where, 1),
    fertileStart,
    fertileLength: integer(raw, "fertile_length", where, 0),
    predicted: raw.predicted,
  };
}

export function parseSnapshot(bytes: Uint8Array): Snapshot {
  let raw: unknown;
  try {
    raw = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  } catch {
    throw new SnapshotError("payload is not valid JSON");
  }
  if (!isRecord(raw)) throw new SnapshotError("payload is not an object");
  if (raw.schema !== SCHEMA_VERSION) throw new SnapshotError("unsupported payload schema");
  const syncedAt = raw.synced_at;
  if (typeof syncedAt !== "string" || !SYNCED_AT.test(syncedAt) || Number.isNaN(Date.parse(syncedAt))) {
    throw new SnapshotError("synced_at is invalid");
  }
  if (!Array.isArray(raw.cycles)) throw new SnapshotError("cycles is invalid");
  const cycles = raw.cycles.map(parseCycle).sort((a, b) => (a.start < b.start ? -1 : 1));
  return { syncedAt, cycles };
}
