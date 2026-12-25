// Fetching the encrypted file, and telling apart the ways it can fail. The caller passes `fetch`,
// so this is tested without a network.

/**
 * Why the file could not be loaded: no answer at all (the server is off, or the private network
 * is), an answer that the file does not exist yet, or any other error answer.
 */
export type LoadFailure = "unreachable" | "missing" | "server";

export type LoadResult = { ok: true; bytes: Uint8Array } | { ok: false; failure: LoadFailure };

/** A server that cannot be reached often fails slowly; give up after this long. */
export const LOAD_TIMEOUT_MS = 10_000;

export async function fetchEnvelope(
  fetcher: typeof fetch,
  url: string,
  timeoutMs: number = LOAD_TIMEOUT_MS,
): Promise<LoadResult> {
  try {
    const response = await fetcher(url, { cache: "no-store", signal: AbortSignal.timeout(timeoutMs) });
    if (response.status === 404) return { ok: false, failure: "missing" };
    if (!response.ok) return { ok: false, failure: "server" };
    return { ok: true, bytes: new Uint8Array(await response.arrayBuffer()) };
  } catch {
    // No answer, a timeout, or a connection lost while reading the body.
    return { ok: false, failure: "unreachable" };
  }
}
