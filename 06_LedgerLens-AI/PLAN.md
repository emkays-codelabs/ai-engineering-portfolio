# PLAN.md — LedgerLens AI implementation roadmap (Phases 00–13)

**Project:** LedgerLens AI — Autonomous Financial Intelligence & Audit Platform · **Brand:** By Saffronyx.in
**Status:** Approved roadmap (owner instruction, 06 December 2026); extended to Phases 11–13 by ADR-10 (full-stack product, same date). Task-level status lives in [`TASK_TRACKER.md`](TASK_TRACKER.md).
**Source of truth:** `material/` → frozen `docs/` (`LLD.md` canonical) → `adr/` → `MEMORY.md` → code (`CLAUDE.md` §1).
This plan orders the work the frozen documents define. ADR-10 supersedes their "CLI-first, no frontend or API" statements; no other requirement changes.

## 1. Principles

- Six agents only: NEXUS, DOCUVISION, RECONEX, SENTRIX, TAXORA, AUDITRA. Report generation is a service.
- Deterministic code and PostgreSQL calculate, match, persist and decide. An LLM may extract, explain and rank candidates; it never confirms a match, resolves an exception or approves a ledger change.
- `Decimal` in Python; `NUMERIC(18,2)` in PostgreSQL. PostgreSQL only; no SQLite.
- The matching cascade is one deterministic pass; a bounded retry is a separate execution with changed inputs; human review is a routing outcome.
- Full-stack product (ADR-10): the FastAPI API and React frontend are the primary interface; the CLI is an optional utility. Access control stays simple: a recorded reviewer name, API bound to `127.0.0.1`, no login system. The backend (Phases 00–10) is proven before the API and UI. No RAG, payment or refund execution. No financial logic in React; money crosses the API as decimal strings.
- Every phase ends only when its acceptance criteria pass. Record exact commands and results; never claim an unrun test as passed.

## 2. Phase map

| Phase | Name | Primary deliverable | Agent | Main requirements | Tests |
|---|---|---|---|---|---|
| 00 | Project Foundation | Working development foundation | – | BR-013, BR-017 | T-26 |
| 01 | Database & Persistence | Persistent database layer | – | BR-003, BR-004, BR-016, BR-017 | T-19 (persistence part) |
| 02 | Data Schemas & Financial Domain | Validated financial domain | – | BR-002, BR-005–BR-008, BR-014, BR-015 | T-04, T-05, T-06, T-23 and domain parts of T-07..T-16, T-22 |
| 03 | DOCUVISION | Structured bank and invoice data | DOCUVISION | BR-001, BR-002 | T-01, T-02, T-03, T-25 (extraction part) |
| 04 | RECONEX | Reconciliation engine | RECONEX | BR-005, BR-009 | T-07, T-08, T-09, T-13, T-14, T-22 |
| 05 | SENTRIX | Anomaly intelligence | SENTRIX | BR-006, BR-014 | T-10, T-11, T-12 |
| 06 | TAXORA | Tax intelligence engine | TAXORA | BR-007 | T-16 |
| 07 | AUDITRA & Reporting | Audit reporting engine | AUDITRA | BR-009, BR-010, BR-011 | T-27 |
| 08 | NEXUS | Autonomous workflow | NEXUS | BR-010, BR-012, BR-019, BR-020 | T-17, T-18, T-25 |
| 09 | EURI & System Integration | Integrated AI system | all | BR-018 | T-20, T-21 |
| 10 | Backend Validation & Demo | Validated core system (service and CLI level) | all | BR-009, BR-011, BR-013 | T-24 and T-01..T-27 |
| 11 | FastAPI & REST API | Documented `/api/v1` over the services | – | ADR-10 | T-28, T-29, T-30 |
| 12 | Frontend | React application on the design spec | – | ADR-10, design spec | T-31..T-34 |
| 13 | Integration & Testing | Validated full-stack product | all | ADR-10 | T-35, T-36, T-37 |

