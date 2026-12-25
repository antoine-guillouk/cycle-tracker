// Decryption of the data file written by the sync (sync/app/envelope.py, docs/contract.md).
//
//   envelope = version (1 byte) | nonce (12 bytes) | ciphertext + GCM tag
//
// Uses the browser's WebCrypto only. Error messages never contain data or key material.

export const VERSION = 1;
export const KEY_BYTES = 32;
export const NONCE_BYTES = 12;
export const TAG_BYTES = 16;

export class EnvelopeError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "EnvelopeError";
  }
}

const BASE64URL = /^[A-Za-z0-9_-]+$/;

/** Decode the key text (unpadded base64url) and import it as a non-extractable AES-GCM key. */
export async function importKey(text: string): Promise<CryptoKey> {
  const trimmed = text.trim();
  if (!BASE64URL.test(trimmed)) throw new EnvelopeError("key is not valid base64url");
  const raw = Uint8Array.from(
    atob(trimmed.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(trimmed.length / 4) * 4, "=")),
    (char) => char.charCodeAt(0),
  );
  try {
    if (raw.length !== KEY_BYTES) throw new EnvelopeError(`key must be ${KEY_BYTES} bytes`);
    return await crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["decrypt"]);
  } finally {
    raw.fill(0);
  }
}

export async function unseal(key: CryptoKey, envelope: Uint8Array): Promise<Uint8Array> {
  if (envelope.length < 1 + NONCE_BYTES + TAG_BYTES) throw new EnvelopeError("envelope is too short");
  if (envelope[0] !== VERSION) throw new EnvelopeError("unsupported envelope version");
  const header = envelope.slice(0, 1);
  const nonce = envelope.slice(1, 1 + NONCE_BYTES);
  const body = envelope.slice(1 + NONCE_BYTES);
  try {
    const plain = await crypto.subtle.decrypt(
      { name: "AES-GCM", iv: nonce, additionalData: header },
      key,
      body,
    );
    return new Uint8Array(plain);
  } catch {
    throw new EnvelopeError("authentication failed: wrong key or altered data");
  }
}
