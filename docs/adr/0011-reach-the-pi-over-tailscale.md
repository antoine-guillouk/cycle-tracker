# 0011. Reach the Pi over Tailscale

- **Status:** Proposed
- **Date:** 2026-10-02

## Context

[0010](0010-serve-v2-from-a-home-pi-that-holds-only-ciphertext.md) puts the app on a box at home that
only the owner's devices may reach, from any network: the phone on mobile data, the Mac away from home.

The app needs real HTTPS. WebCrypto and the IndexedDB key store only work in a secure context, so
plain HTTP to a private address does not work, and a self-signed certificate means browser warnings.
NordVPN, a commercial VPN, also includes a mesh network (Meshnet).

## Options considered

### Option A: Tailscale

- Pros: free personal plan; no inbound port at home; issues a publicly trusted certificate for the
  Pi's private name, with no domain to buy.
- Cons: a second vendor, with a login through an identity provider and a coordination server that
  knows device names and addresses (not the traffic).

### Option B: NordVPN Meshnet with an own domain

A bought domain resolving to the Pi's Meshnet address, with a certificate validated through DNS.

- Pros: no new vendor for someone who already has NordVPN.
- Cons: a domain to buy (about 10 EUR a year) and a certificate setup to maintain; NordVPN announced
  Meshnet's shutdown in 2025, then reversed it without giving a roadmap.

### Option C: NordVPN Meshnet with an own certificate authority

- Pros: as B, and no domain.
- Cons: a certificate authority to create, install and trust on the iPhone, and renew; easy to get
  wrong.

### Option D: self-run WireGuard

- Pros: no third party at all.
- Cons: an inbound UDP port on the home router (fails behind CGNAT); dynamic DNS; HTTPS still to
  solve as in B or C.

### Option E: Cloudflare Tunnel with Access

- Pros: nothing to install on the phone; no inbound port.
- Cons: Cloudflare terminates TLS and stands between the phone and the code, which gives up the
  reason for choosing the Pi.

## Decision

The Pi, the MacBook and the iPhone join one Tailscale network, and the Pi serves the app over
Tailscale's HTTPS name (Option A). It is the only option where HTTPS works without buying or running
anything else.

## Consequences

- Easier: one URL from any of the owner's devices; nothing exposed to the internet; no certificate to manage.
- Harder: the Tailscale account joins the trust chain. It needs two-factor sign-in, and being a
  member of the network must not be enough to change what the Pi serves. Node keys expire after 180
  days by default, so expiry must be turned off for the Pi. The certificate publishes the Pi's name
  in public Certificate Transparency logs, so the name must be neutral.
- To check: iOS may run only one VPN at a time, so Tailscale could compete with another VPN on the
  iPhone.
- To revisit if: that conflict is a daily annoyance, or Tailscale's free plan changes. Option B is
  the fallback.
