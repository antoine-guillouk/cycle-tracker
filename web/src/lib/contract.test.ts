import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { buildDashboard } from "./dashboard";
import { EnvelopeError, importKey, unseal } from "./envelope";
import { parseSnapshot } from "./snapshot";

// Cross-language check: the fixture is written by sync/scripts/make_fixture.py (Python) and read
// here with WebCrypto. Invented data and a fake key; see docs/contract.md.
const fixture = (name: string) =>
  new Uint8Array(readFileSync(new URL(`../../../contract/fixtures/${name}`, import.meta.url)));

const ENVELOPE = fixture("demo.bin");
const PLAIN = fixture("demo.plain.json");
const KEY_TEXT = new TextDecoder().decode(fixture("demo.key.txt"));

describe("contract with the Python sync", () => {
  it("decrypts the Python envelope to the expected bytes", async () => {
    const plain = await unseal(await importKey(KEY_TEXT), ENVELOPE);
    expect(plain).toEqual(PLAIN);
  });

  it("parses the decrypted payload into cycle facts", async () => {
    const snapshot = parseSnapshot(await unseal(await importKey(KEY_TEXT), ENVELOPE));
    expect(snapshot.syncedAt).toBe("2026-03-05T07:30:00Z");
    expect(snapshot.cycles.map((c) => [c.start, c.predicted])).toEqual([
      ["2026-01-04", false],
      ["2026-02-01", false],
      ["2026-03-03", true],
    ]);
  });

  it("derives the dashboard from the fixture", async () => {
    const snapshot = parseSnapshot(await unseal(await importKey(KEY_TEXT), ENVELOPE));
    expect(buildDashboard(snapshot, "2026-02-12")).toMatchObject({
      kind: "cycle",
      cycleDay: 12,
      phase: "fertile",
      nextPeriod: { date: "2026-03-03", inDays: 19 },
    });
  });

  it("refuses the fixture with a different key", async () => {
    const other = await importKey(Buffer.alloc(32, 7).toString("base64url"));
    await expect(unseal(other, ENVELOPE)).rejects.toBeInstanceOf(EnvelopeError);
  });

  it("refuses the fixture when a bit is flipped", async () => {
    const altered = ENVELOPE.slice();
    altered[20]! ^= 1;
    await expect(unseal(await importKey(KEY_TEXT), altered)).rejects.toBeInstanceOf(EnvelopeError);
  });

  it("refuses an envelope version it does not know", async () => {
    const future = ENVELOPE.slice();
    future[0] = 2;
    await expect(unseal(await importKey(KEY_TEXT), future)).rejects.toThrow(/version/);
  });
});
