# 0007. Run the sync on the laptop with Keychain tokens and a daily schedule

- **Status:** Accepted
- **Date:** 2026-10-01

## Context

Because the sync must run off-GCP (0002), a device we control has to run it. Data only needs to be
fresh daily. Garmin session tokens are the most sensitive secret in the system, and an expired session
needs a human to log in again with MFA, which must never be automated or retried.

## Options considered

Sync host:
- **Laptop:** no new hardware; the owner is present for MFA re-logins; may miss days when it is off.
- **Home box (Pi / mini PC):** reliable unattended runs; costs hardware and setup.
- **Free CI runner:** no hardware, but tokens would sit in a third-party secret store.

Token storage:
- **macOS Keychain:** OS-protected, encrypted at rest.
- **Git-ignored file in `.local/`:** plaintext on disk, relying on disk encryption alone.
- **Passphrase-encrypted file:** defeats unattended runs.

Failure signalling: a stale banner in the app, optionally with push notifications to the account holder's phone (a
third party and extra metadata).

## Decision

The sync runs on the owner's laptop as a daily launchd job that catches up after wake. Tokens live in
the macOS Keychain. The sync stamps the blob with its time and the app shows a "last synced N days ago"
banner when it is old. The sync is written as a portable job so it can move to a home box later.

## Consequences

- Easier: no hardware, no third party holding tokens, simple failure signal.
- Harder: days are missed while the laptop is off or asleep; an expired session needs a manual
  re-login; the token store sits behind an interface so a Linux box can use another backend.
- To revisit if: staleness becomes a real annoyance, which points to a home box.

## Addendum (V1 implementation)

- The existing session from the spike login is imported once into the Keychain, so the
  account holder does not log in again. When Garmin refuses the session, they log in again with the
  spike, then the tokens are imported again. The job itself never logs in and never retries.
- The data key also lives in the Keychain. The encrypted file is written to
  `~/Library/Application Support/cycle-tracker/cycle-data.bin`, outside the repository.
- The job writes refreshed tokens back to the Keychain even when the fetch fails, because Garmin may
  rotate the refresh token during the run.
