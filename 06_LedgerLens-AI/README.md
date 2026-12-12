<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/branding/ledgerlens-logo-dark.png">
    <img src="assets/branding/ledgerlens-logo.png" alt="LedgerLens AI logo" width="560">
  </picture>
</p>

# LedgerLens AI

**Autonomous Financial Intelligence & Audit Platform**
**By [Saffronyx.in](https://saffronyx.in)** — *Designing Intelligent Systems That Last.*

Brand assets and usage rules: [`assets/branding/README.md`](assets/branding/README.md).

LedgerLens AI ingests a bank statement and vendor invoices, validates the extracted records, stores them in PostgreSQL, reconciles payments against invoices, detects exceptions and produces an evidence-backed audit report. Calculations are deterministic code and SQL; AI only interprets and explains; a human approves every material outcome.

> **Status: Phases 00 and 01 complete; no agent or workflow logic yet. Roadmap: Phases 00–10 core system, 11 FastAPI API, 12 React frontend, 13 integration and testing (`PLAN.md`).** There is configuration, logging, the PostgreSQL schema (Alembic baseline, 17 tables), repositories, the seed loader and 45 passing tests, but no extraction, matching, agent or workflow. Nothing below claims that code runs unless it says so. All data is synthetic (fictional company *Northwind Learning Labs Pvt. Ltd.*) and for education only. It is not a production financial or tax system.

## Table of contents

1. [Overview](#1-overview)
2. [Key features](#2-key-features)
3. [Architecture](#3-architecture)
4. [The six agents](#4-the-six-agents)
5. [LangGraph workflow](#5-langgraph-workflow)
6. [Extraction and validation](#6-extraction-and-validation)
7. [Reconciliation: cascade and bounded retry](#7-reconciliation-cascade-and-bounded-retry)
8. [Human-in-the-loop](#8-human-in-the-loop)
9. [Data model](#9-data-model)
10. [Technology stack](#10-technology-stack)
11. [Quick start](#11-quick-start)
12. [Docker commands](#12-docker-commands)
13. [Configuration and EURI](#13-configuration-and-euri)
14. [Expected findings (test oracle)](#14-expected-findings-test-oracle)
15. [Testing](#15-testing)
16. [Status and roadmap](#16-status-and-roadmap)
17. [Repository structure](#17-repository-structure)
18. [Documentation](#18-documentation)
19. [Security and governance](#19-security-and-governance)
20. [Contributing](#20-contributing)
21. [Glossary](#21-glossary)

## 1. Overview

**Problem.** Comparing bank statements, invoices and ledger entries by hand is slow and inconsistent. Duplicate-looking payments, overpayments, partial payments, unpaid invoices, unmatched debits and tax differences are easy to miss and hard to trace to evidence.

**Approach.** An auditable workflow: extract, validate, load, reconcile, investigate, analyse tax and anomalies, review, report. Every finding links to its source document, page and record.

**System context**

```mermaid
flowchart LR
  BS[Bank statement PDF] --> LL
  INV[Vendor invoice PDF] --> LL
  GL[(Accounting entries)] --> LL
  LL["LedgerLens AI: extract, validate, reconcile, detect"] --> RPT["Audit report: PDF, XLSX and CSV"]
  LL --> RV[Human review queue]
  RV -->|decisions| LL
```

[Back to top](#ledgerlens-ai)

## 2. Key features

- Deterministic matching and arithmetic with Python `Decimal` and PostgreSQL `NUMERIC(18,2)`; no floating point for money.
- Page-level evidence on every extracted record and every finding.
- A matching cascade (one deterministic pass) kept separate from a bounded retry (changed parameters, no-progress detection).
- Duplicate *candidates*, overpayments, partial payments, unpaid invoices, unmatched debits and tax differences, each a distinct finding.
- Non-invoice items (customer receipts, GST payments, bank charges) categorised, not raised as exceptions.
- Human review with durable interrupt and resume from PostgreSQL checkpoints.
- Idempotent reruns: exception fingerprints and unique source keys.
- Full-stack: FastAPI API and React frontend (planned, Phases 11–12), CLI as an optional utility. No payment, refund or ledger-changing capability exists.

[Back to top](#ledgerlens-ai)

## 3. Architecture

**Layered architecture**

```mermaid
flowchart TD
  U[User or auditor] --> CLI[Typer CLI]
  CLI --> RUN[Audit run service]
  RUN --> LG["LangGraph workflow + PostgreSQL checkpointer"]
  LG --> AG["Six agents: NEXUS, DOCUVISION, RECONEX, SENTRIX, TAXORA, AUDITRA"]
  AG --> SV["Deterministic services: extraction, validation, matching, exceptions, tax"]
  AG -.->|optional, advisory| LLM["LLMClient: EURI or Fake"]
  SV --> DB[(PostgreSQL)]
  SV --> FS[(Local file storage)]
  DB --> RP["Report service: PDF + XLSX + CSV"]
```

Design principles: deterministic calculation, evidence-backed conclusions, human control, explicit uncertainty, idempotency, bounded retries, auditability, modularity, untrusted document content. Details: [`docs/HLD.md`](docs/HLD.md), [`docs/System_Design.md`](docs/System_Design.md).

**Deployment (local development)**

```mermaid
flowchart LR
  subgraph Host["Developer machine"]
    UV["uv + .venv, Python 3.12.x"] --> APP["ledgerlens CLI (db commands)"]
    APP -->|"127.0.0.1:5433"| PG
    APP --> FILES["data/ and reports/ (git-ignored)"]
  end
  subgraph Docker["Docker Compose"]
    PG[("PostgreSQL 17: ledgerlens, ledgerlens_test")]
  end
  APP -.->|"optional, off by default"| EURI["EURI API (unverified)"]
```

[Back to top](#ledgerlens-ai)

## 4. The six agents

Exactly six logical agents. They are responsibilities, not a requirement that each calls an LLM. Report generation is a service, not a seventh agent.

**Agents and the nodes they own**

```mermaid
flowchart LR
  subgraph NEXUS
    intake_node
    retry_decision_node
    human_review_node
    completion_node
  end
  subgraph DOCUVISION
    extraction_node
    validation_node
    repair_node
  end
  subgraph RECONEX
    reconciliation_node
    investigation_node
  end
  SENTRIX --- anomaly_analysis_node
  TAXORA --- tax_analysis_node
  AUDITRA --- audit_review_node
  database_load_node["database_load_node (service)"]
  report_generation_node["report_generation_node (service)"]
```

| Agent | Role |
|---|---|
| NEXUS | Supervisor: routing, retry bounds, review gates |
| DOCUVISION | Document intelligence: extraction, validation, repair |
| RECONEX | Reconciliation: matching cascade, bounded investigation |
| SENTRIX | Fraud and anomaly detection: duplicates, overpayments, suspicion rules |
| TAXORA | Tax intelligence: invoice GST versus booked tax |
| AUDITRA | Audit review: evidence completeness, narratives, review queue |

[Back to top](#ledgerlens-ai)

## 5. LangGraph workflow

Fourteen canonical nodes and two bounded cycles. Routing is decided only by deterministic edge functions; an LLM never chooses the next node. The canonical definition, with the full edge table, is `docs/LLD.md` section 4.

```mermaid
flowchart TD
  S([Start]) --> intake_node
  intake_node --> extraction_node
  extraction_node --> validation_node
  validation_node -->|valid| database_load_node
  validation_node -->|"invalid, repairable, budget left"| repair_node
  repair_node -->|"cycle 1: different strategy"| extraction_node
  validation_node -->|"exhausted or unrepairable"| human_review_node
  database_load_node --> reconciliation_node
  reconciliation_node --> retry_decision_node
  retry_decision_node -->|"unresolved, budget left, progress"| investigation_node
  investigation_node -->|"cycle 2: changed parameters"| reconciliation_node
  retry_decision_node -->|"resolved, exhausted or no progress"| tax_analysis_node
  tax_analysis_node --> anomaly_analysis_node
  anomaly_analysis_node --> audit_review_node
  audit_review_node -->|"HIGH finding or pending candidate"| human_review_node
  audit_review_node -->|"no high-risk"| report_generation_node
  human_review_node -->|"approved or rejected"| report_generation_node
  human_review_node -->|"corrected records"| validation_node
  human_review_node -->|"more evidence, bounded"| investigation_node
  human_review_node -->|abort| completion_node
  report_generation_node --> completion_node
  completion_node --> E([End])
```

A terminal error in any node goes to `completion_node` with status `FAILED` (omitted from the diagram for readability).

[Back to top](#ledgerlens-ai)

## 6. Extraction and validation

**Extraction and validation flow**

```mermaid
flowchart TD
  PDF[PDF file] --> A0["Attempt 0: PyMuPDF embedded text"]
  A0 --> V{"Pydantic and Decimal checks pass?"}
  V -->|yes| LOAD[Load to PostgreSQL]
  V -->|no| A1["Attempt 1: pdfplumber"]
  A1 --> V2{Pass?}
  V2 -->|yes| LOAD
  V2 -->|no| A2["Attempt 2: EURI Vision, only if enabled and page is scanned"]
  A2 --> V3{Pass?}
  V3 -->|yes| LOAD
  V3 -->|no| HR[Human review or abort]
```

Checks: required fields, non-negative amounts, direction DR/CR, invoice `taxable + CGST + SGST = total`, statement `opening + credits − debits = closing` (on the supplied statement: 500,000.00 + 59,000.00 − 537,790.00 = 21,210.00). Model output is untrusted and must also pass source-evidence validation.

[Back to top](#ledgerlens-ai)

## 7. Reconciliation: cascade and bounded retry

These are two different mechanisms and are never conflated.

**Matching cascade (one deterministic pass, per transaction)**

```mermaid
flowchart TD
  T[Bank transaction] --> C{Category}
  C -->|"CUSTOMER_RECEIPT, GST_STATUTORY_PAYMENT, BANK_CHARGE"| N["NON_INVOICE match row, no exception"]
  C -->|"OTHER debit"| UV[UNKNOWN_VENDOR_OR_REFERENCE]
  C -->|VENDOR_PAYMENT| G{"Direction DR and vendor consistent?"}
  G --> S1{"Stage 1-2: reference matches an invoice?"}
  S1 -->|"invoice already fully covered"| R[REF_SURPLUS]
  S1 -->|"amount equals remaining balance"| E[EXACT_REF_AMOUNT]
  S1 -->|"amount below remaining balance"| P[PARTIAL_REF]
  S1 -->|"no usable reference"| S3{"Stage 3: vendor + amount + date window"}
  S3 -->|match| V[VENDOR_AMOUNT_WINDOW]
  S3 -->|none| S4{"Stage 4: fuzzy candidate?"}
  S4 -->|yes| F["FUZZY_CANDIDATE, review pending"]
  S4 -->|no| X["UNMATCHED, then UNMATCHED_BANK_DEBIT"]
```

**Bounded retry loop**

```mermaid
flowchart LR
  A0["Attempt 0: initial cascade"] --> D{"Unresolved set U empty?"}
  D -->|yes| R[RESOLVED]
  D -->|no| H{"Budget left and result_hash changed?"}
  H -->|no| X["EXHAUSTED or NO_PROGRESS: carry findings forward, escalate to human review"]
  H -->|yes| I["investigation_node: apply next parameters"]
  I --> A1["Re-run cascade as attempt n+1"]
  A1 --> D
```

Rules: amount alone never matches; debit and credit are never interchangeable; a retry never auto-confirms a match; human review is a routing outcome, not a retry; downstream rules read only the latest attempt. On the supplied data the retry runs once and exits `NO_PROGRESS`. Full rules: `docs/LLD.md` section 5.

[Back to top](#ledgerlens-ai)

## 8. Human-in-the-loop

High-risk findings pause the graph at `human_review_node`. The process may exit; a reviewer records a decision (reviewer identity required); a new process resumes the same `thread_id` from the PostgreSQL checkpoint.

```mermaid
sequenceDiagram
  actor Rev as Reviewer
  participant CLI
  participant G as LangGraph
  participant PG as PostgreSQL
  CLI->>G: run (thread_id = run_id)
  G->>PG: write findings and review items
  G->>PG: checkpoint, status WAITING_FOR_REVIEW
  G-->>CLI: interrupt
  Note over CLI: process exits
  Rev->>CLI: review submit (decision, reviewer)
  CLI->>PG: append review_decisions
  CLI->>G: resume (new process, same thread_id)
  G->>PG: load checkpoint
  G->>PG: idempotent writes, report artifacts
  G-->>CLI: COMPLETED or COMPLETED_WITH_OPEN_ITEMS
```

Decisions: `APPROVE`, `REJECT`, `REQUEST_MORE_EVIDENCE`, `CORRECT`, `ABORT`. The system never moves money and never changes a ledger on its own.

[Back to top](#ledgerlens-ai)

## 9. Data model

PostgreSQL, 17 tables in three groups (source and ledger; runs, matching and workflow; findings and review). LangGraph checkpoint tables live in a separate `langgraph` schema. The full DDL and seed are in `docs/LLD.md` Appendices A and B; the full ER diagram is in `docs/LLD.md` section 10.

```mermaid
erDiagram
  VENDORS ||--o{ INVOICES : issues
  INVOICES ||--o{ ACCOUNTING_ENTRIES : booked_as
  BANK_STATEMENTS ||--o{ BANK_TRANSACTIONS : contains
  AUDIT_RUNS ||--o{ RECONCILIATION_RUNS : attempts
  RECONCILIATION_RUNS ||--o{ RECONCILIATION_MATCHES : produces
  BANK_TRANSACTIONS ||--o{ RECONCILIATION_MATCHES : matched
  INVOICES |o--o{ RECONCILIATION_MATCHES : receives
  AUDIT_RUNS ||--o{ AUDIT_EXCEPTIONS : first_last_seen
  AUDIT_EXCEPTIONS ||--o{ EXCEPTION_SOURCES : links
  AUDIT_EXCEPTIONS ||--o{ EXCEPTION_HISTORY : history
  AUDIT_RUNS ||--o{ REVIEW_DECISIONS : records
```

Idempotency: unique source keys, per-attempt reconciliation rows, exception fingerprints, append-only history.

[Back to top](#ledgerlens-ai)

## 10. Technology stack

| Layer | Choice | Status |
|---|---|---|
| Language | Python 3.12.x (`>=3.12,<3.13`) | Decided; ad hoc dependency smoke test passed on 3.12.12 |
| Package manager | uv (`pyproject.toml`, `uv.lock`, `.venv`) | Decided |
| Orchestration | LangGraph 1.x; LangChain 1.x where useful | Decided |
| Checkpointing | `langgraph-checkpoint-postgres` | Decided; resume in the `langgraph` schema shown by the smoke test |
| Database | PostgreSQL, SQLAlchemy 2, Alembic, psycopg 3 | Decided; image tag `postgres:17` provisional |
| Validation / config | Pydantic 2, pydantic-settings, python-dotenv | Decided |
| PDF extraction | PyMuPDF primary, pdfplumber fallback | Decided |
| Money | `Decimal`, `NUMERIC(18,2)` | Decided |
| Reporting | pandas, ReportLab (PDF), openpyxl (XLSX), CSV (ADR-15) | Decided |
| CLI | Typer | Decided |
| Tests | pytest with a PostgreSQL test database | Decided |
| Infrastructure | Docker Compose | Decided |
| Similarity | RapidFuzz `ratio` and `token_sort_ratio` (ADR-18); evaluation harness on a synthetic set | Review candidates only |
| LLM | Project-owned `LLMClient`; `FakeLLMClient` for tests; EURI chat adapter (ADR-16) when enabled and keyed | EURI chat built, not verified live; vision refused |

Not in scope: RAG, vector search, embeddings, SQLite, extra agents, payment execution, login and roles (future). The FastAPI API and React frontend are planned (ADR-10, Phases 11–12). Full detail (baseline written before ADR-10): [`docs/Final_Tech_Stack.md`](docs/Final_Tech_Stack.md).

[Back to top](#ledgerlens-ai)

## 11. Quick start

**What works today:** the PostgreSQL container, `uv sync`, settings and logging, `uv run ledgerlens db upgrade` (Alembic migrations plus the checkpoint tables), `uv run ledgerlens db seed` (the supplied seed, idempotent), the repositories, the typed schemas and the pure domain rules (matching cascade, duplicates, overpayment, tax, validators; Phase 02), PDF extraction with validation and bounded repair (Phase 03), loading and reconciling records in PostgreSQL with a bounded retry (Phase 04), exception detection (overpayment, duplicates, partial, unpaid, unmatched, tax mismatch; Phases 05-06), AUDITRA review (ranking, evidence check, review queue), human decisions that alone resolve a finding, and CSV and PDF audit reports (Phase 07), and the 14-node LangGraph workflow with PostgreSQL checkpoints, interrupt and resume, and the `run`, `status`, `review`, `resume` and `report` commands (Phase 08), and the tests. The REST API (`/api/v1`, Phase 11), the React web app (Phase 12) and the integration, security and Docker checks (Phase 13) work too. **Not verified:** EURI chat, vision and PDF capabilities (they need your key and a controlled test; the adapter refuses until then).

Windows PowerShell, from the repository root:

```powershell
# Works today (verified 06 December 2026): PostgreSQL and the Python environment
Copy-Item .env.example .env            # then edit .env and set POSTGRES_PASSWORD (and the passwords in the URLs)
docker compose up -d
docker compose ps                       # wait for STATUS "healthy"
docker compose exec postgres createdb -U ledgerlens ledgerlens_test    # once
uv python install 3.12                  # only if Python 3.12 is missing
uv sync
uv run ledgerlens --help                # db, run, status, resume, review, report
uv run python -m pytest -q              # the full suite (needs the container running)
```

### Demo in one command (Docker)

```powershell
Copy-Item .env.example .env            # set POSTGRES_PASSWORD (URL-safe: no @ / : ? #)
docker compose up -d --build           # PostgreSQL, one-shot migrations, the API and the web app
```

Open **http://127.0.0.1:8080**, enter a reviewer name, go to **Audit Runs**, choose `material/02_Synthetic_Bank_Statement.pdf` and `material/03_Synthetic_Vendor_Invoices.pdf`, and start the run. The 8 expected findings appear, including the INV-106 tax difference of 1,000.00. Record a decision for each under **Human Review**, press **Continue run** on Audit Runs, then download the CSV and PDF under **Reports**. The API is at http://127.0.0.1:8001 (`/docs` for the OpenAPI page). All ports are bound to 127.0.0.1; there is no login.

Without Docker for the app: `uv run ledgerlens serve` (API on 127.0.0.1:8000) and, in `frontend/`, `npm install` then `npm run dev` (http://127.0.0.1:5173). See `frontend/README.md`.

```powershell
# The audit workflow from the command line (Phase 08 onward). --reference supplies the vendor master and the booked
# accounting entries that the PDFs do not contain (open decision D-10); the file below holds the
# supplied seed values. Pass the same --reference to status and resume.
uv run ledgerlens db upgrade
uv run ledgerlens run --statement material/02_Synthetic_Bank_Statement.pdf `
    --invoices material/03_Synthetic_Vendor_Invoices.pdf --period-start 2026-04-01 --period-end 2026-04-30 `
    --reference backend/app/seed_data/reference.json
uv run ledgerlens status <run_id> --reference backend/app/seed_data/reference.json
uv run ledgerlens review list <run_id>
uv run ledgerlens review submit <run_id> --item EXCEPTION:<id> --decision APPROVE --reviewer "<name>"
uv run ledgerlens resume <run_id> --reference backend/app/seed_data/reference.json
uv run ledgerlens report <run_id> --format csv,pdf
```


Note: `.env` is git-ignored and must never be committed. The test database `ledgerlens_test` is not created automatically, hence the `createdb` line. Always connect to `127.0.0.1`, not `localhost` (about 8 seconds slower per connection on the development machine).

[Back to top](#ledgerlens-ai)

## 12. Docker commands

Service `postgres` (`postgres:17`, container `ledgerlens-postgres`), bound to `127.0.0.1:5433`, named volume `ledgerlens_pgdata`, healthcheck `pg_isready`. Port 5433 avoids a clash with other local PostgreSQL containers on 5432.

| Purpose | Command | Notes |
|---|---|---|
| Start in the background | `docker compose up -d` | Needs `POSTGRES_PASSWORD` in `.env` |
| Show status / health | `docker compose ps` | Expect `healthy` |
| Follow logs | `docker compose logs -f postgres` | |
| Open `psql` | `docker compose exec postgres psql -U ledgerlens -d ledgerlens` | Verified 06 Dec 2026 (`exec -T`) |
| Create the test database | `docker compose exec postgres createdb -U ledgerlens ledgerlens_test` | Verified 06 Dec 2026; run once |
| Stop, keep data | `docker compose stop` | Data stays in the volume |
| Remove container, keep data | `docker compose down` | Volume `ledgerlens_pgdata` survives |
| **Delete all data** | `docker compose down -v` | **Destroys the database volume. Irreversible.** |
| Backup | `docker compose exec -T postgres pg_dump -U ledgerlens -Fc ledgerlens > backup.dump` | Verified 06 Dec 2026 on `ledgerlens_test` from Git Bash; PowerShell `>` re-encodes binary, so run it in Git Bash or cmd. `backups/` is git-ignored |
| Restore | `docker compose exec -T postgres createdb -U ledgerlens ledgerlens_restore` then `docker compose exec -T postgres pg_restore -U ledgerlens -d ledgerlens_restore < backup.dump` | Verified 06 Dec 2026 (exit 0); restore into a new database, never over a live one |

The current compose file reached `healthy` on 06 December 2026.

[Back to top](#ledgerlens-ai)

## 13. Configuration and EURI

Copy `.env.example` to `.env`. Placeholders only are committed. Main keys: `POSTGRES_*`, `LEDGERLENS_DB_PORT`, `DATABASE_URL`, `TEST_DATABASE_URL`, `DATA_DIR`, `REPORTS_DIR`, `LOG_LEVEL`, `LLM_ENABLED=false`, `EURI_VISION_ENABLED=false`, `EURI_API_KEY`, `EURI_BASE_URL`, `EURI_MODEL_*`. Thresholds (date window, retry bounds, tolerances) are configuration with uncalibrated defaults in `docs/LLD.md` section 2. The whole pipeline must work with `LLM_ENABLED=false`.

**EURI (Euron's API gateway) is optional and sits behind `LLMClient`.**

| Capability | Status |
|---|---|
| OpenAI Python SDK, base URL `https://api.euron.one/api/v1/euri`, `EURI_API_KEY` | Confirmed from a user-supplied example only |
| `client.images.generate()` with `euri-image-fast` | Confirmed from that example; **not used** by LedgerLens |
| Chat-completion endpoint and payload | **Unverified** |
| Model ids (`euri-vision`, `euri-chat-smart`, `euri-reasoning`, `euri-chat-fast`) | **Unverified** |
| Vision input format; direct PDF input; JSON mode; limits; pricing | **Unverified** |
| Official documentation page | Unavailable (the page returned only a title) |

No real EURI client is written until the verification checklist (`docs/Final_Tech_Stack.md` section 5.5) passes. An LLM never calculates, approves, confirms a match or chooses a route.

[Back to top](#ledgerlens-ai)

## 14. Expected findings (test oracle)

On the supplied data the system must discover exactly eight exceptions by logic, never by hardcoded ids (`docs/LLD.md` section 14).

| # | Type | Subject | Amount (₹) | Severity |
|---|---|---|---:|---|
| 1 | `OVERPAYMENT` | INV-101 (TXN-001, TXN-010, 16 days apart) | 118,000.00 | HIGH |
| 2 | `DUPLICATE_PAYMENT_CANDIDATE` | INV-101 | 118,000.00 | MEDIUM |
| 3 | `OVERPAYMENT` | INV-102 (TXN-002, TXN-003, same day) | 23,600.00 | HIGH |
| 4 | `DUPLICATE_PAYMENT_CANDIDATE` | INV-102 | 23,600.00 | HIGH |
| 5 | `PARTIAL_PAYMENT` | INV-103 (paid 59,000; outstanding 59,000) | 59,000.00 | MEDIUM |
| 6 | `UNMATCHED_BANK_DEBIT` | TXN-008 (not matched to INV-105 despite the equal amount) | 35,400.00 | HIGH |
| 7 | `UNPAID_INVOICE` | INV-107 | 29,500.00 | MEDIUM |
| 8 | `TAX_MISMATCH` | INV-106 (invoice GST 9,000 vs booked 8,000) | 1,000.00 | MEDIUM |

Categories, not exceptions: TXN-004 customer receipt, TXN-006 GST payment, TXN-009 bank charge.

[Back to top](#ledgerlens-ai)

## 15. Testing

27 tests are designed (`T-01` to `T-27`, `docs/LLD.md` section 15) covering extraction, malformed input, validation, balance, each match and exception type, guards, retry bounds, restart-safe resume, idempotent reruns, fake-LLM and invalid-LLM-response handling, the oracle, reports and the dependency smoke test. Database tests use a real PostgreSQL test database, never SQLite. **Only T-26 and the foundation tests have run (Phase 00).** An ad hoc smoke script (outside the repository) passed on Python 3.12.12: imports, `Decimal` round-trip, Alembic operations, `PostgresSaver` interrupt and cross-process resume in the `langgraph` schema, and PDF extraction (`docs/Final_Tech_Stack.md` section 8). T-26 is now a repository test (`tests/integration/test_dependency_smoke.py`) and passed on Python 3.12.

Commands: `uv run python -m pytest tests -q` (backend) and `cd frontend; npm run check` (type check, lint, Vitest, build). Result on 12 December 2026 (after Part C, ADR-18: RapidFuzz similarity and evaluation harness; Part B, ADR-17: metrics; ADR-16: EURI chat adapter): **354 backend tests passed** (unit tests, and integration tests on the PostgreSQL test database including a restart-safe resume in a separate process, the full oracle run, the API, the security checklist and an end-to-end journey over real HTTP) and **130 frontend tests passed** plus a Playwright browser journey (inside the backend count). T-01 to T-37 each have an executed result in `docs/LLD.md` section 15 (T-35 is a Playwright browser journey plus an HTTP journey).

[Back to top](#ledgerlens-ai)

## 16. Status and roadmap

Done: Phase 00 (settings, logging, pytest and ruff setup, T-26, test database, backup and restore checked), Phase 01 (Alembic baseline, models, repositories, idempotency keys, seed loader, checkpoint lifecycle, `db upgrade` and `db seed`), Dockerfiles for the frontend and the backend, documentation set (`docs/`: BRD and PRD frozen, design documents living, ADR-11), architecture decision records (`adr/`, ADR-01 to ADR-11 accepted (ADR-08 superseded)), working rules (`CLAUDE.md`, `.claude/`), local PostgreSQL compose file, environment template, and an initialised `uv` project.

Done as well: Phases 02-10 (domain, extraction, reconciliation, SENTRIX, TAXORA, AUDITRA and reports, the 14-node graph, the LLM layer with a refusing EURI adapter, and the oracle run). Phase 11 (REST API, `docs/API_CONTRACT.md`) and Phase 12 (React frontend on the live API) are done too. Phase 13 (end-to-end over HTTP, security checks, dependency audit, Docker) is done as well. Not done: EURI verification (needs a key), the owner's vector logo, calibration of numeric defaults, rendering check of the Mermaid diagrams.

The roadmap is in [`PLAN.md`](PLAN.md) (Phases 00-13) and task status is in [`TASK_TRACKER.md`](TASK_TRACKER.md). The staged roadmap below is the intended order:

```mermaid
flowchart LR
  F[Foundation: uv project, Alembic baseline, smoke test] --> X[Extraction and validation]
  X --> D[Deterministic engine: cascade, retry, exceptions, oracle]
  D --> W[Workflow: 14-node graph, checkpointing, resume]
  W --> L[LLM layer: LLMClient, FakeLLMClient, EURI after verification]
  L --> R[Reports and CLI]
  R --> H[Hardening, security review, document sync]
```

[Back to top](#ledgerlens-ai)

## 17. Repository structure

```text
LedgerLens AI/
├── CLAUDE.md            working rules for Claude Code
├── README.md            this file
├── MEMORY.md            durable project decisions and honest status
├── Project_Tree.md      planned structure of the full project
├── PLAN.md              implementation roadmap, Phases 00-13
├── TASK_TRACKER.md      task-level status for PLAN.md
├── .env.example         placeholders only (copy to .env; never commit .env)
├── .gitignore
├── .python-version      3.12
├── pyproject.toml       project `ledgerlens`, Python >=3.12,<3.13, uv_build
├── uv.lock
├── docker-compose.yml   PostgreSQL 17.12 (host port 5433), frontend, and a `backend` profile
├── backend/app/         Python package (config, logging, database, models, repositories, CLI `db` commands; domain, schemas, extraction, tools and the DOCUVISION, RECONEX, SENTRIX and TAXORA agents (Phases 02-06); AUDITRA, graph, llm, reporting and api are still skeletons)
├── backend/Dockerfile   backend image (Python 3.12, uv)
├── frontend/            React prototype with demo data (`npm run dev`) and its Dockerfile
├── assets/branding/     brand assets, source of truth (logo variants)
├── alembic.ini, alembic/  migrations: `env.py`, baseline `0001`, verbatim DDL in `alembic/sql/`
├── tests/               unit and integration tests (45 passing)
├── data/, reports/      git-ignored local inputs and generated output
├── .claude/             agents, rules, skills and a pre-commit hook
├── adr/                 architecture decision records ADR-01 to ADR-11
├── docs/                BRD, PRD (frozen), HLD, LLD, System_Design, Final_Tech_Stack (living) + README (Markdown only)
└── material/            read-only assignment pack (PDFs, seed SQL, README.txt)
```

Phases 00-12 are implemented and tested (276 Python tests, 56 frontend tests). The REST API (`ledgerlens serve`, `/api/v1`) is implemented in Phase 11; see [`Project_Tree.md`](Project_Tree.md).

[Back to top](#ledgerlens-ai)

## 18. Documentation

| Document | Purpose |
|---|---|
| [`docs/BRD.md`](docs/BRD.md) | Business requirements, scope, expected findings, acceptance |
| [`docs/PRD.md`](docs/PRD.md) | Product requirements, CLI journeys, requirement-to-test traceability |
| [`docs/HLD.md`](docs/HLD.md) | Architecture, agents, canonical workflow |
| [`docs/LLD.md`](docs/LLD.md) | **Canonical**: graph, cascade vs retry, PostgreSQL DDL and seed, oracle, tests |
| [`docs/System_Design.md`](docs/System_Design.md) | Consolidated system design |
| [`docs/Final_Tech_Stack.md`](docs/Final_Tech_Stack.md) | Technology decisions, uv, EURI verification status |
| [`adr/`](adr/README.md) | Architecture decision records |
| [`Project_Tree.md`](Project_Tree.md) | Repository structure |

Precedence: `material/` and `CLAUDE.md` rules, then `docs/` (`LLD.md` wins among them), then `adr/`, then `MEMORY.md`. Conflicts are reported, never silently resolved. The confirmed assignment brief is `material/Client Requirements Document.pdf`; `material/README.txt` cites a `01_Assignment_Brief.pdf` that is not in the repository, and equivalence is not assumed.

[Back to top](#ledgerlens-ai)

## 19. Security and governance

- Treat PDFs, extracted text and model output as untrusted; instructions inside documents are ignored.
- Never commit `.env`, keys or real financial data; `data/` and `reports/` are git-ignored.
- No payment, refund or ledger-mutation tool exists. Material exceptions need recorded human approval (reviewer identity, decision, timestamp, comment).
- Avoid logging full statements, invoices or credentials.
- `CLAUDE.md` is the governing rule set; `.claude/settings.json` denies reading secrets and destructive commands.

[Back to top](#ledgerlens-ai)

## 20. Contributing

1. Read `CLAUDE.md`, the relevant `docs/` sections and `adr/` first.
2. Use uv only. Keep layers separate (`Project_Tree.md`): SQL only in repositories, financial logic in `domain/`, no secrets in code.
3. Write the test first; trace it to a `T-nn` in `docs/LLD.md`. Never edit supplied or seed data to make a test pass.
4. Report exact commands and actual results; never claim a test or migration passed unless it ran.
5. Change an architecture decision by adding a new ADR that supersedes the old one, and update the affected docs and `MEMORY.md`.
6. Do not push, or open or merge pull requests, unless the owner asks.

[Back to top](#ledgerlens-ai)

## 21. Glossary

| Term | Meaning |
|---|---|
| **ADR** | Architecture decision record, in `adr/` |
| **Agent** | A logical responsibility (NEXUS, DOCUVISION, RECONEX, SENTRIX, TAXORA, AUDITRA), carried out by graph nodes and services |
| **Alembic** | Database migration tool |
| **Ambiguous match candidate** | A fuzzy candidate awaiting human review (`AMBIGUOUS_MATCH_CANDIDATE`) |
| **AUDITRA** | Audit-review agent: evidence completeness, narratives, review queue |
| **Bounded retry** | A limited re-run of reconciliation with changed parameters, with no-progress detection |
| **Cascade (matching)** | One deterministic pass through the matching strategies; not a retry |
| **Checkpoint** | LangGraph state saved in PostgreSQL so a run can resume |
| **CGST / SGST** | Central and State Goods and Services Tax components on an invoice |
| **DOCUVISION** | Document-intelligence agent: extraction, validation, repair |
| **Decimal** | Python exact decimal type used for all money |
| **Duplicate-payment candidate** | Repeated payment for the same invoice; a candidate, never confirmed fraud |
| **EURI** | Euron's API gateway for models (optional, mostly unverified) |
| **Exception** | A finding that needs attention (10 types, e.g. `OVERPAYMENT`) |
| **Fingerprint** | Hash that identifies one logical finding across reruns |
| **Fuzzy candidate** | A near match (`FUZZY_CANDIDATE`), never auto-confirmed |
| **Idempotency** | Rerunning creates no duplicate records |
| **Interrupt / resume** | Pausing the graph for human review and continuing later |
| **LangGraph** | Workflow orchestration library |
| **LLMClient** | Project-owned interface to any language model; `FakeLLMClient` is its test double |
| **Match type** | `EXACT_REF_AMOUNT`, `PARTIAL_REF`, `REF_SURPLUS`, `VENDOR_AMOUNT_WINDOW`, `FUZZY_CANDIDATE`, `NON_INVOICE`, `UNMATCHED` |
| **NEXUS** | Supervisor agent: routing, bounds, review gates |
| **No-progress** | Retry exit when the unresolved set's `result_hash` is unchanged |
| **Non-invoice item** | Receipt, GST payment or bank charge; a category, not an exception |
| **Oracle** | The expected findings on the supplied data (exactly eight exceptions) |
| **Overpayment** | Payments exceeding an invoice total; reported with the surplus |
| **Provenance** | Source file, page and record key kept with every record |
| **PyMuPDF / pdfplumber** | PDF text-extraction libraries (primary / fallback) |
| **RAG** | Retrieval-augmented generation; out of scope for the MVP |
| **RECONEX** | Reconciliation agent |
| **Result hash** | SHA-256 over the unresolved set, used for no-progress detection |
| **SENTRIX** | Fraud and anomaly agent |
| **Smoke test** | Check that the full dependency set works together on Python 3.12.x; passed ad hoc and as repository test T-26 on 06 Dec 2026 |
| **TAXORA** | Tax-intelligence agent |
| **`txn_category`** | `VENDOR_PAYMENT`, `CUSTOMER_RECEIPT`, `GST_STATUTORY_PAYMENT`, `BANK_CHARGE`, `OTHER` |
| **uv** | Python package and environment manager used by this project |
| **Unmatched debit** | A vendor debit with no confident match (`UNMATCHED_BANK_DEBIT`) |

[Back to top](#ledgerlens-ai)

---

*LedgerLens AI — By Saffronyx.in. Designing Intelligent Systems That Last.*
