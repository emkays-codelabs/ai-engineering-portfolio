# LedgerLens AI

## Project Tree

**Version:** 1.1 | **Date:** 06 December 2026 | **Status:** Current and planned structure as of 06 December 2026. Items marked **exists** are present today; everything else is planned and must follow `docs/LLD.md`. Not frozen: update it when the layout changes.

---

## 1. Repository tree

```text
LedgerLens AI/
├── CLAUDE.md                        # exists: working rules for Claude Code
├── .claude/                         # exists: agents, rules, skills and hook adapted for LedgerLens (`settings.local.json` is local and git-ignored)
├── .git/                            # exists: initialised by the owner on branch `master`, no commits yet
├── .gitignore                       # exists
├── .env.example                     # exists: placeholders only; real .env is never committed
├── Project_Tree.md                  # exists: this file (repository structure)
├── frontend/                        # exists: React + Vite + TypeScript app on the REST API (Phase 12); landing page uses static sample data
├── assets/branding/                 # exists: source of truth for brand assets (README.md + 5 PNG variants)
├── PLAN.md                          # exists: 14-phase implementation roadmap (Phases 00-13)
├── TASK_TRACKER.md                  # exists: task-level tracking for PLAN.md
├── adr/                             # exists: architecture decision records ADR-01..ADR-18 (README.md index; ADR-15 reporting v2, ADR-16 EURI chat adapter, ADR-17 metrics, ADR-18 similarity and evaluation)
├── MEMORY.md                        # exists: durable project decisions
├── README.md                        # exists: overview, diagrams, quick start, glossary
├── pyproject.toml                   # exists: name `ledgerlens`, requires-python >=3.12,<3.13, script `ledgerlens = "app.cli:app"`, uv_build (module-root `backend`)
├── uv.lock                          # exists: committed
├── .python-version                  # exists: 3.12
├── .venv/                           # local environment, git-ignored
├── docker-compose.yml               # exists: PostgreSQL 17 service (host port 5433), healthcheck, named volume
├── alembic.ini                      # exists: Alembic config (URL and script location supplied by `app.database`)
├── alembic/                         # exists: `env.py`, `sql/0001_baseline.sql` (LLD Appendix A, verbatim)
│   └── versions/                    # exists: `baseline_migration.py` (0001), the append-only triggers (0002), `0003_link_records_to_documents.py` (backfills `source_document_id`), `0004_finding_actions.py` (finding actions and their append-only events), `0005_report_format_xlsx.py` (allows the XLSX report format)
├── material/                        # exists, read-only source pack
│   ├── Client Requirements Document.pdf
│   ├── 02_Synthetic_Bank_Statement.pdf
│   ├── 03_Synthetic_Vendor_Invoices.pdf
│   ├── 04_database_schema_and_seed.sql
│   └── README.txt
├── docs/                            # exists: Markdown only
│   ├── BRD.md   PRD.md   HLD.md   LLD.md   System_Design.md   Final_Tech_Stack.md   # BRD, PRD frozen (read-only); HLD, LLD, System_Design, Final_Tech_Stack living (ADR-11)
│   ├── FRONTEND_DESIGN_SPEC.md      # exists: light-theme frontend design specification (implemented in Phase 12)
│   └── README.md                    # documentation index (not frozen)
├── backend/                         # exists: Python code (`module-root` in pyproject.toml)
│   └── app/
│       ├── __init__.py                  # exists
│       ├── cli.py                       # exists: Typer app with `db upgrade` and `db seed`; the other commands of docs/LLD.md section 13 are planned
│       ├── database.py                  # exists (Phase 01): engine, session_scope, Alembic helpers
│       ├── models.py                    # exists (Phase 01): 17 SQLAlchemy models
│       ├── seed_data/                   # exists: seed.sql (Phase 01, LLD Appendix B), reference.json (Phase 10, vendor master and accounting entries for --reference)
│       ├── config.py                    # exists: pydantic-settings; the only place that reads the environment
│       ├── logging_config.py            # exists: structured JSON logging
│       ├── agents/                      # nexus, docuvision, reconex, sentrix, taxora, auditra
│       ├── graph/                       # exists (Phase 08): state, nodes, edges, builder, checkpointing, retry_policy
│       ├── llm/                         # exists (Phase 09): base (LLMClient), validation, fake, logged, euri (chat adapter, vision refused; ADR-14, ADR-16), stats (in-process call counters)
│       ├── extraction/                  # pymupdf_extractor, pdfplumber_extractor, vision, statement and invoice parsers
│       ├── domain/                      # normalization, categorization, matching, duplicates, overpayment, anomalies, tax
│       ├── tools/                       # the eight mandatory tools (no payment/refund tool)
│       ├── schemas/                     # Pydantic models
│       ├── repositories/                # SQLAlchemy; all SQL lives here
│       ├── services/                    # audit-run, ingestion, review (review.py exists, Phase 07)
│       └── reporting/                   # exists (Phase 07, v2 in Phase 14): data.py, narrative.py, csv_report.py, pdf_report.py, xlsx_report.py, charts.py, labels.py, interpretation.py; domain/exposure.py; services/actions.py and repositories/actions.py (finding actions, migration 0004); docs/plans/ (assessment, Part A design)
│       ├── evaluation/                  # exists (Phase 16, ADR-18): harness (confusion matrix, precision, recall, F1, INSUFFICIENT_DATA), datasets (synthetic vendor-name pairs); docs/ML_GOVERNANCE.md
│       └── metrics/                     # exists (Phase 15, ADR-17): definitions, calculations, collector, alerts, prometheus, catalogue_doc; repositories/metrics.py; GET /api/v1/metrics; docs/METRIC_CATALOGUE.md, METRICS_AND_EVALUATION.md, OBSERVABILITY_ARCHITECTURE.md
├── data/                            # skeleton: local inputs, git-ignored apart from .gitkeep
├── reports/                         # skeleton: generated output, git-ignored apart from .gitkeep
└── tests/                           # conftest.py; 45 tests (Phase 00 and Phase 01)
    ├── unit/                        # config, logging, domain rules, docuvision, anomalies, taxora, no-float guard
    ├── integration/                 # persistence, reconciliation, sentrix, auditra, graph (T-18), cli, dependency smoke (T-26); graph_runner.py, supplied_load.py
    ├── graph/   oracle/             # empty (graph tests: integration/test_graph.py; oracle: integration/test_oracle.py)
    └── fixtures/malformed/          # generated malformed PDFs
```

