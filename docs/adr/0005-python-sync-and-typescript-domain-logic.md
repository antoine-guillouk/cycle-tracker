# 0005. Python sync ships facts; cycle logic runs in the browser in TypeScript

- **Status:** Accepted
- **Date:** 2026-10-01

## Context

The static app (0006) cannot run Python, and the server must never see plaintext (0002). Data refreshes
once a day, but cycle day and phase change daily, so a sync that is skipped for a day must not make the
dashboard wrong. The spike already proved `garminconnect` in Python behind a read-only adapter.

## Options considered

### Option A: browser computes day and phase from shipped facts

- Pros: stays correct when a sync is missed; one implementation of the logic.
- Cons: logic is rewritten in TypeScript; two languages in the repo.

### Option B: sync precomputes the view

- Pros: trivial front end; keeps Python domain code.
- Cons: goes stale when a sync is missed.

### Option C: both

- Pros: resilient.
- Cons: two implementations that can drift apart.

### Option D: everything in TypeScript

- Pros: one language, shared types.
- Cons: needs a Node Garmin library; drops the adapter that already works.

## Decision

The Python sync ships facts (period starts, per-day phases, predictions, with confirmed and predicted
kept distinguishable) as versioned JSON. The browser derives day, phase and next period (Option A).

## Consequences

- Easier: a missed sync only makes data older, never wrong; the sync stays small.
- Harder: the JSON schema is a contract between two languages and must be versioned and tested on both
  sides, with invented data.
- To revisit if: the domain logic grows large enough that two languages hurt.
