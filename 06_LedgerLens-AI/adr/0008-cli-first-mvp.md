# ADR-08: CLI-first MVP; FastAPI and any dashboard are deferred

**Status:** Superseded by [ADR-10](0010-full-stack-product.md) (06 December 2026). Originally Accepted on 06 December 2026. Kept for history.

## Context
`CLAUDE.md` makes the MVP CLI-first and forbids a frontend or public API unless the approved plan schedules one.

## Decision
The MVP interface is a Typer CLI (`db upgrade`, `run`, `status`, `review list`, `review submit`, `resume`, `report`). Reviewer identity is a required, recorded argument (not access control). A web dashboard, FastAPI service and role-based approvals are future scope.

## Consequences
- No frontend, API server or authentication in the MVP.
- RAG, vector search and embeddings are likewise out of scope.

**Related:** `CLAUDE.md` sections 2 and 11; `docs/LLD.md` section 13; `docs/PRD.md` sections 6 and 10.
