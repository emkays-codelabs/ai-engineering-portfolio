# ADR-11: Requirements stay frozen; design documents become living

**Status:** Accepted (owner approval, 07 December 2026) | **Date:** 07 December 2026 | **Supersedes:** the "all six documents frozen" rule of 06 December 2026 (recorded in `docs/README.md` and `MEMORY.md`; not an earlier ADR)

## Context
All six documents in `docs/` were frozen read-only on 06 December 2026. The build already differs from them in places that are deliberate (ADR-10 full stack, ADR-09 Python 3.12, the pinned PostgreSQL tag). A full freeze would leave the design documents stale until a large reconciliation at the end of Phase 13.

## Decision
1. **Frozen (change only with owner approval and an ADR):** `BRD.md` and `PRD.md`. They hold the requirements, the expected findings and the acceptance basis. The expected-findings oracle (`LLD.md` section 14 and the supplied source data) is also protected: it changes only through a documented owner review.
2. **Living (updated in the same commit as any code change that affects them):** `HLD.md`, `LLD.md`, `System_Design.md` and `Final_Tech_Stack.md`. They are made writable on disk. Significant decisions still get an ADR; the document then states the current truth.
3. **No drift log.** A difference between a living document and the code is fixed at once, not logged.
4. **Phase-end check:** every phase report lists which documents were checked and changed, and ends with a table of items not closed.
5. **Final task (P13-07):** a consistency check of all documents against the as-built code and app, with the frozen requirements checked for satisfaction. It is no longer a large reconciliation.

## Consequences
- `chmod u+w` on the four living documents; `BRD.md` and `PRD.md` stay read-only.
- `CLAUDE.md` section 1, `PLAN.md` section 18, `.claude/rules/docs-sync.md`, `docs/README.md`, `MEMORY.md` and `TASK_TRACKER.md` are updated.
- Where a living document and an ADR differ, the later one wins and the older is corrected; ADRs are never rewritten.
- The risk is quiet edits that change a requirement. The oracle protection and the frozen BRD and PRD guard against it.

**Related:** ADR-10; `docs/README.md`; `PLAN.md` sections 16 and 18.
