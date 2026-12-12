# MEMORY.md — LedgerLens AI durable decisions

Concise project memory. Detail lives in `docs/`; `CLAUDE.md` wins on conflict.

## Locked decisions (06 December 2026)
- PostgreSQL is the only application database; money is `NUMERIC(18,2)` and `Decimal`.
- uv for packages (`.venv`); Python 3.12.x, `requires-python >=3.12,<3.13` (owner decision, 06 December 2026, replacing 3.14.4); the ad hoc dependency smoke test passed on 3.12.12 (`docs/Final_Tech_Stack.md` section 8); T-26 is now a repository test (`tests/integration/test_dependency_smoke.py`) and passed. `docs/LLD.md` §17 and `docs/Final_Tech_Stack.md` now record it as passed (docs sync, 12 December 2026).
- Full-stack product (ADR-10 supersedes ADR-08, 06 December 2026): FastAPI API (Phase 11) and React + Vite + TypeScript frontend (Phase 12) on the light-theme `docs/FRONTEND_DESIGN_SPEC.md`; Phase 13 integration and testing. CLI stays as an optional utility. Access control is simple: recorded reviewer name, API on `127.0.0.1`, no login or roles (future scope). Workflow runs as a background task in the API process; no worker, queue, Celery or Redis. RAG, vector search, embeddings stay out of scope. Frozen docs still say CLI-first; ADR-10 is the authority where they differ.
- Exactly six agents (NEXUS, DOCUVISION, RECONEX, SENTRIX, TAXORA, AUDITRA); 14 canonical nodes (`docs/LLD.md` §4).
- The matching cascade (one pass) and the bounded retry (changed parameters) are separate; human review is a routing outcome.
- Non-invoice items are categories, not exceptions. Overpayment is its own exception type.
- Expected exceptions on the supplied data: exactly eight (`docs/LLD.md` §14).
- EURI sits behind `LLMClient`; `FakeLLMClient` for tests; routing is never decided by an LLM.
- ADR-01..07, 09 and 11 are Accepted; ADR-08 is superseded by ADR-10 (Accepted); change one only with a superseding ADR.
- Code package is `backend/app/` (script `ledgerlens = "app.cli:app"`, `uv_build`, `module-root = "backend"`). The project is initialised; `uv run ledgerlens --help` works. `tests/` and `alembic/` are at the repository root (owner-supplied structure, 06 December 2026); empty skeleton files exist for every planned package, with no logic.
- `PLAN.md` (Phases 00-10, owner roadmap) and `TASK_TRACKER.md` (task status) are in the root; the six frozen docs are unchanged. Duplicate and overpayment rules are written as pure functions in Phase 02 and wired into SENTRIX in Phase 05.
- Downstream rules read only the latest reconciliation attempt; earlier attempts are history (`docs/LLD.md` §5.4).
- One payment settling several invoices is future scope, not MVP.
- Local Postgres uses host port 5433 (5432 is taken by another project's container). Connect with `127.0.0.1`, not `localhost` (about 8 s slower on this machine).

- Documentation policy (ADR-11, 07 December 2026): `docs/BRD.md` and `docs/PRD.md` are frozen and read-only; HLD, LLD, System_Design and Final_Tech_Stack are living, updated with the code (writable on disk); the oracle (LLD §14) changes only via documented owner review; no drift log. Earlier rule, now superseded for the four design docs: all six frozen on 06 December 2026. Frozen changes need owner approval and an ADR in `adr/`. Unfreeze with `chmod u+w docs/<file>.md`.

## Honest status
- Frontend prototype exists in `frontend/` (React, Vite, TypeScript, Tailwind, Recharts, Lucide; demo data, no backend). Build passes; browser behaviour not yet verified by Claude; no frontend tests.
- Phase 00 complete (06 December 2026): `config.py`, `logging_config.py`, pytest/ruff/coverage setup, test database, backup/restore verified.
- Phase 01 complete (12 December 2026): Alembic baseline equal to LLD Appendix A (`alembic/sql/0001_baseline.sql`), 17 SQLAlchemy models, 8 repositories, idempotency helpers, seed loader, `langgraph` checkpoint lifecycle, `ledgerlens db upgrade|seed`. `uv run python -m pytest tests -q` -> 45 passed; a read-only agent review found 16 issues, all fixed except D-09 (the seed-PDF defaults of `source_file` in the LLD DDL, an owner decision). Phase 02 not started. Owner instruction (12 December 2026): run all phases without approval stops, and update the docs and root files after each phase; never push.
- Phase 02 complete (12 December 2026; 83 tests pass; agent review fixed): typed schemas (`backend/app/schemas/`) and pure rules (`backend/app/domain/`: money, normalization, similarity, categorization, matching cascade + retry helpers, duplicates, overpayment, tax, validators). Cascade defaults are the LLD defaults (D-03). A payment outside the date window with a single similar vendor is a pending FUZZY_CANDIDATE, never auto-confirmed. Only `domain/similarity.py` may use float (AST guard test).
- Phase 03 complete (12 December 2026; 119 tests pass; agent review fixed): DOCUVISION reads the supplied PDFs with PyMuPDF and pdfplumber (both equal `supplied_data.py`), validates totals and balance in code, repairs boundedly (pymupdf -> pdfplumber, `NO_PROGRESS` stop), routes failures to `NEEDS_REVIEW`; document text is never obeyed (WARNING only); EURI Vision not used. Extraction never writes to the database.
- Phase 04 complete (12 December 2026; 141 tests pass; agent review fixed): `load_records_to_db`, `match_transactions` (one cascade pass = one attempt), `reconcile` (bounded retry: attempt 0 UNRESOLVED, attempt 1 NO_PROGRESS on the supplied data), latest-attempt positions. Categories are re-derived on every load/match against the current vendor master. Open decision D-10: the vendor master (e.g. UNKNOWN CONSULTING) must come from the seed or an explicit list; PDFs alone do not contain it. Fixed a Phase 01 defect (`uq_match_logical` upsert).
- Phases 05-06 complete (12 December 2026; 170 tests pass; agent review fixed): SENTRIX (`agents/sentrix.py`, `domain/anomalies.py`) raises 7 exceptions and TAXORA the eighth on the supplied data, all via fingerprint upsert (`subject_ids` keep a finding's fingerprint stable as evidence grows; open findings are refreshed, closed ones frozen). Duplicates are candidates, never fraud.
- Owner standing rule (12 December 2026): after EACH phase also write four files in `internal/PhaseN/` (one folder per phase, only .md files, no subfolders): `phaseN_explained.md` (plain language for a non-technical interview board), `PhaseN_Project_System_Design_Evolution.md`, `PhaseN_Infra_design_evolution.md` (Mermaid; Docker wiring), `PhaseN_Interview_QnA.md`; plus update all files in `docs/` and the root. Phases 00-06 are written.
- Run once: the PostgreSQL schema (17 tables) and seed on `postgres:17`; verification queries matched. Compose service reached `healthy` again on 06 Dec 2026; `createdb` and `psql` through `docker compose exec` worked.
- Ad hoc smoke test on Python 3.12.12 passed (imports, `Decimal` round-trip, Alembic Operations, `PostgresSaver` interrupt and cross-process resume in the `langgraph` schema, PDF extraction).
- Not verified: EURI chat/vision/PDF/JSON-mode and `https://euron.one/euri` (returned only a title); Mermaid rendering; the 14-node graph on the checkpointer. Backup/restore (`pg_dump -Fc` / `pg_restore`) verified on the test database.
- `assets/branding/` is the source of truth for brand assets (owner decision, 06 December 2026; `public/` was removed). Palette: Navy #0B1F3A, Deep Blue #123B63, Teal #00A88F, White. No SVG master exists.

## Owner decisions (07 December 2026)
- D-02: Postgres pinned to `postgres:17.12`. D-03: use LLD numeric defaults, calibrate in Phase 02. D-04: proceed without `01_Assignment_Brief.pdf`; not assumed equal to the Client Requirements Document. D-07: simple access control confirmed. D-08: Indian digit grouping and text-safe tokens approved; vector logo (F-05) still to be supplied.
- Docker files (12 December 2026): `frontend/Dockerfile` (context `./frontend`), `backend/Dockerfile` (context root, `uv sync --frozen`, non-root, runs the CLI until Phase 11), per-image ignore files; compose service `backend` is behind the `backend` profile.
- Frontend runs in Docker (nginx, `restart: always`) on `127.0.0.1:8080`; 3000 and 8000 are used by another project's containers.

## Open conflicts
- The earlier FastAPI/React technology baseline was removed by the owner earlier, then reinstated by ADR-10 (06 December 2026). New dependency versions are unverified until Phases 11 and 12 pin them.
- `material/README.txt` and the removed v1.0 drafts cited `01_Assignment_Brief.pdf`, absent from the repository; not assumed equal to `material/Client Requirements Document.pdf`.