Dependencies are linear except where noted: 00 → 01 → 02 → {03, 04, 05, 06} → 07 → 08 → 09 → 10 → 11 → 12 → 13. Nothing in 11–13 starts before the oracle passes in Phase 10. Phases 03–06 depend on 02 and may start in any order, but they touch shared schemas, so run them in sequence unless the file scopes are independent.

### Interpretation of the roadmap against the frozen documents

The roadmap lists duplicate-payment and overpayment detection under RECONEX (Phase 04) and also under SENTRIX (Phase 05). The frozen documents assign them to SENTRIX (`PRD.md` §12: BR-006, BR-014 → SENTRIX; `LLD.md` §6–7). This plan resolves it without changing either:

- **Phase 02** writes the pure, deterministic rule functions (duplicate candidate, overpayment, outstanding balance, tax difference) so they are unit-tested before any agent exists.
- **Phase 04** produces the matches, partial payments and outstanding balances. Its output is the input of the later rules.
- **Phase 05** wires the duplicate and overpayment rules and the anomaly flags into SENTRIX, and creates the exceptions.

If the owner wants these moved, record it as an ADR first.

## 3. Phase 00 — Project Foundation

**Goal:** a reproducible, empty-but-runnable project that later phases build on.

**Scope**
1. Repository layout and git baseline (`backend/app/` packages, `tests/` and `alembic/` at the repository root, `data/`, `reports/`). The empty skeleton exists.
2. Python 3.12.x with uv and `.venv`; dependency set pinned in `uv.lock`.
3. Centralized configuration (`pydantic-settings`), logging setup and `.env.example`.
4. Docker Compose PostgreSQL 17 on host port 5433, a test database and a documented backup/restore.
5. Developer standards: pytest, ruff, coverage settings, test layout, conftest and the hook scripts.
6. T-26: the repository dependency smoke test.

**Status: complete on 06 December 2026** (see `TASK_TRACKER.md`).

**Already in place:** `uv` project, `pyproject.toml`, placeholder Typer CLI, Compose file, `.env.example`, `.gitignore`, `.claude/` rules, `CLAUDE.md`, frozen `docs/`, accepted `adr/`.

**Acceptance**
- `uv sync` succeeds on Python 3.12.x and `uv run ledgerlens --help` works.
- `docker compose up -d` reaches `healthy`; the application and test databases are reachable at `127.0.0.1:5433`.
- `Settings` loads from environment only, rejects a missing password and never prints a secret.
- `uv run python -m pytest -q` runs and T-26 passes (imports, `Decimal` round-trip, Alembic operations, `PostgresSaver` interrupt and cross-process resume in the `langgraph` schema).
- `ruff check` and `ruff format --check` are clean.

## 4. Phase 01 — Database & Persistence

**Goal:** the PostgreSQL schema from `LLD.md` Appendix A, owned by Alembic, with repositories.

**Status: complete on 12 December 2026** (see `TASK_TRACKER.md`).

**Scope:** SQLAlchemy 2 models for the 17 tables; Alembic baseline migration; seed loader that preserves the supplied values; repositories (documents, transactions, invoices, matches, exceptions, runs, review decisions, workflow events); idempotency keys and exception fingerprints; checkpoint tables in the `langgraph` schema with an explicit setup and lifecycle command; `ledgerlens db upgrade`.

**Acceptance:** `alembic upgrade head` on an empty database creates every object; the seed and the verification queries of `LLD.md` Appendix B match; a rerun of the loader leaves row counts unchanged; monetary columns are `NUMERIC(18,2)`; constraints reject a negative amount and an invalid direction. Tests use PostgreSQL only.

**Per-phase deliverables (owner rule, 12 Dec 2026):** at the end of every phase, besides the docs and root sync, write the four `internal/PhaseN/` files listed in `MEMORY.md` (plain-language explainer, system-design evolution, infra evolution, interview Q&A).

## 5. Phase 02 — Data Schemas & Financial Domain

