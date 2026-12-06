# ADR-10: Full-stack product (FastAPI and React); supersedes ADR-08

**Status:** Accepted (owner approval, 06 December 2026) | **Date:** 06 December 2026 | **Supersedes:** ADR-08

## Context
ADR-08 made the MVP CLI-first with no frontend or API. The owner changed the scope: LedgerLens AI is a complete full-stack application. The frozen BRD, PRD, HLD, System Design and Final Tech Stack still say CLI-first; they are not edited. This ADR is the authority where they differ.

## Decision
1. **Backend:** FastAPI REST API under `/api/v1`, a thin layer over the existing application services. PostgreSQL, LangGraph and the six agents are unchanged.
2. **Frontend:** React, Vite and TypeScript, in `frontend/`, built to the light-theme `docs/FRONTEND_DESIGN_SPEC.md`. It only displays server-computed values. No financial calculation or business rule runs in React; money crosses the API as decimal strings.
3. **CLI:** the Typer CLI stays as an optional utility over the same services.
4. **Access control:** kept simple. No login system, roles or sessions in this release. The reviewer name is a required, recorded field on every review decision (as `docs/LLD.md` section 13), and the API listens on `127.0.0.1` by default. Real authentication and roles are future scope and need their own ADR.
5. **Workflow execution:** the API starts a run in a background task in the same process; interrupt and resume use the PostgreSQL checkpointer as before. No worker service, queue, Celery or Redis.
6. **Phases:** 00–10 core system, 11 FastAPI API, 12 frontend, 13 integration and testing (`PLAN.md`).

## Unchanged
ADR-01 to ADR-07 and ADR-09: deterministic computation, LangGraph workflow, six agents, PostgreSQL only, cascade versus bounded retry, categories for non-invoice items, EURI behind `LLMClient`. No LLM approves a financial outcome; material exceptions need a recorded human decision; no payment, refund or ledger-mutation capability.

## Consequences
- New dependencies (FastAPI, uvicorn, python-multipart, httpx for tests; the frontend packages) are pinned when their phase starts and the resolved versions recorded. The Node version is unverified today.
- New tests T-28 onward are defined in `PLAN.md` because `docs/LLD.md` section 15 is frozen.
- `CLAUDE.md` sections 2, 3, 11 and 12 are updated.

**Related:** supersedes `adr/0008-cli-first-mvp.md`; `docs/FRONTEND_DESIGN_SPEC.md`; `docs/Final_Tech_Stack.md` sections 1 and 9 (superseded as noted); `docs/LLD.md` section 13.
