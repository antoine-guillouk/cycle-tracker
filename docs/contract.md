# Data contract between the sync and the web app

The sync (Python, `sync/`) writes one encrypted file. The web app (TypeScript, `web/`) reads it. This
page is the single source of truth for both sides. Why it is built this way: ADRs
[0005](adr/0005-python-sync-and-typescript-domain-logic.md),
[0009](adr/0009-v1-is-local-only-on-the-macbook.md) and, for V2,
[0010](adr/0010-serve-v2-from-a-home-pi-that-holds-only-ciphertext.md).

## Envelope (the file on disk)

```
byte 0        version, currently 1
bytes 1-12    nonce, 12 random bytes, fresh for every file
bytes 13-end  AES-256-GCM ciphertext followed by its 16-byte tag
```

- Key: 32 random bytes. Moved to the browser as unpadded base64url.
- The version byte is passed to GCM as additional authenticated data, so it cannot be altered.
- WebCrypto's `AES-GCM` takes the ciphertext and tag as one buffer, which is exactly the layout above.
- The file is not padded to a fixed size: only the owner's devices can fetch it, so nobody else sees
  its size or when it changes
  ([ADR 0010](adr/0010-serve-v2-from-a-home-pi-that-holds-only-ciphertext.md)). Revisit if anyone
  else could ever fetch it.

## Transport

The web app fetches the envelope from `/data.bin`, on the origin that served the page. It knows only
that URL, so what answers it can change without touching the app.

- **On the MacBook (development, V1):** the local Vite server answers from the file named by
  `CYCLE_DATA_FILE` (default: the fixture).
- **On the Pi (V2):** after writing the local file, the sync pushes a copy to the Pi, which serves it
  at `/data.bin`. The copy is uploaded under a temporary name and then renamed, so the app never reads
  a half-written file. The Pi holds the envelope only: never the key, never the Garmin tokens.

Whatever serves `/data.bin` sends it with `Cache-Control: no-store`.

A push can fail on its own. The local file is still written, the sync still succeeds, and the next
successful sync pushes again. Until then the Pi serves an older envelope, which is still correct: the
app derives the day from its facts and shows how old they are.

## Payload (the decrypted JSON, UTF-8)

```json
{
  "schema": 1,
  "synced_at": "2026-03-05T07:30:00Z",
  "cycles": [
    {
      "start": "2026-01-04",
      "length": 28,
      "period_length": 5,
      "fertile_start": 10,
      "fertile_length": 7,
      "predicted": false
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `schema` | Payload version. The app refuses a version it does not know. |
| `synced_at` | UTC time of the sync. Drives the "last synced N days ago" banner. |
| `cycles` | Oldest first. |
| `start` | First day of the period (cycle day 1), `YYYY-MM-DD`. |
| `length` | Real length if the next cycle is known, Garmin's predicted length otherwise. |
| `period_length` | Days of period. |
| `fertile_start` | Cycle day where the fertile window opens, or `null` if Garmin gives none. |
| `fertile_length` | Days of fertile window, `0` if none. |
| `predicted` | `true` while the cycle start is a Garmin prediction, not confirmed. |

The app derives the cycle day, phase and next period from these facts. It never needs the sync to have
run today.

## Rules

- Both sides are tested against the same fixture in `contract/fixtures/`, built from invented data.
- Changing the envelope or the payload means bumping its version and updating this page first.
- Nothing in an error message or log may contain the key or decrypted values.
