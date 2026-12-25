---
name: adr
description: Write an Architecture Decision Record in docs/adr/ for a structural choice (stack, storage, hosting, auth, data flow, privacy trade-off). Use when a decision is made or about to be made, or when the user types /adr.
argument-hint: "[short title of the decision]"
---

# Write an ADR

Record one decision per file in `docs/adr/`, using [template.md](template.md).

1. **Find the next number.** List `docs/adr/` and take the highest `NNNN` prefix + 1, zero-padded to
   four digits.
2. **Gather the content.** Use the conversation first. If the context, the options or the reasons are
   missing, ask the user; never invent alternatives or justifications they did not give.
3. **Write `docs/adr/NNNN-kebab-case-title.md`** from the template, in English:
   - *Context*: the forces at play, including privacy (this app handles intimate health data) and the
     fact that it serves one viewer (the owner), and the data may be someone else's.
   - *Options considered*: at least two, each with its trade-offs.
   - *Decision*: one clear sentence, then the reasoning.
   - *Consequences*: what gets easier, what gets harder, what to revisit and when.
   - *Status*: `Proposed` until the user confirms, then `Accepted`.
4. **Update the index** in `docs/adr/README.md` with a row: number, linked title, status.
5. If the decision replaces an earlier one, set the old ADR's status to `Superseded by NNNN` and link both ways.

Keep it to one page. An ADR explains why, not how: no implementation steps.