**Goal:** typed models and pure deterministic rules with no I/O. *(Complete 12 Dec 2026: 83 tests pass, see TASK_TRACKER.)*

**Scope:** Pydantic models for transactions, invoices, statement headers, matches, exceptions, findings and `LLMClient` results; `Decimal` money helpers; name and reference normalization (`LLD.md` §5.1); transaction categorization (§5.2); the cascade strategies as pure functions (§5.3); duplicate-candidate scoring (§7); overpayment and outstanding balance (§6); tax difference (§8); statement-balance and invoice-total validators (§9).

**Acceptance:** the domain unit tests pass on the supplied values: INV-101 overpayment 118,000; INV-102 overpayment 23,600; INV-103 outstanding 59,000; INV-106 difference 1,000; statement balance 500,000 + 59,000 − 537,790 = 21,210; direction and vendor guards make amount-only matching impossible; no `float` appears in a financial path.

## 6. Phase 03 — DOCUVISION (document intelligence)

**Goal:** turn the supplied PDFs into validated, evidence-carrying records. *(Complete 12 Dec 2026: 119 tests pass, see TASK_TRACKER.)*

**Scope:** upload validation (extension, MIME type, size); PyMuPDF embedded-text extraction with pdfplumber fallback; bank statement and invoice parsers with page and evidence references; `read_bank_statement` and `extract_invoice_data` tools; validation and the bounded repair cycle; `PDF_PARSE_FAILED` handling; malformed fixtures. EURI Vision is not used here until Phase 09 verifies its input contract.

**Acceptance:** T-01 (12 transactions with pages), T-02 (7 invoices with tax fields), T-03 (malformed PDF recorded, no crash) and the extraction part of T-25 pass; embedded instructions in a PDF are ignored.

## 7. Phase 04 — RECONEX (reconciliation)

**Goal:** the deterministic reconciliation engine. *(Complete 12 Dec 2026: 141 tests pass, see TASK_TRACKER.)*

**Scope:** `load_records_to_db` and `match_transactions` tools; one cascade pass per attempt (`EXACT_REF_AMOUNT`, `PARTIAL_REF`, `REF_SURPLUS`, `VENDOR_AMOUNT_WINDOW`, `FUZZY_CANDIDATE`, `NON_INVOICE`, `UNMATCHED`); partial payments and outstanding balances; reconciliation run tracking; latest-attempt rule (`LLD.md` §5.4); idempotent rematch.

**Acceptance:** T-07, T-08, T-09, T-13, T-14 and T-22 pass: TXN-008 is not matched to INV-105 on amount; TXN-004 never matches an invoice; a fuzzy reference is never confirmed automatically; a rerun creates no duplicate match.

## 8. Phase 05 — SENTRIX (fraud and anomaly)

**Goal:** evidence-based exceptions from the reconciliation result. *(Complete 12 Dec 2026, see TASK_TRACKER.)*

**Scope:** `detect_duplicate_payments` and `flag_suspicious_transaction`; overpayment, unmatched-debit and unpaid-invoice exceptions with fingerprints and `exception_sources`; investigation evidence; severity and classification.

**Acceptance:** T-10, T-11, T-12 pass; INV-102 is HIGH (same day) and INV-101 MEDIUM (16 days); a duplicate candidate is never labelled fraud on its own; nothing is deleted or modified in the source records.

## 9. Phase 06 — TAXORA (tax intelligence)

**Goal:** tax comparison, accounting versus invoice. *(Complete 12 Dec 2026, see TASK_TRACKER.)*

**Scope:** `calculate_tax_difference`; CGST and SGST checks; taxable-plus-tax equals total; mismatch exception with sources.

**Acceptance:** T-16 passes: INV-106 differs by 1,000.00 (accounting 8,000 versus invoice 9,000) and the other six invoices tie.

## 10. Phase 07 — AUDITRA and reporting

**Goal:** audit findings, human review capture and reports.

