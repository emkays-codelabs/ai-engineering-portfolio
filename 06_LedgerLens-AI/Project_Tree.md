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
├── PLAN.md                          # exists: 10-phase implementation roadmap (Phases 00-10)
├── TASK_TRACKER.md                  # exists: task-level tracking for PLAN.md
├── adr/                             # exists: architecture decision records ADR-01..ADR-09 (README.md index)
├── MEMORY.md                        # exists: durable project decisions
├── README.md                        # exists: overview, diagrams, quick start, glossary
├── pyproject.toml                   # exists: name `ledgerlens`, requires-python >=3.12,<3.13, script `ledgerlens = "app.cli:app"`, uv_build (module-root `backend`)
├── uv.lock                          # exists: committed
├── .python-version                  # exists: 3.12
├── .venv/                           # local environment, git-ignored
├── docker-compose.yml               # exists: PostgreSQL 17 service (host port 5433), healthcheck, named volume
├── alembic.ini                      # skeleton (repository root; not configured)
├── alembic/                         # skeleton (repository root)
│   └── versions/                    # baseline_migration.py skeleton; mirrors docs/LLD.md Appendix A in Phase 01
├── material/                        # exists, read-only source pack
│   ├── Client Requirements Document.pdf
│   ├── 02_Synthetic_Bank_Statement.pdf
│   ├── 03_Synthetic_Vendor_Invoices.pdf
│   ├── 04_database_schema_and_seed.sql
│   └── README.txt
├── docs/                            # exists: Markdown only
│   ├── BRD.md   PRD.md   HLD.md   LLD.md   System_Design.md   Final_Tech_Stack.md   # frozen baseline, read-only
│   └── README.md                    # documentation index (not frozen)
├── backend/                         # exists: Python code (`module-root` in pyproject.toml)
│   └── app/
│       ├── __init__.py                  # exists
│       ├── cli.py                       # exists: placeholder Typer app (`--help` only); commands in docs/LLD.md section 13 are planned
│       ├── config.py                    # pydantic-settings; the only place that reads the environment
│       ├── agents/                      # nexus, docuvision, reconex, sentrix, taxora, auditra
│       ├── graph/                       # state, nodes, edges, builder, checkpointing, retry_policy
│       ├── llm/                         # base (LLMClient), fake (FakeLLMClient), euri (EuriLLMClient, after verification)
│       ├── extraction/                  # pymupdf_extractor, pdfplumber_extractor, vision, statement and invoice parsers
│       ├── domain/                      # normalization, categorization, matching, duplicates, overpayment, anomalies, tax
│       ├── tools/                       # the eight mandatory tools (no payment/refund tool)
│       ├── schemas/                     # Pydantic models
│       ├── repositories/                # SQLAlchemy; all SQL lives here
│       ├── services/                    # audit-run, ingestion, review
│       └── reporting/                   # CSV and PDF
├── data/                            # skeleton: local inputs, git-ignored apart from .gitkeep
├── reports/                         # skeleton: generated output, git-ignored apart from .gitkeep
└── tests/                           # skeleton (repository root; no tests yet)
    ├── unit/   integration/   graph/   oracle/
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
| `CLAUDE.md`, `.claude/`, `adr/`, `.gitignore`, `.env.example`, `docker-compose.yml`, `material/`, `docs/` | exists (the six design documents in `docs/` are frozen; ADR-01..09 accepted) |
| `MEMORY.md`, `README.md`, `Project_Tree.md`, `PLAN.md`, `TASK_TRACKER.md` | exists |
| `.git/` | exists, no commits yet |
| `.venv/` | local, git-ignored |
| `pyproject.toml`, `uv.lock`, `.python-version`, `backend/app/__init__.py`, `backend/app/cli.py` | exists (project initialised; `cli.py` is a placeholder) |
| `alembic.ini`, `alembic/`, `tests/`, `data/`, `reports/`, `backend/app/` sub-packages | empty skeletons (docstring-only modules, `.gitkeep`); no implementation has started |

---

**End of Project Tree — LedgerLens AI**
