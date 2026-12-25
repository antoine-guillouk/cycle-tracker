# 0003. Distribute the encryption key by QR code

- **Status:** Rejected (see [0009](0009-v1-is-local-only-on-the-macbook.md)): there is no second viewer or device
- **Date:** 2026-10-01

## Context

With client-side encryption (0002) every device that opens the app needs the decryption key. Two people
use it, mostly on phones. The key must never pass through GCP.

## Options considered

### Option A: shared passphrase

- Pros: simple; nothing to transfer.
- Cons: only as strong as the passphrase people choose; typing on every new device.

### Option B: random key file, transferred by QR code

- Pros: full-strength random key; no typing; the key moves device to device in person.
- Cons: a lost device means pairing again; the key is only as safe as the device storing it.

### Option C: passkey / WebAuthn

- Pros: biometric unlock.
- Cons: deriving keys from authenticators is inconsistently supported across browsers.

### Option D: passphrase on first use, derived key cached locally

- Pros: easy first setup.
- Cons: still passphrase-strength; more moving parts than A.

## Decision

The sync host generates a random key. It is shown as a QR code and scanned once by each device, which
stores it locally (Option B).

## Consequences

- Easier: strong key, no passphrase to remember or brute-force.
- Harder: pairing a new or replaced device needs the sync host at hand; the QR is a secret and must not
  be saved, screenshotted or shared.
- To revisit if: key rotation becomes necessary, or passkey support becomes reliable.
