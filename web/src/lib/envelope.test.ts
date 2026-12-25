import { describe, expect, it } from "vitest";
import { EnvelopeError, NONCE_BYTES, VERSION, importKey, unseal } from "./envelope";

// Invented data and throwaway keys only.
const PLAINTEXT = new TextEncoder().encode('{"example":"invented data"}');

function randomKeyBytes(): Uint8Array<ArrayBuffer> {
  return crypto.getRandomValues(new Uint8Array(32));
}

function keyText(bytes: Uint8Array): string {
  return Buffer.from(bytes).toString("base64url");
}

// Mirror of sync/app/envelope.py seal(), only to build test inputs.
async function seal(
  keyBytes: Uint8Array<ArrayBuffer>,
  plaintext: Uint8Array<ArrayBuffer>,
): Promise<Uint8Array> {
  const key = await crypto.subtle.importKey("raw", keyBytes, "AES-GCM", false, ["encrypt"]);
  const header = new Uint8Array([VERSION]);
  const nonce = crypto.getRandomValues(new Uint8Array(NONCE_BYTES));
  const body = new Uint8Array(
    await crypto.subtle.encrypt({ name: "AES-GCM", iv: nonce, additionalData: header }, key, plaintext),
  );
  return Uint8Array.from([...header, ...nonce, ...body]);
}

async function rejection(promise: Promise<unknown>): Promise<EnvelopeError> {
  try {
    await promise;
  } catch (error) {
    expect(error).toBeInstanceOf(EnvelopeError);
    return error as EnvelopeError;
  }
  throw new Error("expected the promise to be rejected");
}

describe("envelope", () => {
  it("recovers sealed data with the same key", async () => {
    const bytes = randomKeyBytes();
    const plain = await unseal(await importKey(keyText(bytes)), await seal(bytes, PLAINTEXT));
    expect(plain).toEqual(PLAINTEXT);
  });

  it("imports the key as non-extractable", async () => {
    const key = await importKey(keyText(randomKeyBytes()));
    expect(key.extractable).toBe(false);
    await expect(crypto.subtle.exportKey("raw", key)).rejects.toThrow();
  });

  it("ignores whitespace around the pasted key", async () => {
    await expect(importKey(`  ${keyText(randomKeyBytes())}\n`)).resolves.toBeDefined();
  });

  it("rejects a key that is not base64url", async () => {
    const error = await rejection(importKey("not a key!"));
    expect(error.message).toMatch(/base64url/);
  });

  it("rejects a key of the wrong length", async () => {
    const error = await rejection(importKey(keyText(new Uint8Array(16))));
    expect(error.message).toMatch(/32 bytes/);
  });

  it("fails to unseal with another key", async () => {
    const envelope = await seal(randomKeyBytes(), PLAINTEXT);
    await rejection(unseal(await importKey(keyText(randomKeyBytes())), envelope));
  });

  it("detects a flipped bit in the ciphertext", async () => {
    const bytes = randomKeyBytes();
    const envelope = await seal(bytes, PLAINTEXT);
    envelope[envelope.length - 1]! ^= 1;
    await rejection(unseal(await importKey(keyText(bytes)), envelope));
  });

  it("rejects a changed version byte", async () => {
    const bytes = randomKeyBytes();
    const envelope = await seal(bytes, PLAINTEXT);
    envelope[0] = 2;
    const error = await rejection(unseal(await importKey(keyText(bytes)), envelope));
    expect(error.message).toMatch(/version/);
  });

  it("rejects a truncated envelope", async () => {
    const bytes = randomKeyBytes();
    const error = await rejection(
      unseal(await importKey(keyText(bytes)), (await seal(bytes, PLAINTEXT)).slice(0, 10)),
    );
    expect(error.message).toMatch(/short/);
  });

  it("keeps the key and the data out of error messages", async () => {
    const bytes = randomKeyBytes();
    const envelope = await seal(bytes, PLAINTEXT);
    const error = await rejection(unseal(await importKey(keyText(randomKeyBytes())), envelope));
    expect(error.message).not.toContain(keyText(bytes));
    expect(error.message).not.toContain("invented data");
  });
});
