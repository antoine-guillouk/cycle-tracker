# 0010. Serve V2 from a home Raspberry Pi that holds only ciphertext

- **Status:** Proposed
- **Date:** 2026-10-02
- **Supersedes, once accepted:** [0009](0009-v1-is-local-only-on-the-macbook.md)

## Context

V1 (0009) only works on the MacBook, and only while a local server is running. The owner now wants to
open the app on an iPhone and in browsers on their own devices, without the Mac being involved at
that moment. That is the "second device" trigger of 0009. There is still one viewer, and no new feature is
wanted.

The data is intimate and may be someone else's, so putting it in more places must not widen who can read it. The app is
already a static build that fetches one encrypted file from `/data.bin`, so hosting means moving
files. Encryption protects that file at rest, but not the page: whoever serves the page's code can
change it, and that code uses the key.

## Options considered

### Option A: public static host, unguessable URL

The design of 0004.

- Pros: free; no hardware; nothing to maintain.
- Cons: anyone who learns the URL can download the ciphertext and see its size and update times; a
  compromised host account can swap the code.

### Option B: static host behind a login

- Pros: outsiders cannot fetch the file; no hardware.
- Cons: the provider sees who connects and when, and still serves the code; a sign-in on each device.

### Option C: home box on a private network, the MacBook pushes the encrypted file

- Pros: nothing on the public internet; only the owner can change the code that is served; the box holds
  no key and no Garmin tokens, so a stolen or compromised box reveals no data; no secret moves; the
  only new code is a push step.
- Cons: hardware to buy (roughly 50 to 100 EUR) and maintain; the private network must be on to look;
  the data gets older while the Mac is off.

### Option D: home box that also runs the sync

- Pros: fresh every day, even with the Mac closed.
- Cons: the key and a live Garmin session live on a headless box with no Keychain; an expired session
  still needs a login on the Mac, then a transfer of the tokens; needs a Linux secret store and
  scheduler.

## Decision

V2 is served from a Raspberry Pi at home, reachable only over a private network. The sync stays on the
MacBook and pushes only the encrypted file to the Pi (Option C).

It is the most secure of the four: no public URL, and the machine that is always on never holds a
secret. Option D is the intended direction for V3, because the Mac is not always
on. It changes where the secrets live, so it gets its own ADR once V2 is running.

## Consequences

- Easier: the app opens on the phone and on any of the owner's devices, with no server to start. The privacy
  claim stays simple: the Pi stores ciphertext only. The open question about the GCP sandbox
  (0008) disappears, and 0003, 0004 and 0008 stay rejected.
- Harder: a machine to keep powered and patched. The push can fail on its own; the local file is
  still written and the stale banner covers the gap. The Pi serves the code that uses the key, so the
  ability to change what it serves must stay with the owner alone.
- Unchanged: 0005 and 0007 (sync on the laptop, Keychain, daily schedule), and the envelope and
  payload of `docs/contract.md`. Only its transport changes. Padding the file to a fixed size is not
  needed, since only the owner's devices can fetch it.
- To revisit if: stale data while the Mac is off becomes a real annoyance (V3, Option D), or the
  Pi becomes a burden (Option B).
