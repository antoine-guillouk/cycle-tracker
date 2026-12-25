# 0002. Encrypt client-side and run the Garmin sync off-GCP

- **Status:** Superseded by [0009](0009-v1-is-local-only-on-the-macbook.md)
- **Date:** 2026-10-01

## Context

The app shows one person's menstrual cycle data (pulled from their Garmin account) to two people. The
only hosting available is a GCP sandbox administered by others. The requirement is that its admins
must not be able to read the data. Fetching from Garmin needs the session tokens in plaintext at
the moment it runs, so whatever machine runs the sync can see the data.

## Options considered

### Option A: GCP KMS / Secret Manager

- Pros: standard, easy.
- Cons: a project admin can grant themselves access to the key. Does not meet the requirement.

### Option B: server on GCP syncs, key held outside GCP

- Pros: admins see only ciphertext at rest; the server can fetch Garmin by itself.
- Cons: the server needs the key and Garmin tokens at runtime, so an admin with a debug shell, memory
  access or a redeployed image can read everything. Protects against casual access only.

### Option C: sync runs on a device we control; client-side encryption

- Pros: GCP never sees plaintext, keys or Garmin tokens. Holds even against a full admin.
- Cons: the sync depends on a personal device; the browser must decrypt.

## Decision

We run the Garmin sync off-GCP and encrypt in the sync before upload. GCP only stores ciphertext and
serves static files; decryption happens in the browser (Option C).

## Consequences

- Easier: the privacy claim is simple and strong: no secret or plaintext ever reaches GCP.
- Harder: the sync host must be kept running (see 0007); a lost key means re-syncing from Garmin.
- Not hidden: metadata (that the blob exists, its size, update times, access logs). Padding the blob to
  a fixed size removes the size signal.
- To revisit if: the sandbox is replaced by a host we fully own, which would make Option B acceptable.
