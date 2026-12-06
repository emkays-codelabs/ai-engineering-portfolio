# MEMORY.md — LedgerLens AI durable decisions

Concise project memory. Detail lives in `docs/`; `CLAUDE.md` wins on conflict.

## Locked decisions (06 December 2026)
- PostgreSQL is the only application database; money is `NUMERIC(18,2)` and `Decimal`.
- uv for packages (`.venv`); Python 3.12.x, `requires-python >=3.12,<3.13` (owner decision, 06 December 2026, replacing 3.14.4); the ad hoc dependency smoke test passed on 3.12.12 (`docs/Final_Tech_Stack.md` section 8); no repository test (T-26) yet.
- CLI-first MVP; FastAPI, dashboard, RAG, vector search, embeddings are out of scope.
- Exactly six agents (NEXUS, DOCUVISION, RECONEX, SENTRIX, TAXORA, AUDITRA); 14 canonical nodes (`docs/LLD.md` §4).
- The matching cascade (one pass) and the bounded retry (changed parameters) are separate; human review is a routing outcome.
- Non-invoice items are categories, not exceptions. Overpayment is its own exception type.
- Expected exceptions on the supplied data: exactly eight (`docs/LLD.md` §14).
- EURI sits behind `LLMClient`; `FakeLLMClient` for tests; routing is never decided by an LLM.
- ADR-01..09 are all Accepted (owner approval, 06 December 2026); change one only with a superseding ADR.
- Code package is `backend/app/` (script `ledgerlens = "app.cli:app"`, `uv_build`, `module-root = "backend"`). The project is initialised; `uv run ledgerlens --help` works. `tests/` and `alembic/` are at the repository root (owner-supplied structure, 06 December 2026); empty skeleton files exist for every planned package, with no logic.
- `PLAN.md` (Phases 00-10, owner roadmap) and `TASK_TRACKER.md` (task status) are in the root; the six frozen docs are unchanged. Duplicate and overpayment rules are written as pure functions in Phase 02 and wired into SENTRIX in Phase 05.
- Downstream rules read only the latest reconciliation attempt; earlier attempts are history (`docs/LLD.md` §5.4).
- One payment settling several invoices is future scope, not MVP.
- Local Postgres uses host port 5433 (5432 is taken by another project's container). Connect with `127.0.0.1`, not `localhost` (about 8 s slower on this machine).

- `docs/` (BRD, PRD, HLD, LLD, System_Design, Final_Tech_Stack) is a frozen baseline, set read-only on disk on 06 December 2026. Changes need owner approval and an ADR in `adr/`. Unfreeze with `chmod u+w docs/<file>.md`.

## Honest status
- Documentation written. Project initialised (`uv`, `backend/app/` with a placeholder CLI). No application logic, no repository test has been run.
- Run once: the PostgreSQL schema (17 tables) and seed on `postgres:17`; verification queries matched. Compose service reached `healthy` again on 06 Dec 2026; `createdb` and `psql` through `docker compose exec` worked.
- Ad hoc smoke test on Python 3.12.12 passed (imports, `Decimal` round-trip, Alembic Operations, `PostgresSaver` interrupt and cross-process resume in the `langgraph` schema, PDF extraction).
- Not verified: EURI chat/vision/PDF/JSON-mode and `https://euron.one/euri` (returned only a title); Mermaid rendering; backup/restore commands; the full Alembic baseline and the T-26 repository test; the 14-node graph on the checkpointer.

## Open conflicts
- The earlier FastAPI/React technology baseline was removed by the owner; follows `CLAUDE.md`.
- `material/README.txt` and the removed v1.0 drafts cited `01_Assignment_Brief.pdf`, absent from the repository; not assumed equal to `material/Client Requirements Document.pdf`.