**Scope:** finding classification and ranking; evidence traceability from finding to transaction, invoice, file and page; review decisions (reviewer name, decision, timestamp, comment; append-only); `generate_audit_report` producing CSV and PDF with Pandas and ReportLab; templated narrative that works with the LLM disabled.

**Acceptance:** T-27 passes: both artifacts exist and every finding lists its source ids; an exception cannot reach a resolved state without a recorded human decision.

## 11. Phase 08 — NEXUS (orchestration)

**Goal:** the LangGraph workflow of `LLD.md` §4, on PostgreSQL checkpoints.

**Scope:** graph state; the 14 canonical nodes; the conditional edges of §4.2 and no others; two bounded cycles (repair, retry); `retry_decision_node` with changed inputs and `result_hash` no-progress detection; `human_review_node` interrupt and resume; terminal failure routes to `completion_node` with status `FAILED`; the workflow is started by a service call (the API runs it as a background task in Phase 11; no worker, queue, Celery or Redis); CLI commands `db upgrade`, `run`, `status`, `review list`, `review submit`, `resume`, `report` as an optional utility over the same services; workflow events.

**Acceptance:** T-17 (the dataset exits `NO_PROGRESS` after one retry; a fixture exhausts the bound), T-18 (interrupt and resume after a process restart from the PostgreSQL checkpoint) and the repair part of T-25 pass; the code, diagram and documentation list the same nodes and edges.

## 12. Phase 09 — EURI and system integration

**Goal:** the optional AI layer, behind `LLMClient`.

**Scope:** verify, by official documentation or a controlled test, the EURI chat completion, vision input format, JSON-mode and model IDs; record the results in `docs` via an ADR (the documents are frozen); EURI provider adapter; `FakeLLMClient` including deliberately invalid outputs; validation of every response by Pydantic, arithmetic and evidence search; templated fallback when `LLM_ENABLED=false`; usage and latency logging.

**Acceptance:** T-20 (the full pipeline with no network and no credentials) and T-21 (invalid JSON, inconsistent totals and values absent from the page are rejected) pass. Capabilities not verified stay unintegrated and labelled unverified.

## 13. Phase 10 — Backend validation and demonstration

**Goal:** prove the backend end to end at service and CLI level, before any API or UI.

**Scope:** the full oracle run (T-24: exactly eight exceptions with the expected sources); a clean-fixture run that completes with no review gate; failure and malformed-input paths; report verification; coverage report; README quickstart check on a clean checkout; final demonstration of one audit workflow from ingestion to human-reviewed findings and reports (review submitted through the service layer or the CLI; the web screen arrives in Phase 12).

**Acceptance:** all 27 tests have an executed result recorded; the oracle matches; `MEMORY.md` and the documentation state the true status; remaining risks are listed.

## 14. Phase 11 — FastAPI application and REST API

**Status: complete on 12 December 2026** (see `TASK_TRACKER.md`).

**Goal:** a documented `/api/v1` over the existing services (ADR-10).

**Scope:** FastAPI app and routers; OpenAPI contract in `docs/API_CONTRACT.md`; request and response schemas with money as decimal strings; error model; PDF upload endpoint (extension, MIME type, size); endpoints to start a run (background task, same process), read run status, documents, transactions and matches, exceptions, findings, tax differences, review items, submit a review decision (reviewer name required) and download reports; `/health`; the API binds to `127.0.0.1` by default. The API calls services only and calculates nothing. Dependencies (FastAPI, uvicorn, python-multipart, httpx for tests) are pinned with `uv add`.

**Acceptance:** T-28 (OpenAPI valid; money fields are strings), T-29 (upload rejects a wrong type, an oversize file and a malformed PDF), T-30 (a full run through the API yields the eight oracle exceptions; a review decision is recorded with the reviewer name; an empty reviewer name is rejected).

## 15. Phase 12 — Frontend

**Status: complete on 12 December 2026** (see `TASK_TRACKER.md`).

