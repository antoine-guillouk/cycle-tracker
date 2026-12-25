import { describe, expect, it } from "vitest";
import { fetchEnvelope } from "./load";

const DATA_URL = "/data.bin";

const answering =
  (status: number): typeof fetch =>
  async () =>
    new Response(status === 200 ? new Uint8Array([1, 2, 3]) : null, { status });

/** Never answers; fails only when the request is aborted, as a real `fetch` does. */
const silent: typeof fetch = (_url, init) =>
  new Promise((_resolve, reject) => {
    init?.signal?.addEventListener("abort", () => reject(init.signal?.reason));
  });

describe("loading the encrypted file", () => {
  it("returns the bytes of a successful answer", async () => {
    expect(await fetchEnvelope(answering(200), DATA_URL)).toEqual({
      ok: true,
      bytes: new Uint8Array([1, 2, 3]),
    });
  });

  it("asks for the file without using a cached copy", async () => {
    const asked: [RequestInfo | URL, RequestInit | undefined][] = [];
    const recording: typeof fetch = async (url, init) => {
      asked.push([url, init]);
      return new Response(new Uint8Array(), { status: 200 });
    };
    await fetchEnvelope(recording, DATA_URL);
    expect(asked[0]?.[0]).toBe(DATA_URL);
    expect(asked[0]?.[1]?.cache).toBe("no-store");
  });

  it("calls the server unreachable when the request fails outright", async () => {
    const failing: typeof fetch = async () => {
      throw new TypeError("Load failed");
    };
    expect(await fetchEnvelope(failing, DATA_URL)).toEqual({ ok: false, failure: "unreachable" });
  });

  it("calls the server unreachable when it does not answer in time", async () => {
    expect(await fetchEnvelope(silent, DATA_URL, 5)).toEqual({ ok: false, failure: "unreachable" });
  });

  it("calls the server unreachable when the answer breaks off before the end", async () => {
    const breaking: typeof fetch = async () =>
      ({
        ok: true,
        status: 200,
        arrayBuffer: async () => {
          throw new TypeError("network error");
        },
      }) as unknown as Response;
    expect(await fetchEnvelope(breaking, DATA_URL)).toEqual({ ok: false, failure: "unreachable" });
  });

  it("calls the file missing when the server answers 404", async () => {
    expect(await fetchEnvelope(answering(404), DATA_URL)).toEqual({ ok: false, failure: "missing" });
  });

  it("reports any other error answer as a server error", async () => {
    expect(await fetchEnvelope(answering(500), DATA_URL)).toEqual({ ok: false, failure: "server" });
    expect(await fetchEnvelope(answering(403), DATA_URL)).toEqual({ ok: false, failure: "server" });
  });
});
