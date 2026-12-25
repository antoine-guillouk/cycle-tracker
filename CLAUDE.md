# Cycle Tracker

Web app that tracks a menstrual cycle from the data of a Garmin watch. It is self-hosted: each
install has one viewer, its owner, on their own Mac. The data belongs to the holder of the Garmin account,
who is either the owner or someone who agreed to share it with them. Not a hosted product.

**Stage:** V1 works; V2 (ADRs 0010 to 0012) is written but not yet run. V1 runs only on the owner's MacBook (ADR 0009): a Python
sync writes an encrypted file, a local web app decrypts and shows it. There is no hosting and no phone
interface: ADRs 0003, 0004 and 0008 were rejected for lack of a second viewer, and 0002 is superseded
by 0009. Reopen that only if a second device or viewer becomes a real need. Every structural choice is an ADR in `docs/adr/` (use `/adr`); read the index first.

## Architecture in brief

```
Garmin ──daily, read-only──► sync/ (Python, laptop) ──encrypted file──► web/ (Svelte + TS, localhost)
                              tokens + key in macOS Keychain             decrypts, derives day/phase
```

- The sync ships **facts** (cycle starts, lengths, fertile window, predicted flag), not a view. The
  browser derives cycle day, phase and next period, so a skipped sync leaves data older, never wrong.
- The sync and the web app only meet through `docs/contract.md` (envelope format and payload schema),
  tested on both sides against `contract/fixtures/`.

## Health data rules (non-negotiable)

This repo handles intimate health data, live Garmin session tokens and the key that encrypts the data.

- Never read, print, log, copy or commit: `.local/`, `garmin_tokens*`, `*_dump.json`, `.env`, `.env.*`
  (`.env.example` is fine). A hook and permission rules enforce this; do not look for ways around them.
- To learn the shape of Garmin responses, read `sync/.local/garmin_schema.json` (keys and types only,
  no values). Never open the dump.
- Scripts, logs, error messages and test output print types or booleans, never values. Follow the
  `check()` / `info()` pattern in `sync/scripts/check_model.py`, which prints exception types only.
- Tests use invented data, never values copied from a real response.
- Do not send health data to any third-party service (analytics, error trackers, hosted LLMs, etc.).
- Garmin access is read-only. Only `sync/app/garmin_client.py` may import `garminconnect`; its write
  methods (journal, calendar, settings) are deliberately not exposed.
- Never retry a Garmin login automatically: repeated attempts make Garmin's temporary block (HTTP 429)
  worse. Never run `scripts.garmin_spike`; it needs the account owner, a password and an MFA code in a
  real terminal.
- Passwords are never stored. Only session tokens are, and they are secrets.
- The encryption key is a secret like the tokens: never print, log, commit or paste it anywhere, and
  never put it in an error message. The only key allowed in the repo is the fake test key in
  `contract/fixtures/`, which protects invented data. The real key lives in the macOS Keychain and,
  in the browser, as a non-extractable key.
- The real data file is always encrypted and lives outside the repo, in
  `~/Library/Application Support/cycle-tracker/`. Plaintext cycle data only exists in memory.
- Never run `scripts.cycle_sync show-key` or `import-tokens` (permission rules and the hook block them):
  they reveal the key or move the tokens, for the account owner in a terminal. `show-key` is the one
  command allowed to print a secret, and it refuses anything but a terminal. The sync job never logs
  in and never retries.
- The Keychain holds two secrets under the service `cycle-tracker`: `garmin-tokens` and `data-key`.
- The machine that serves the app serves the code that uses the key, so only the owner may change what
  it serves (ADR 0010). Never read `~/.ssh/`, never run `ssh`, `sftp`, `scp` or `rsync`, and never
  set `CYCLE_PUSH_TARGET` or pass `--push-target`: connecting to the Pi, deploying the app and
  pushing the file are the owner's, in a terminal. Permission rules and the hook refuse these where a
  command starts; a program that starts them indirectly is not caught, so the rule stands on its own.
  The push tests are the exception: they start `sftp` against a throwaway server on this machine.

## Layout

```
sync/            Python 3.12, managed with uv
  app/           cycle.py (Cycle facts, built from Garmin's calendar), snapshot.py (payload),
                 envelope.py (encryption),
                 job.py (the daily sync, over small protocols), datafile.py (private atomic write),
                 secret_store.py (Keychain adapter), garmin_client.py (the only Garmin adapter),
                 sftp_publisher.py (the only module that starts sftp: pushes the encrypted file
                 to the machine that serves the app)
  scripts/       run by a human or launchd: cycle_sync (import-tokens, init-key, run, show-key),
                 install_launchd, garmin_spike (login and dump), check_model (verify),
                 make_fixture (regenerate the contract fixture)
  launchd/       plist template for the daily job
  tests/         pytest
  .local/        git-ignored: tokens, full dump, schema. Off limits except garmin_schema.json
web/             Svelte 5 + TypeScript static app (Vite, vitest)
  src/lib/       pure modules, tested: dates, cycle (the cycle logic), envelope (WebCrypto),
                 snapshot (payload parsing), dashboard (what to show), ring (phase arcs, dates and
                 marker geometry of the cycle ring), labels (French text), load (fetching the
                 encrypted file, and why it failed), refresh (whether to load again when the app
                 comes back to the foreground), csp (the policy, shared with the test of deploy/),
                 today (dev-only date override); keystore.ts is the thin IndexedDB adapter for
                 the key
  src/App.svelte the screens (key, loading, error, empty) around the dashboard
  src/CycleView.svelte the cycle ring, its centre text and the legend; renders only
  public/        the web manifest and the Home Screen icons, neutral on purpose (name "Orbite", a
                 plain grey ring); the icons are drawn by scripts/make_icons.mjs
contract/        fixtures/: invented, encrypted sample used by both test suites
deploy/          Caddy configuration for V2: app.caddy (headers, /data.bin, caching), Caddyfile
                 (the Pi), Caddyfile.mac (the rehearsal on the Mac). No host name in it
docs/adr/        architecture decision records
docs/contract.md data contract between sync and web
docs/pi-setup.md what the owner does by hand for V2: Tailscale, the Mac rehearsal, the Pi and its
                 hardening, the push key, deploying the app. Not run yet; placeholders, no real name
.claude/         shared Claude Code settings, hooks and skills
```

