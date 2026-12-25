# 0006. Build the front end as a static PWA with Svelte

- **Status:** Accepted
- **Date:** 2026-10-01

## Context

The app must decrypt in the browser (0002), work on both phones, and need no server that sees data.
The UI is a small read-only dashboard. The page will hold decrypted health data, so every dependency is
part of the attack surface.

## Options considered

### Option A: static PWA

- Pros: installable on phones; GCP only serves files; cheapest and simplest.
- Cons: all logic is client-side.

### Option B: SPA plus a small API

- Pros: room for access control logic.
- Cons: a server to run for no current need.

### Option C: server-rendered app

- Pros: familiar model.
- Cons: the server would need plaintext. Incompatible with 0002.

### Option D: native mobile app

- Pros: best UX and secure storage.
- Cons: far more work than a two-person tool needs.

For the static PWA, the framework options were Svelte, React and vanilla TypeScript.

## Decision

A static PWA built with Vite, Svelte and TypeScript (Option A). Svelte compiles to a very small bundle
with few dependencies. Encryption uses the browser's built-in WebCrypto, with no crypto library.

## Consequences

- Easier: tiny deployment, portable to any static host, small supply-chain surface.
- Harder: a smaller ecosystem than React; offline behaviour and the local key store need care.
- To revisit if: the UI grows beyond a dashboard.

## Addendum (V1 as built)

Since [0009](0009-v1-is-local-only-on-the-macbook.md) there is one viewer on one MacBook, so V1 is a
plain static web app served locally: no manifest, no service worker, no phone layout work. The choices
that still hold are Svelte, TypeScript, WebCrypto only, no runtime dependencies and the strict CSP.
Installability returns only if a second device does.
