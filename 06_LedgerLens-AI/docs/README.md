# LedgerLens AI — Documentation Pack

**LedgerLens AI** — Autonomous Financial Intelligence & Audit Platform
**By Saffronyx.in** — *Designing Intelligent Systems That Last.*

This folder holds the project documentation in Markdown only (the repository tree lives in the root as `Project_Tree.md`). Diagrams are embedded in the documents (inline SVG and Mermaid).

## Reading order

**Documentation map and reading order**

```mermaid
flowchart LR
  BRD["BRD"] --> PRD["PRD"]
  PRD --> HLD["HLD"]
  HLD --> LLD["LLD (canonical)"]
  LLD --> SD["System Design"]
  FTS["Final Tech Stack"] --> HLD
  FTS --> LLD
```

| # | File | Purpose |
|---|---|---|
| 1 | `BRD.md` | Business requirements, scope, expected findings, acceptance |
| 2 | `PRD.md` | Product requirements, CLI journeys, BR → FR → test traceability |
| 3 | `HLD.md` | Architecture, agents, canonical workflow, ADRs |
| 4 | `LLD.md` | **Canonical**: graph, cascade vs retry, PostgreSQL DDL and seed, oracle, 27 tests |
| 5 | `System_Design.md` | Consolidated system and technical design, EURI architecture |
| 6 | `Final_Tech_Stack.md` | Technology decisions, uv, agent/stage matrices, EURI verification status |
| – | `ML_GOVERNANCE.md` | What ML/NLP is in use, the controls, known weaknesses and future scope (ADR-18) |
| – | `METRIC_CATALOGUE.md`, `METRICS_AND_EVALUATION.md`, `OBSERVABILITY_ARCHITECTURE.md` | Metrics (ADR-17): the generated catalogue, how to read and what is not measured, and the data flow |
| – | `plans/` | Enhancement assessment and plan, Part A design (reporting v2, ADR-15) |
| – | `Workflow_and_Agentic_Architecture.md` | Narrative workflow and agentic architecture with diagrams (companion to System_Design; its status statements are dated 6 Dec 2026) |
| – | `USER_GUIDE.md` | How to use the web app: the journey, each page, the words, troubleshooting. Written for reviewers, not engineers |
| – | `API_CONTRACT.md` | The `/api/v1` endpoints, error shape and limits (Phase 11) |
| – | `FRONTEND_DESIGN_SPEC.md` | **Approved light-theme frontend spec (ADR-10), not frozen, not part of the frozen set.** Design tokens and screens for the Phase 12 frontend |
| – | `../Project_Tree.md` (repository root) | Planned repository structure; not part of this folder |

The v1.0 drafts and an earlier FastAPI/React technology baseline were removed on the owner's instruction; only this set is maintained.

## Precedence

Assignment brief and `material/` → documents (`LLD.md` wins among them) → `adr/` → `MEMORY.md` (see `CLAUDE.md`). Conflicts are reported, never silently resolved.

## Agent inventory (exactly six)

NEXUS (supervisor), DOCUVISION (document intelligence), RECONEX (reconciliation), SENTRIX (fraud and anomaly), TAXORA (tax), AUDITRA (audit review). Report generation is a service, not a seventh agent.

## Freeze

**Policy (ADR-11, 07 December 2026):** `BRD.md` and `PRD.md` are frozen and read-only on disk; change them only with explicit owner approval and an ADR in `../adr/`, and update `../MEMORY.md`. `HLD.md`, `LLD.md`, `System_Design.md` and `Final_Tech_Stack.md` are living: update them in the same change as any code that affects them. The expected-findings oracle (`LLD.md` section 14) changes only through a documented owner review. This README is not frozen. Known limits of the freeze: the Mermaid diagrams have never been rendered, EURI behaviour is unverified, and the numeric defaults are uncalibrated.

## Status

Documentation baseline plus an initialised `uv` project. Phases 00 and 01 are complete: `backend/app/` has settings, logging, the database layer, models, repositories and the `db upgrade` and `db seed` commands; no extraction, matching or agent logic exists yet. The repository tests (45) passed on 12 December 2026. The PostgreSQL schema and seed in `LLD.md` run through the Alembic baseline (`alembic/sql/0001_baseline.sql` is a verbatim copy of Appendix A) and the verification queries match. An ad hoc dependency smoke test passed on Python 3.12.12 (`Final_Tech_Stack.md` section 8). Unverified: EURI chat/vision API details. All data is synthetic and for education only.