**Goal:** the React application on the light-theme design specification.

**Scope:** verify the Node version; `frontend/` with Vite, React, TypeScript and Tailwind (versions pinned and recorded); design tokens and the approved text-safe colours from `docs/FRONTEND_DESIGN_SPEC.md`; assets copied from `assets/branding/` at build time (no second master); layout (sidebar, top bar, responsive); reusable components (KPI card, table, status badge, severity indicator, amount display, timeline, evidence panel, confirmation dialog, empty, loading and error states); the screens of the spec section 7 (dashboard, audit runs, documents, reconciliation, anomalies, tax intelligence, audit findings, human review, reports) calling the API; typed API client. The UI displays server values only; an LLM suggestion is labelled unverified; review actions use a confirmation dialog.

**Acceptance:** T-31 (build, type check and lint pass), T-32 (component tests: each screen renders its loading, empty, error and data states), T-33 (no screen computes or changes a monetary value; amounts equal the API strings), T-34 (axe finds no serious violations; keyboard navigation works).

## 16. Phase 13 — Integration and testing

**Status: complete on 12 December 2026** (see `TASK_TRACKER.md`; the clean-checkout result is recorded there).

**Goal:** prove the whole product.

**Scope:** an end-to-end journey (Playwright: upload the supplied documents, run, wait for review, record a decision, download CSV and PDF) asserting the eight oracle exceptions; the complete test suite; a security checklist (upload abuse, headers, secrets, localhost binding) and dependency audits (`pip-audit`, `npm audit`); Docker Compose for the API and the built frontend; a clean-checkout run of the documented quick start; documentation reconciliation (below); final report.

**Documentation consistency check (final task, ADR-11):** compare every document with the as-built code and app, confirm the frozen BRD and PRD requirements are met, fix any remaining difference in the living documents, and sync the portfolio copy.

**Acceptance:** T-35 (end-to-end oracle journey passes), T-36 (security checklist and dependency audits recorded, open findings listed), T-37 (clean-checkout run succeeds), and a recorded documentation consistency check with no unexplained difference between docs and product. All results are recorded as executed.

## 16a. Phase 14 — Reporting v2 (ADR-15; Part A of the enhancement plan)

**Status: built and verified on 12 December 2026** (321 backend and 123 frontend tests passed; the PDF and XLSX were rendered and inspected; see `TASK_TRACKER.md`).

**Goal:** a professional PDF, a six-sheet XLSX workbook (a seventh, Run Metrics, was added in Phase 15; CSV unchanged), a de-duplicated exposure model, AI interpretation with a deterministic fallback, and a finding-action tracker.

**Scope:** `domain/exposure.py`, `reporting/{labels,charts,interpretation,xlsx_report}.py`, a rewritten `pdf_report.py`, richer `ReportData`, migration 0004 (`finding_actions`, append-only `finding_action_events`), action routes, XLSX download, an actions panel in the finding dialog. Design: `docs/plans/PART_A_DESIGN.md`; assessment and the A/B/C plan: `docs/plans/ENHANCEMENT_ASSESSMENT_AND_PLAN.md`.

**Not in this phase:** Part B (metrics and observability) and Part C (RapidFuzz, evaluation harness, optional ML) each wait for the owner's approval and their own ADR. EURI stays the only provider and stays unverified (ADR-14); no embeddings.

**Acceptance:** exposure never double counts (oracle: payment-side 177,000.00); PDF and XLSX render and are inspected; CSV columns unchanged; reports change no finding or run status; AI off or failing leaves a complete report.

## 16b. Phase 15 — Metrics and observability (ADR-17; Part B of the enhancement plan)

**Status: built and verified on 12 December 2026** (344 backend and 130 frontend tests passed; see `TASK_TRACKER.md`). Also in this part: the EURI chat adapter (ADR-16).

**Goal:** metrics computed from PostgreSQL with NOT_AVAILABLE instead of zero, alerts, an optional Prometheus text endpoint (off), a Metrics & Observability page that explains each metric, and metric sections in the PDF and XLSX.