## 2. Package dependency direction

Lower layers never import upper layers. `domain/` holds all financial logic and imports neither agents, graph nor LLM code.

**Allowed dependency direction between packages**

```mermaid
flowchart TD
  cli --> services
  services --> graph
  graph --> agents
  agents --> tools
  agents --> llm
  tools --> domain
  tools --> repositories
  domain --> schemas
  repositories --> PG[(PostgreSQL)]
  services --> reporting
  reporting --> repositories
  llm -.-> schemas
```

## 3. Copy in the portfolio repository

A copy of this project (without `.git/`, `.venv/`, caches and `settings.local.json`) sits in the owner's `ai-engineering-portfolio` repository as `06_LedgerLens-AI/`. It was synced on 06 December 2026, is not committed or pushed, and this folder remains the working copy; re-sync it after changes.

## 4. Status of top-level items

| Item | Status |
|---|---|
| `CLAUDE.md`, `.claude/`, `adr/`, `.gitignore`, `.env.example`, `docker-compose.yml`, `material/`, `docs/` | exists (BRD and PRD in `docs/` are frozen, the other four design documents are living (ADR-11); ADR-01..09 and 11 accepted) |
| `MEMORY.md`, `README.md`, `Project_Tree.md`, `PLAN.md`, `TASK_TRACKER.md`, `assets/branding/` | exists |
| `.git/` | exists, no commits yet |
| `.venv/` | local, git-ignored |
| `pyproject.toml`, `uv.lock`, `.python-version`, `backend/app/__init__.py`, `backend/app/cli.py` | exists (project initialised; `cli.py` holds the `db` commands) |
| `backend/app/extraction/`, `agents/docuvision.py`, `tools/bank_statement.py`, `tools/invoice_extraction.py`, `services/ingestion.py`, `tests/fixtures/pdf_factory.py` | exist and are tested (Phase 03) |
| `backend/app/tools/{database_loader,transaction_matching,record_mapping}.py`, `agents/reconex.py`, `tests/integration/test_reconciliation.py` | exist and are tested (Phase 04) |
| `backend/app/domain/anomalies.py`, `agents/{sentrix,taxora}.py`, `tools/{duplicate_detection,suspicious_transaction,tax_calculation}.py` | exist and are tested (Phases 05-06) |
| `internal/Phase0` ... `internal/PhaseN` (one folder per phase, four .md files each: explainer, system-design evolution, infra evolution, interview Q&A; Phases 00-06 exist) | exists |
| `backend/app/domain/` (money, similarity, normalization, categorization, matching, duplicates, overpayment, tax, validators), `backend/app/schemas/` (enums, common, records, findings, llm), `tests/fixtures/supplied_data.py` | exist and are tested (Phase 02) |
| `alembic.ini`, `alembic/`, `backend/app/` (`database.py`, `models.py`, `domain/idempotency.py`, `repositories/`, `graph/checkpointing.py`, `services/db_admin.py`), `tests/` | exist and are tested (Phase 01) |
| `data/`, `reports/`, other `backend/app/` sub-packages | `data/` and `reports/` are empty until Phase 07 and 10; The api package (routes, schemas, errors, deps, limits, main) exists since Phase 11 (`limits.py` is the stream-time request-size cap); `domain/errors.py` holds `NotFound` and `RuleViolation`, the only errors the API maps to 404 and 409, with `services/queries.py`; `docs/API_CONTRACT.md` documents it. Phases 02-06 modules (domain, schemas, extraction, tools, DOCUVISION/RECONEX/SENTRIX/TAXORA agents) exist. `tests/integration/supplied_load.py` loads the supplied PDFs. ADR-12 is in `adr/` |

---

**End of Project Tree — LedgerLens AI**
