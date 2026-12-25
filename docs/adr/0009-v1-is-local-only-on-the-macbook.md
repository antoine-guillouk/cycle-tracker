# 0009. V1 is local-only on the MacBook, with an encrypted data file

- **Status:** Accepted
- **Date:** 2026-10-01
- **Supersedes:** [0002](0002-encrypt-client-side-and-sync-off-gcp.md)

## Context

The app has one user, the owner, on their own MacBook. The data belongs to the holder of the Garmin
account, who may be someone else and does not need the app: the watch already shows it to them. There is no second viewer and no second device.

The hosted design (0002, 0003, 0004, 0008) only made sense with a second device. It also depends on an
unresolved question (whether the GCP sandbox is appropriate for this data) and adds
infrastructure before the sync, the data contract and the dashboard have been proven. The sync already
has to run on the laptop (0007).

## Options considered

### Option A: hosted from the start (GCP or a personal host)

- Pros: a second device could use it from day one.
- Cons: hosting, access control and key pairing are all needed before anything is validated; blocked by
  the sandbox question.

### Option B: local-only, plain JSON protected by FileVault

- Pros: simplest.
- Cons: the encryption and key-import path are untested and must be added later, changing the read path.

### Option C: local-only, encrypted data file with the real format

- Pros: validates the contract, the crypto and the key-import flow now; hosting later is only moving the
  file.
- Cons: a little more work in V1; the browser needs the key even on localhost.

## Decision

V1 runs only on the MacBook (Option C). The sync writes an AES-GCM encrypted JSON file to a git-ignored
local folder, with the key and the Garmin tokens in the macOS Keychain. A local static server serves the
Svelte app, which decrypts in the browser. On first use the key is imported once and kept as a
non-extractable browser key.

## Consequences

- Easier: no hosting, no cloud policy question, and the sync, contract and UI can be proven end to end.
- Harder: it only works on the MacBook, while it is on; no phone view.
- Rejected: 0003, 0004 and 0008 (QR key pairing, public blob, GCP hosting) exist only for a second
  device. 0002 is superseded: its sync-off-GCP and encrypted-file parts live on here, but its
  admin-protection reasoning and its hosting claims (which did not hold if the host served the app code)
  no longer apply.
- To revisit if: a second viewer or device becomes a real need. That restarts the hosting decision,
  and the rejected ADRs are a starting point, not a decision.
