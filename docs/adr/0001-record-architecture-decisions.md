# 0001. Record architecture decisions

- **Status:** Accepted
- **Date:** 2026-10-01

## Context

The project starts from a working spike with no settled architecture. Stack, hosting, storage and
authentication are still open, and several of them carry privacy consequences because the app handles
intimate health data. Decisions made in conversations are easily forgotten or relitigated.

## Options considered

### Option A: no written record

- Pros: no overhead.
- Cons: reasons get lost; Claude and the humans cannot see why something was chosen.

### Option B: short ADRs in the repo

- Pros: versioned next to the code, readable by Claude through CLAUDE.md, cheap to write.
- Cons: needs the discipline to write them.

## Decision

We keep short ADRs in `docs/adr/`, one per structural decision, written with the `/adr` skill.

## Consequences

- Easier: onboarding, revisiting a choice, and keeping Claude consistent with past decisions.
- Harder: each structural change carries a small documentation step.
- To revisit if: the number of ADRs becomes hard to navigate.
