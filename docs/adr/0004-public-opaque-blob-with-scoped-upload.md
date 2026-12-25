# 0004. Store ciphertext as a public opaque blob with a scoped upload key

- **Status:** Rejected (see [0009](0009-v1-is-local-only-on-the-macbook.md)): there is no second viewer or device
- **Date:** 2026-10-01

## Context

The encrypted data has to be readable by two phones and writable by one sync host, on infrastructure
whose admins we do not want to learn anything. The contents are protected by encryption (0002); what
remains is access control and metadata exposure.

## Options considered

### Option A: unguessable URL, scoped upload key

- Pros: simplest; a bucket and a CDN; no identity involved.
- Cons: anyone who learns the URL can download the ciphertext (useless without the key); access logs
  show IPs and times.

### Option B: Google sign-in for both people

- Pros: standard authentication; outsiders cannot even fetch ciphertext.
- Cons: the admin sees who opened the app and when, tied to identities they manage. Works against
  the privacy goal.

### Option C: revocable token carried in the QR, checked by a small Cloud Run function

- Pros: blocks outsiders; token can be rotated; no Google identity.
- Cons: more to build and run.

## Decision

The ciphertext is a fixed-size opaque blob at an unguessable public path. The sync host writes with a
narrowly scoped credential (Option A).

## Consequences

- Easier: minimal infrastructure, portable to any static host.
- Harder: no per-viewer revocation; a leaked URL cannot be withdrawn without moving the blob.
- To revisit if: we need to revoke access, in which case move to Option C.
