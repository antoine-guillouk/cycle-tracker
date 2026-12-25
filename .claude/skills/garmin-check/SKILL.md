---
name: garmin-check
description: Check the cycle model (sync/app/cycle.py and web/src/lib/cycle.ts) against the real Garmin responses saved locally, without exposing any value. Use after changing the model or the Garmin client, or when the user types /garmin-check.
allowed-tools: Bash(uv run python -m scripts.check_model), Bash(PATH=/opt/homebrew/bin:$PATH npm run check:garmin), Read(sync/.local/garmin_schema.json)
---

# Check the model against real Garmin data

Two checks read the dump in `sync/.local/` and print only ok / FAIL / error lines, never a value. That
makes their output safe to read here.

- `scripts.check_model` (Python): the dump's format and calendar, `cycles_from_garmin`, the history.
- `npm run check:garmin` (TypeScript): the phase logic of `web/src/lib/cycle.ts` against Garmin's own
  `currentPhase`, phase length and cycle day.

1. Run both:
   - from `sync/`: `uv run python -m scripts.check_model`
   - from `web/`: `PATH=/opt/homebrew/bin:$PATH npm run check:garmin`
2. Explain the output line by line:
   - `ok` or a check mark: the assumption holds on real data.
   - `FAIL` or a cross: the model disagrees with Garmin. Say which assumption broke and look in
     `sync/app/cycle.py` (Python checks) or `web/src/lib/cycle.ts` (phase checks) for the cause.
   - `info`: a measured fact, such as which convention `daysUntilNextPhase` uses.
   - `error (Name)`: the check crashed; only the exception type is shown. `DumpNotFound...` means the
     dump is missing.
3. If it stops because the dump is missing or stale, do not look for it and never open it. Tell the
   user to refresh it themselves in a separate terminal, from `sync/`:
   `uv run python -m scripts.garmin_spike` (needs the Garmin password and an MFA code).
   Do not run it and do not retry.
4. If a check fails and you need the response structure, read `sync/.local/garmin_schema.json`
   (keys and types only).

Never open `garmin_dump.json` or anything in `sync/.local/garmin_tokens/`.