The cycle logic (day number, phases, next period) lives only in `web/src/lib/cycle.ts` (ADR 0005);
`sync/app/cycle.py` just holds the `Cycle` facts and `cycles_from_garmin`. Both are checked against
the real Garmin dump: `scripts.check_model` (Python side) and `npm run check:garmin` (phase logic).

## Commands

Run from `sync/` (Python 3.12+, managed with `uv`):

```
uv sync                                # install dependencies
uv run pytest                          # tests
uv run ruff check . && uv run ruff format --check .
uv run python -m scripts.check_model   # check the model against the local dump (booleans only)
uv run python -m scripts.make_fixture  # regenerate contract/fixtures (invented data)
uv run python -m scripts.cycle_sync run  # the daily job: Garmin -> encrypted file (booleans only)
uv run python -m scripts.install_launchd # write the launchd plist and print the launchctl commands
```

`run` exits 0 synced, 1 other failure, 2 setup missing (no key or tokens), 3 Garmin refused the session
(log in again with the spike, then `import-tokens`), 4 rate limited. launchd keeps its output in
`~/Library/Logs/cycle-tracker/sync.log`.

When the environment variable `CYCLE_PUSH_TARGET` names a host alias of the ssh configuration, `run`
also pushes the encrypted file there after a successful sync, and prints `pushed: True` or
`pushed: False (ErrorType)`. A failed push still exits 0: the local file is written and the next
successful sync pushes again. `install_launchd --push-target ALIAS` sets the variable for the daily
job. The push tests start a throwaway `sshd` on this machine only, with keys made for the test.

Run from `web/` (Node is in `/opt/homebrew/bin`, which a non-interactive shell may not have on its
PATH: `export PATH=/opt/homebrew/bin:$PATH`):

```
npm install
npm test                               # vitest, includes the contract test against the Python fixture
npm run check                          # svelte-check, TypeScript strict
npm run check:garmin                   # phase logic vs the real Garmin dump (ok/FAIL only, no values)
npm run build && npm run preview       # http://localhost:4173, serves the invented fixture
npm run preview:real                   # same, serving the real file the sync wrote
npm run icons                          # redraw the Home Screen icons in public/ (no dependency)
```

`npm run dev` (http://localhost:5173) also accepts `?today=YYYY-MM-DD` to look at any state of the
dashboard with the invented fixture. The override exists only in the dev server, never in the build.

The ring's four phase colours were validated with the dataviz validator in light and dark mode
(`web/src/app.css`); re-run it if you change them. Status colours are for status, never for phases.

`/data.bin` is the file named by `CYCLE_DATA_FILE` (default: the invented fixture; `preview:real` points
it at the real file). The fixture key to
paste into the app is in `contract/fixtures/demo.key.txt` (fake, protects invented data only).
`svelte-check` does not support TypeScript 7 yet, so `typescript` stays on `~6`.

## Conventions

- Fully type-hinted Python, ruff with line length 100. TypeScript is strict; logic lives in pure
  modules under `web/src/lib/`, components only render.
- The web app has no runtime dependencies and no crypto library (WebCrypto only), and its built page
  carries a strict CSP. Do not add a dependency, font, CDN or analytics script without an ADR.
- Keep pure domain logic (no network, no storage) separate from adapters, as `cycle.py`, `snapshot.py`,
  `envelope.py` and `garmin_client.py` do. Domain functions take plain data and are tested without mocks.
- Test names are sentences describing a behaviour (see `tests/test_cycle.py`).
- Cycle days are numbered from 1; day 1 is the first day of the period.
- Changing the envelope or the payload means updating `docs/contract.md` and the fixture first, and
  bumping the version.
- New code, comments, docs and commit messages are in English. User-facing UI text is in French.
  The spike's existing French comments stay until that code is touched.

## What the spike taught us about Garmin

- A calendar request is limited to 90 days inclusive (`MAX_CALENDAR_DAYS`).
- `cycleSummaries` does not give a cycle length: it is the gap to the next cycle's start, and the
  predicted length for the latest cycle.
- `currentPhase` is numbered 1 to 4 in cycle order: menstrual, follicular, fertile, luteal (the
  `Phase` type of `web/src/lib/cycle.ts`).
- Garmin predicts future cycles (`predictedCycle`); confirmed and predicted cycles must stay distinguishable.
- If no refresh token is issued, the session cannot be renewed without the password. The library
  silently ignores token-write failures, hence `GarminReader.tokens_saved`.

## Workflow

- Plan before any non-trivial change. Use `/grill-me` to stress-test a plan or design (one question at a
  time, until every branch is resolved) before deciding; record structural decisions with `/adr`.
- Run `/privacy-review` before committing anything that touches data flow, storage, logging or network.
- `/garmin-check` verifies the model against real data without exposing values.
- One logical change per commit. Run tests and ruff before committing.
