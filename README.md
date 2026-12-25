# Cycle Tracker

A self-hosted web app that shows a menstrual cycle from the data of a Garmin watch: the cycle day, the
current phase and the next period, on a ring. Use it for your own cycle, or for the cycle of someone
who agreed to share it with you.

Beyond Garmin itself, there is no account, no cloud service and no analytics: your Mac reads Garmin
Connect and encrypts the result, and your browser decrypts it.

<p align="center">
  <img src="docs/screenshot.png" width="360" alt="The app with invented data: a ring showing cycle day 10, follicular phase, the next period and the dates of each phase">
</p>

*Screenshot with invented data. The interface is in French.*

## Before you use it

- **Consent.** If the cycle is not yours, only use it with the informed agreement of the person it
  belongs to. They log in to their own Garmin account, and they can withdraw their agreement at any
  time.
- **Not a medical device.** Phases, fertile windows and next periods are estimates. Do not use them for
  contraception, conception or any medical decision.
- **Unofficial.** Not affiliated with or endorsed by Garmin. It reads Garmin Connect through the
  unofficial `garminconnect` library, which can stop working at any time.

## Status

- **On a Mac (V1): works.** A daily sync and a local web app, on the same Mac.
- **On a phone, from a Raspberry Pi (V2): written, not yet run on real hardware.** The Mac pushes the
  encrypted file to a Pi that only your own devices reach, over Tailscale. The steps are in
  [docs/pi-setup.md](docs/pi-setup.md); expect to correct them as you go.

The interface is in French.

## How it works

```mermaid
flowchart LR
    garmin[Garmin Connect]
    subgraph mac[Your Mac]
        sync["sync/ (Python)"]
        keychain[("macOS Keychain<br>tokens + key")]
        file[("encrypted file")]
    end
    web["web/ (Svelte, your browser)<br>decrypts, derives day and phase"]

    garmin -->|daily, read-only| sync
    keychain --> sync
    sync --> file
    file --> web
```

- The sync ships facts (cycle starts, lengths, fertile window), and the browser works out the day and
  the phase. A missed sync makes the data older, and the app says so after two days.
- The file is encrypted with AES-256-GCM. The two sides only share a format, described in
  [docs/contract.md](docs/contract.md).
- The web app has no runtime dependencies and uses the browser's own WebCrypto.

## Try it with invented data

No Garmin account needed, only [Node](https://nodejs.org/):

```
cd web
npm install
npm run build && npm run preview     # open http://localhost:4173
```

Paste the key from `contract/fixtures/demo.key.txt` when asked. It is a fake key for invented data.

The invented cycles are from early 2026, so the page shows old data. To see another day, run
`npm run dev` and open `http://localhost:5173/?today=2026-02-10`.

## Use it with real data

You need a Mac (the secrets live in its Keychain), Python 3.12+, [uv](https://docs.astral.sh/uv/),
Node, and a Garmin account with cycle tracking on. The commands of steps 1, 2 and 4 run from `sync/`.

**1. Log in to Garmin, once.** In a real terminal, by the holder of the Garmin account: it asks for the
Garmin password (never stored) and an MFA code. If Garmin refuses, wait before trying again: repeated
attempts make its temporary block worse.

```
uv sync
uv run python -m scripts.garmin_spike
```

**2. Set up the secrets and run the first sync.**

```
uv run python -m scripts.cycle_sync import-tokens   # tokens -> Keychain
uv run python -m scripts.cycle_sync init-key        # create the data key in the Keychain
uv run python -m scripts.cycle_sync run             # expect "synced: True"
```

Then delete `sync/.local/`: it holds the session tokens and the full Garmin responses in plain text.

**3. Open the app.**

```
uv run python -m scripts.cycle_sync show-key        # from sync/, in a terminal: prints the key
npm run preview:real                                # from web/, after npm install: http://localhost:4173
```

Paste the key into the page when asked; it stays on this device. Pause any clipboard-history app
before copying it, then copy something else and clear the terminal (Cmd-K), so that no copy of the
key is left behind.

**4. Sync every day** at 08:00, and at login to catch up:

```
uv run python -m scripts.install_launchd            # writes the plist, prints the launchctl commands
```

The first time the job reads the Keychain, macOS asks for permission: choose "Always Allow". The job
writes to `~/Library/Logs/cycle-tracker/sync.log`.

### When the sync fails

| Exit code | Meaning | What to do |
|---|---|---|
| 1 | Other failure | Look at the log; the next daily run may work |
| 2 | Setup missing | Redo step 2 |
| 3 | Garmin refused the session | The account holder logs in again (step 1), then `import-tokens` |
| 4 | Garmin is limiting requests | Wait for the next daily run; do not run it again by hand |

The job never logs in and never retries by itself.

## Privacy

- Garmin access is read-only, and the password is never stored.
- The session tokens and the encryption key live in the macOS Keychain. Treat both as secrets.
- The data file is always encrypted and stays outside the repo, in
  `~/Library/Application Support/cycle-tracker/`.
- The one exception is the login script of step 1, which writes plain text in `sync/.local/`. That
  folder is git-ignored. Never commit or share it.
- The tests and the sample data in `contract/fixtures/` are invented.

## Development

```
sync/       Python: reads Garmin, encrypts, writes and pushes the file
web/        Svelte 5 + TypeScript: decrypts, derives the cycle, draws the ring
contract/   invented, encrypted sample tested by both sides
deploy/     Caddy configuration for the Pi
docs/       data contract, Pi setup, architecture decisions (docs/adr/)
```

```
(cd sync && uv run pytest && uv run ruff check . && uv run ruff format --check .)
(cd web && npm test && npm run check)
```

The reasons behind each choice are in [docs/adr/](docs/adr/), and the conventions in
[CLAUDE.md](CLAUDE.md), which also instructs Claude Code when it works on this repo.

## License

[MIT](LICENSE)
