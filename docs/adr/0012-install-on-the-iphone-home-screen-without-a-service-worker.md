# 0012. Install the app on the iPhone Home Screen, without a service worker

- **Status:** Proposed
- **Date:** 2026-10-02

## Context

[0006](0006-static-pwa-with-svelte.md) dropped installability in V1 and said it returns with a second
device. [0010](0010-serve-v2-from-a-home-pi-that-holds-only-ciphertext.md) brings that device: an
iPhone.

Every iPhone browser runs on WebKit, which can delete a site's stored data after about seven days
without a visit. That would take the saved key with it. An app installed on the Home Screen is exempt
and has its own storage, separate from the browser's. Safari is acceptable for this even
when another browser is the usual one. No new feature is wanted, and the phone should hold as little
of the data as possible.

## Options considered

### Option A: a browser tab

- Pros: nothing to build.
- Cons: the key can be wiped, so it has to be pasted again and again.

### Option B: Home Screen install, no service worker

- Pros: the key stays; only a manifest and an icon to add; none of the health data is stored on the
  phone except the key.
- Cons: every opening needs the Pi to be reachable; installed from Safari and opened from its icon,
  not from another browser.

### Option C: Home Screen install with a service worker that caches the encrypted file

- Pros: shows the last data, with its age, when the Pi is unreachable.
- Cons: more code and a cache to invalidate correctly; a copy of the ciphertext on the phone; one
  more thing that can be stale.

## Decision

The app is installed on the Home Screen from Safari and has no service worker (Option B). When the Pi
is unreachable it shows an error asking to turn Tailscale on. The key is pasted once inside the
installed app, as in V1.

An on-demand VPN rule on the phone should make the unreachable case rare, which leaves Option C with
little to offer for its cost. QR pairing (0003) stays rejected: with one viewer, pasting needs no new
code and never puts the key in a URL.

## Consequences

- Easier: the key is imported once on the phone; the app opens from an icon.
- Harder: the manifest and icon must fit the strict CSP. The name and icon show on the phone, so
  they must be discreet. Each other browser needs the key pasted once.
- To revisit if: the unreachable error turns out to be frequent (Option C).