**Scope:** `backend/app/metrics/` (definitions, calculations, collector, alerts, prometheus, catalogue_doc), `repositories/metrics.py`, `llm/stats.py`, `GET /api/v1/metrics[/prometheus]`, thresholds in `config.py` and `.env.example`, the frontend Metrics page, the XLSX "Run Metrics" sheet (workbook is now seven sheets) and the PDF "Audit run metrics" section, `docs/METRIC_CATALOGUE.md` (generated, test-guarded), `METRICS_AND_EVALUATION.md`, `OBSERVABILITY_ARCHITECTURE.md`.

**Not in this phase:** Grafana and a Prometheus compose profile, metric history, tool and extraction-method capture, labelled evaluation data, and Part C (RapidFuzz, evaluation harness, optional ML), which waits for the owner.

**Acceptance:** the catalogue, document and API list the same metrics; a missing value is never zero; alerts on missing data are UNKNOWN; report metrics equal the API's; the page explains every metric.

## 16c. Phase 16 — Similarity and evaluation (ADR-18; Part C, first slice)

**Status: built and verified on 12 December 2026** (354 backend and 130 frontend tests passed; see `TASK_TRACKER.md`).

**Scope:** RapidFuzz behind `domain/similarity.py` with score, algorithm and confidence band in the fuzzy rationale; `backend/app/evaluation/` (harness and a synthetic labelled set); metric `qual.vendor_similarity`; `docs/ML_GOVERNANCE.md`.

**Not in this phase:** the Isolation Forest (deferred by the owner on 12 December 2026; scikit-learn is not installed), legal-suffix normalisation (needs an oracle review), drift monitoring, real labelled data, spaCy.

**Acceptance:** the oracle findings are unchanged; the harness reports INSUFFICIENT_DATA for too little data and never a zero or 100% from an empty denominator; a score never confirms a match.

## 17. Cross-phase requirements

1. **Testing:** unit tests with every domain module; integration tests with repositories and tools; no SQLite; fake LLM only.
2. **Financial correctness:** `Decimal` and `NUMERIC(18,2)`.
3. **LLM safety:** the LLM cannot calculate, approve or change financial outcomes.
4. **Human review:** material exceptions need a recorded human decision before resolution.
5. **Retry discipline:** cascade ≠ retry; retry changes its inputs and stops on no progress.
6. **Observability:** workflow status, failures, latency, retry counts and LLM usage in `workflow_events` and structured logs; no secrets or document bodies.
7. **Evidence traceability:** every finding links to its source records, file and page.

## 18. Governance

- `BRD.md` and `PRD.md` are frozen; a required change needs owner approval, an ADR in `adr/` and a `MEMORY.md` update. HLD, LLD, System Design and Final Tech Stack are living (ADR-11) and change with the code; the oracle (`LLD.md` section 14) changes only through a documented owner review.
- Decisions resolved by the owner on 07 December 2026: PostgreSQL pinned to `postgres:17.12`, LLD numeric defaults used until calibration in Phase 02, proceed without the missing `01_Assignment_Brief.pdf`. Still owner-supplied: the vector logo set (F-05).
- Parallel work only for independent file scopes. Migrations, `uv.lock`, `MEMORY.md` and `adr/` change in sequence.
- Commit locally only after review and green tests. Never push without owner instruction.
- **Phase-end docs sync:** at the end of every phase, check whether any document needs updating (README, `docs/README.md`, `FRONTEND_DESIGN_SPEC`, ADRs, PLAN, TASK_TRACKER, MEMORY, Project_Tree, portfolio copy). Living documents are updated in the same change as the code (ADR-11); there is no drift log.
- Every phase report ends with a table of items not closed (item, description).
- A phase is closed when its acceptance criteria pass and `TASK_TRACKER.md`, `MEMORY.md` and the affected documents record the actual result.
