# TASK_TRACKER.md — LedgerLens AI

Tracks the tasks of [`PLAN.md`](PLAN.md). Status values: `Done`, `In progress`, `Not started`, `Blocked`.
A task is `Done` only when its check passed; the **Evidence** column records the command and result. Updated 12 December 2026.

## Summary

| Phase | Name | Tasks | Done | Status |
|---|---|---|---|---|
| 00 | Project Foundation | 15 | 15 | **Complete** (06 Dec 2026) |
| 01 | Database & Persistence | 9 | 9 | **Complete** (12 Dec 2026) |
| 02 | Data Schemas & Financial Domain | 10 | 0 | Not started |
| 03 | DOCUVISION | 8 | 0 | Not started |
| 04 | RECONEX | 7 | 0 | Not started |
| 05 | SENTRIX | 6 | 0 | Not started |
| 06 | TAXORA | 4 | 0 | Not started |
| 07 | AUDITRA & Reporting | 7 | 0 | Not started |
| 08 | NEXUS | 9 | 0 | Not started |
| 09 | EURI & System Integration | 8 | 0 | Not started |
| 10 | Backend Validation & Demo | 8 | 0 | Not started |
| 11 | FastAPI & REST API | 8 | 0 | Not started |
| 12 | Frontend | 9 | 0 | Prototype built (demo data); not closed |
| 13 | Integration & Testing | 8 | 0 | Not started |

Tests: 27 designed (`docs/LLD.md` §15); 45 repository tests executed and passing on 12 Dec 2026 (12 from Phase 00, 33 for Phase 01: 6 idempotency unit tests, 27 persistence tests incl. the T-19 persistence part); T-01 to T-25 and T-27 are not yet written.

## Other work

| Item | Status | Notes |
|---|---|---|
| Brand assets in `assets/branding/` | Done (uncommitted) | 5 PNGs from the supplied banner; source of truth; see `assets/branding/README.md` |
| Frontend prototype `frontend/` (demo data; premium landing page, demo sign-in with prefilled credentials, light restyle) | Built, 06 Dec 2026; uncommitted | `npm run build` succeeded; dev server started and all modules served (HTTP 200). Not yet verified in a browser by me: console errors, responsive layouts, interactions. No tests. Counts toward Phase 12 only partly: no API, no tests, no a11y audit |
| Docs sync (ADR-11), 12 Dec 2026 | Done (uncommitted) | Living docs (HLD, LLD, System_Design, Final_Tech_Stack), `docs/README.md`, `FRONTEND_DESIGN_SPEC.md` §0 and `MEMORY.md` aligned with ADR-09/10/11, T-26 passed and `postgres:17.12`. BRD and PRD untouched. Checked by grep and `git diff --stat`; no tests affected |
| `docs/FRONTEND_DESIGN_SPEC.md` | Done (draft, uncommitted) | Future scope; no phase builds a frontend; owner decisions F-01..F-07 inside |

## Scope change (ADR-10, 06 December 2026)

Full-stack product: FastAPI (Phase 11), React + Vite + TypeScript frontend (Phase 12), integration and testing (Phase 13). CLI kept as an optional utility. Access control is simple (recorded reviewer name, API on `127.0.0.1`, no login system). ADR-08 is superseded. Phases 11 and 12 are done; Phase 13 has not started.

## Items not closed (carried forward)

| Item | Description |
|---|---|
| Provenance column defaults | `docs/LLD.md` Appendix A gives `invoices.source_file` and `bank_transactions.source_file` a default naming the seed PDFs. The repositories now reject rows without provenance, but the DDL default remains. Removing it is a schema change: **owner decision needed** (D-09) |
| Alembic offline mode | `alembic upgrade --sql` is not supported; `env.py` has no autogenerate metadata (the baseline is verbatim DDL). Acceptable for now |
| Compose database URL | The backend service puts the password in the URL as-is; it must be URL-safe |
| Exception status changes | Done in Phase 07: only a stored human decision closes a finding |

## Owner decisions pending

| ID | Decision | Used by |
|---|---|---|
| D-01 | `tests/` and `alembic/` at the repository root. **Resolved** by the owner-supplied structure | P00-01, P01-02 |
| D-02 | PostgreSQL image tag. **Resolved 07 Dec 2026**: pinned `postgres:17.12` | P00-08 |
| D-03 | Numeric defaults (`LLD.md` §2). **Approved 07 Dec 2026**: use the LLD defaults; calibrate in P02-09 | P02-09 |
| D-04 | Missing `01_Assignment_Brief.pdf`. **Owner approved 07 Dec 2026** proceeding without it; equivalence with `Client Requirements Document.pdf` still not assumed | P10-06 |
| D-05 | `pyproject.toml` author line. **Resolved**: email removed | P00-14 |
| D-06 | Commit and push policy. Owner approves each push | P00-13 |
| D-07 | Access control for the web app: simple recorded reviewer name and `127.0.0.1` binding (recorded in ADR-10). Login and roles are future scope. **Confirmed by owner 07 Dec 2026** | P11-07 |
| D-08 | **Resolved 07 Dec 2026**: Indian digit grouping (F-04), text-safe tokens approved (F-03). Open: vector logo, `.ico` favicon and icon set (F-05) must be supplied by the owner | P12 |
| D-09 | Remove the seed-PDF defaults of `source_file` in `invoices` and `bank_transactions` (LLD Appendix A) so provenance can never be inherited silently. **Open** | P01 follow-up |
| Metrics gaps | Grafana and a Prometheus compose profile, metric history, tool and extraction-method capture and ground-truth accuracy are not built (ADR-17) |
| Part C remainder | Isolation Forest (deferred by the owner; scikit-learn not installed), legal-suffix normalisation (needs an oracle review), drift monitoring and real labelled data are not built (ADR-18) |
| Seven-sheet XLSX | Not drawn by a spreadsheet application (none installed); checked structurally with openpyxl |

## Phase 00 — Project Foundation

| ID | Task | Status | Evidence / notes |
|---|---|---|---|
| P00-01 | Repository layout: `backend/app/` packages, root `tests/`, `alembic/`, `data/`, `reports/` | Done | Empty skeleton created 06 Dec 2026 per owner structure; docstring-only modules |
| P00-02 | Python 3.12.x, uv, `.venv`, `requires-python >=3.12,<3.13` | Done | `uv` 0.13.12; ADR-09 accepted; `.python-version` = 3.12 |
| P00-03 | Dependencies added and locked | Done | `pyproject.toml`, `uv.lock` (versions in `docs/Final_Tech_Stack.md` §2) |
| P00-04 | Packaging: `ledgerlens` script, `uv_build`, `module-root = "backend"` | Done | `uv run ledgerlens --help` worked |
| P00-05 | Governance: `CLAUDE.md`, `.claude/` rules, agents, skills, settings | Done | Files exist |
| P00-06 | Frozen design baseline and accepted ADR-01..09 | Done | `docs/` read-only; `adr/` index |
| P00-07 | `.env.example` and `.gitignore` | Done | Files exist; no secret in source control |
| P00-08 | Docker Compose PostgreSQL on host port 5433 | Done | Service reached `healthy`; image tag pending D-02. Frontend demo container added (nginx, `restart: always`, `127.0.0.1:8080`); ports 3000 and 8000 are held by another project's containers |
| P00-09 | Test database `ledgerlens_test` and documented backup/restore | Done | `createdb`; `pg_dump -Fc` then `pg_restore` into a new database, exit 0; documented in README §12 |
| P00-10 | `config.py` with pydantic-settings: environment only, no default password, secret masking | Done | `tests/unit/test_config.py`, 4 passed |
| P00-11 | Structured logging setup (no secrets, no document bodies) | Done | `backend/app/logging_config.py`; `tests/unit/test_logging_config.py`, 2 passed |
| P00-12 | pytest, coverage and ruff configuration; `tests/conftest.py` with PostgreSQL fixture | Done | `[tool.ruff]`, `[tool.pytest.ini_options]`, `[tool.coverage.run]` in `pyproject.toml`; `ruff check` and `ruff format --check` clean |
| P00-13 | First local commit of the working folder | Done | local commits `2b9cdd1`, `3fd8487` (no remote); portfolio `9b9e279` pushed (07 Dec 2026) |
| P00-14 | Author line reviewed in `pyproject.toml` | Done | Email removed, name kept (D-05 resolved). Already pushed once with the email in `ddd129f` |

**Exit check:** `uv sync`; `uv run ledgerlens --help`; `docker compose up -d` reaches `healthy`; `uv run python -m pytest -q` passes T-26; `ruff check` clean. T-26 is task P00-15.

| ID | Task | Status | Evidence / notes |
|---|---|---|---|
| P00-15 | T-26 repository smoke test: imports, `Decimal` round-trip, Alembic Operations, `PostgresSaver` interrupt and cross-process resume, PDF extraction | Done | `tests/integration/test_dependency_smoke.py` (6 tests) in the 12 passed; `uv run python -m pytest tests -q` -> 12 passed in 20.37 s |

## Phase 01 — Database & Persistence

| ID | Task | Status | Evidence / notes |
|---|---|---|---|
| P01-01 | SQLAlchemy 2 base, engine, session and transaction helpers | Done | `backend/app/database.py` (`create_db_engine`, `session_scope` commit/rollback, Alembic helpers); psycopg 3 on `127.0.0.1` |
| P01-02 | ORM models for the 17 tables with `NUMERIC(18,2)` | Done | `backend/app/models.py`; `test_models_match_the_migrated_schema` and `test_every_money_column_is_numeric_18_2` pass |
| P01-03 | Alembic baseline migration equal to Appendix A | Done | `alembic/sql/0001_baseline.sql` is extracted verbatim from `docs/LLD.md` Appendix A; `alembic/env.py`, `alembic/versions/baseline_migration.py`; upgrade from empty, downgrade and re-upgrade tested |
| P01-04 | Seed loader preserving the supplied values | Done | `repositories/seed.py` + `seed_data/seed.sql` (Appendix B, unmodified values); Q1, Q2, Q3 match; rerun leaves counts unchanged; `ledgerlens db seed` run twice on the dev database |
| P01-05 | Repositories: documents, transactions, invoices, matches, exceptions, runs, reviews, events | Done | `backend/app/repositories/` (8 modules + `_common.py`); reviews are append-only and need a reviewer name |
| P01-06 | Idempotency keys and exception fingerprints | Done | `domain/idempotency.py` (fingerprint, input fingerprint, record hash; float rejected); exception upsert never reopens a resolved finding; conflicting content is reported, not overwritten |
| P01-07 | Checkpoint schema `langgraph`: setup command and lifecycle | Done | `graph/checkpointing.py` (setup, list, drop); tables are disjoint from business tables |
| P01-08 | `ledgerlens db upgrade` | Done | `ledgerlens db upgrade` and `db seed` run against the dev database: 17 business tables, 4 checkpoint tables |
| P01-09 | Persistence tests (PostgreSQL): migrate from empty, seed queries match, rerun idempotent, constraints | Done | `tests/integration/test_persistence.py` (27 tests). Mutation check: reversing the latest-attempt ordering turned `test_match_replay_does_not_duplicate_and_latest_attempt_wins` red; original restored |

**Phase 01 review (12 Dec 2026, `code-reviewer` agent, read-only):** 16 findings. Fixed: a replay no longer resets a reviewer's ACCEPTED/REJECTED match status; evidence of RESOLVED/DISMISSED exceptions is frozen and a same-run replay adds no history row; source-conflict detection compares content (not only a stored hash) and also checks the primary key and other unique columns; provenance (`source_file`, `source_page`, `source_record_key`) is required; the seed refuses a database whose ids do not line up; append-only is enforced by triggers (migration `0002`); `DECISION_RECORDED` history and an existing-exception check on review decisions; an attempt replay with a different result is rejected; a statement with different balances is a conflict; finished runs cannot change status; repositories added for validation issues and report artifacts; checkpoint SQL moved to `repositories/checkpoint_admin.py` and the drop needs `confirm=True`; `conftest` guard parses the database name. Mutation checks: reversing the latest-attempt order, disabling the reviewed-match guard and disabling the closed-evidence freeze each turned a test red; originals restored.

**Phase 01 exit check (12 Dec 2026):** `uv run python -m pytest tests -q` -> 45 passed (12 Phase 00 + 33 new); `ruff check .` and `ruff format --check .` clean; coverage of `backend/app` 90 %. Docker: `docker compose --profile backend run --rm backend --help` ran the backend image; the frontend image built and served HTTP 200.

## Phase 02 — Data Schemas & Financial Domain

| ID | Task | Status | Notes |
|---|---|---|---|
| P02-01 | Pydantic models: transaction, invoice, statement header, source reference | Done | `schemas/records.py`, `enums.py`, `common.py` (frozen models, `Money` = Decimal with 2 dp, SourceRef on every record) |
| P02-02 | Pydantic models: match, exception, finding, reconciliation result, `LLMClient` results | Done | `schemas/findings.py`, `schemas/llm.py` (MatchDecision, InvoicePosition, DuplicateCandidate, TaxDifference, ValidationIssue; untrusted-LLM result models) |
| P02-03 | `Decimal` money helpers and a no-float guard | Done | `domain/money.py` rejects float/bool/NaN/>2 dp; `tests/unit/test_no_float_in_financial_paths.py` (AST guard; only `domain/similarity.py` may use float). Guard self-test proves it detects a float |
| P02-04 | Name and reference normalization with test vectors | Done | `domain/normalization.py`, `similarity.py`; `test_normalization`. T-23 |
| P02-05 | Transaction categorizer (non-invoice categories) | Done | `domain/categorization.py`; supplied txns categorized (TXN-004 receipt, TXN-006 GST, TXN-009 bank charge, TXN-008 vendor payment without invoice). T-15 domain part |
| P02-06 | Cascade strategies as pure functions with direction and vendor guards | Done | `domain/matching.py` `run_cascade` (one pass), `retry_params`, `unresolved_set`, `result_hash`. TXN-008 stays UNMATCHED; retry attempt 1 gives an identical `result_hash` (NO_PROGRESS); widened-window hits are only pending FUZZY_CANDIDATE. T-22 domain part |
| P02-07 | Duplicate-candidate scoring | Done | `domain/duplicates.py`: INV-102 pair HIGH score 1.00; INV-101 pair 16 days apart MEDIUM score 0.80; reversal gives LOW; beyond 30-day lookback no candidate. T-10 domain part |
| P02-08 | Overpayment, outstanding balance and tax-difference rules | Done | `domain/overpayment.py` (INV-101 surplus 118,000; INV-102 23,600; INV-103 outstanding 59,000; INV-107 unpaid 29,500), `domain/tax.py` (only INV-106, difference 1,000.00). T-09, T-11, T-12, T-16 domain parts |
| P02-09 | Statement-balance and invoice-total validators; calibrate numeric defaults | Done | `domain/validators.py` (invoice total, statement 500,000 + 59,000 - 537,790 = 21,210). Numeric defaults kept as the LLD defaults (D-03): the supplied data needs no change; recorded in `MatchParams`. T-04, T-05, T-06; D-03 |
| P02-10 | Domain unit tests on the supplied values | Done | `tests/unit/test_domain_rules.py` (25 tests), `tests/fixtures/supplied_data.py`, `tests/integration/test_supplied_data_matches_seed.py` (fixture equals seeded DB). Mutation checks: dropping the vendor guard, counting pending candidates as paid, ignoring the lookback each turned a test red; originals restored byte-equal |

**Phase 02 review (12 Dec 2026, `code-reviewer` agent, read-only, it ran no code):** 12 findings, each re-checked by me against the LLD. Fixed: a fuzzy reference (`INV101`) was a `VENDOR_AMOUNT_WINDOW` instead of a `FUZZY_CANDIDATE` (T-08); a total variance without a tax variance was not flagged (LLD section 8); a credit dated before the repeat could mark a duplicate as reversed; the duplicate lookback now runs from the predecessor payment; `base_date_window_days` now follows `date_window_days`; `to_money` no longer leaks a raw `decimal.InvalidOperation` and enforces `NUMERIC(18,2)` range; statement balances may be negative; the seed-equality test compares every field; added tests for T-04, T-08, tolerance boundary, retry-bound fixture. Not changed: a bare `ValueError` for an uncategorized row (a programming error, not input); no `attempt_no` on `MatchDecision` (caller rule, documented in LLD 5.3).

**Phase 02 exit check (12 Dec 2026):** `uv run python -m pytest tests -q` -> 83 passed (45 earlier + 38 new); `uv run python -m ruff check .` and `ruff format` clean. Mutation checks (vendor guard, pending-counted-as-paid, duplicate lookback) each turned a test red; originals restored.

**Phase 02 internal documents (12 Dec 2026):** `internal/` four-file set written for Phases 00, 01 and 02 (explainer, design evolution, infra evolution, Q&A).

**Items not closed (Phase 02)**

| Item | Description |
|---|---|
| D-09 | Owner decision on the seed-PDF `source_file` defaults in LLD Appendix A (carried from Phase 01) |
| Stage-3 date distance | Absolute days (a payment before the invoice date also qualifies); owner may require payment on or after the invoice date |
| `attempt_no` on `MatchDecision` | Latest-attempt rule is enforced by the caller (Phase 04 repository query), not by the domain function |
| Calibration | Duplicate score weights and 0.70/0.80/0.90/0.95 confidences are LLD defaults, not calibrated on more data (D-03) |
| `schemas/common.py` imports `domain/money.py` | One-way today (schemas -> domain money only); keep an eye on cycles |

## Phase 03 — DOCUVISION

| ID | Task | Status | Notes |
|---|---|---|---|
| P03-01 | Upload validation: extension, MIME type, size | Done | `services/ingestion.py` `validate_upload` (extension, non-empty, `MAX_UPLOAD_MB`, `%PDF-` signature, sha256); `extract_document` calls it first; 6 tests; mutation (signature check removed) -> red |
| P03-02 | PyMuPDF text extraction with page references | Done | `extraction/pymupdf_extractor.py`, `extraction/pages.py` (page-numbered `PageText`); both supplied PDFs read |
| P03-03 | pdfplumber fallback | Done | `extraction/pdfplumber_extractor.py`; used as repair attempt 1; both extractors give records equal to the supplied data |
| P03-04 | Bank statement parser | Done | `extraction/statement_parser.py`: 12 transactions, header, signed balances, rupee glyph, blank-cell rows reported, duplicate keys flagged. T-01 |
| P03-05 | Invoice parser | Done | `extraction/invoice_parser.py`: 7 invoices with CGST/SGST, one per page; multi-line items, over-long fields and duplicate numbers rejected. T-02 |
| P03-06 | `read_bank_statement` and `extract_invoice_data` tools; `PDF_PARSE_FAILED` handling | Done | `tools/bank_statement.py` `read_bank_statement`, `tools/invoice_extraction.py` `extract_invoice_data`; truncated PDF -> `PDF_PARSE_FAILED`, no crash. T-03 |
| P03-07 | Validation and bounded repair; ignore instructions embedded in documents | Done | `agents/docuvision.py` `extract_document`: validators, bounded repair (pymupdf then pdfplumber), `NO_PROGRESS`, `NEEDS_REVIEW`; `extraction/safety.py` embedded-instruction WARNING; values never change. T-25 extraction part |
| P03-08 | Malformed fixtures and DOCUVISION tests | Done | `tests/unit/test_docuvision.py` (36 tests), `tests/fixtures/pdf_factory.py` (reportlab, generated); mutations: no-progress check, row-boundary guard, signature check each -> red |

**Phase 03 review (12 Dec 2026, `code-reviewer` agent, ran the test file and probes):** 13 findings, re-checked by me. Fixed: balance sign was dropped (`-5,000.00`, `(5,000.00)`); a blank Ref cell shifted the description into the reference; a blank Bank Ref took the next row's id; duplicate statement keys and invoice numbers were accepted; upload validation was not wired into `extract_document`; unbounded `invoice_id` and seller name; a multi-line-item invoice kept only the last line; statement period end before start; negative `max_repairs`; a test that could not fail (`PAID?`) was removed. Not changed (see table): best-attempt selection, narrow injection detector, currency check, tool-to-tool import.

**Phase 03 exit check (12 Dec 2026):** `uv run python -m pytest tests -q` -> 119 passed (83 + 36 new); `ruff check .` and `ruff format` clean. Supplied PDFs: 12 transactions and 7 invoices from both extractors, equal to `tests/fixtures/supplied_data.py`; statement balance 500,000.00 + 59,000.00 - 537,790.00 = 21,210.00 validated. Mutation checks red, originals restored.

**Phase 03 internal documents (12 Dec 2026):** four-file `internal/` set written for Phase 03.

**Items not closed (Phase 03)**

| Item | Description |
|---|---|
| Best attempt | `extract_document` returns the last attempt, not the one with the most valid rows; only matters when attempt 0 is partly right |
| Injection detector | Pattern list is narrow and advisory; a WARNING does not change status, so Phase 07 (AUDITRA) must surface warnings to the reviewer |
| Currency and period | Statement currency is not checked; rows are not checked against the period |
| Layering | `tools/invoice_extraction.py` imports `read_pages` from `tools/bank_statement.py`; move to `extraction/` when a third tool needs it |
| Path confinement | Closed in Phase 11: uploads are stored under a private per-run folder with sanitised names; downloads are confined to the reports folder |
| Scanned PDFs | No EURI Vision; scanned pages report `EXTRACTION_INCOMPLETE` until Phase 09 verifies the contract |
| Repository load | Records are not yet written to PostgreSQL by DOCUVISION (`database_load_node`, Phase 04/08) |

## Phase 04 — RECONEX

| ID | Task | Status | Notes |
|---|---|---|---|
| P04-01 | `load_records_to_db` with idempotent insert and categorization | Done | `tools/database_loader.py` `load_records_to_db` (vendors, invoices, statement, transactions, accounting entries; provenance kept); `categorize_pending` re-derives categories against the current vendor master; rerun inserts 0, conflicts reported |
| P04-02 | `match_transactions`: one cascade pass | Done | `tools/transaction_matching.py` `match_transactions`: one cascade pass = one `reconciliation_runs` attempt; attempt 0 equals LLD 14.1 (5 exact, 1 partial, 2 surplus, 3 non-invoice, 1 unmatched). T-07 |
| P04-03 | Fuzzy candidates never auto-confirmed | Done | fuzzy candidates stored `PENDING`, confidence <= 0.70, never counted as paid; several fitting invoices give one pending row each. T-08 |
| P04-04 | Partial payment and outstanding balance | Done | INV-103 paid 59,000, outstanding 59,000; INV-101 paid 236,000 (surplus 118,000); `positions_for_run`. T-09 |
| P04-05 | Unmatched debit and unpaid invoice outcomes | Done | TXN-008 UNMATCHED (not INV-105), INV-107 unpaid 29,500, TXN-004 NON_INVOICE. T-13, T-14 |
| P04-06 | Reconciliation run tracking; latest-attempt rule | Done | `agents/reconex.py` `reconcile`; `decide_retry` (RESOLVED/EXHAUSTED/NO_PROGRESS); attempts 0 UNRESOLVED and 1 NO_PROGRESS with the same hash; 24 rows stored, 12 read (latest attempt); lowering the bound on an existing run is rejected |
| P04-07 | Direction and vendor guard and idempotent rematch tests | Done | `tests/integration/test_reconciliation.py` (15 tests on PostgreSQL), 8 new unit cases; mutations (no-progress rule, retry loop, vendor guard, reviewed-row preservation, bound guard) each -> red, originals restored. T-22 |

**Phase 04 review (12 Dec 2026, `code-reviewer` agent, ran probes):** 12 findings, re-checked. Fixed: categories went stale when the vendor master changed (now re-derived on every load and match); lowering `max_retries` on an existing run corrupted its attempt history (now rejected); several fitting invoices were stored as one row with an arbitrary invoice id (now one pending row per candidate); a replay overwrote the content of a reviewer-accepted match (now frozen with its status); a missing source page became page 1 (now an error). Found by my own test, not the review: the match upsert could not hit the `COALESCE(invoice_id,'')` unique index (Phase 01 defect, fixed with a literal).

**Phase 04 exit check (12 Dec 2026):** `uv run python -m pytest tests -q` -> 141 passed (119 + 22 new); `ruff check .` and `ruff format` clean. The supplied PDFs are extracted, loaded into `ledgerlens_test` and reconciled: oracle 14.1 and 14.3 reproduced; retry ends `NO_PROGRESS` after one retry.

**Phase 04 internal documents (12 Dec 2026):** four-file `internal/` set written for Phase 04.

**Items not closed (Phase 04)**

| Item | Description |
|---|---|
| D-10 (owner decision) | Source of the vendor master: loading only the two PDFs leaves UNKNOWN CONSULTING out, so TXN-008 would be `OTHER` (UNKNOWN_VENDOR) instead of the oracle's `UNMATCHED`. `load_records_to_db(vendor_master=...)` takes it explicitly; Phase 10 must supply it (seed vendor table) |
| `raises` not stored | The exception hints of a decision (AMBIGUOUS, AMOUNT_MISMATCH, UNKNOWN_VENDOR) are not persisted; SENTRIX (Phase 05) derives exceptions from `match_type`, rationale and the transaction category |
| Reviewer decisions across attempts | A review on an attempt-0 row does not carry into a later attempt's row; review happens after reconciliation, so the carry-forward is a Phase 08 resume concern |
| Replay guard | Replay compares only the unresolved-set hash and parameters; a replay after the data changed under the same attempt number is not fully detected (hash the full decision set later) |
| Layering | `transaction_matching` calls `categorize_pending` from `database_loader` (tool to tool) |
| Reviewer-accepted candidates | An ACCEPTED fuzzy candidate is not yet counted as paid in `invoice_position`; AUDITRA/NEXUS rules in Phases 07-08 define that |

## Phase 05 — SENTRIX

| ID | Task | Status | Notes |
|---|---|---|---|
| P05-01 | `detect_duplicate_payments` | Done | `tools/duplicate_detection.py` `detect_duplicate_payments`; INV-102 HIGH (same day, score 1.00), INV-101 MEDIUM (16 days, 0.80); wording 'candidate, not a finding of fraud'. T-10 |
| P05-02 | Overpayment exceptions for INV-101 and INV-102 | Done | `domain/anomalies.py` overpayment findings: INV-101 118,000 and INV-102 23,600, HIGH, sources = paying transactions + invoice. T-11, T-12 |
| P05-03 | `flag_suspicious_transaction`; unmatched-debit and unpaid-invoice exceptions | Done | `tools/suspicious_transaction.py`; unmatched debit TXN-008 (flags MISSING_REFERENCE, VENDOR_WITHOUT_INVOICES, AMOUNT_EQUALS_UNRELATED_INVOICE), UNPAID INV-107 29,500, PARTIAL INV-103 outstanding 59,000 |
| P05-04 | Exception fingerprints and `exception_sources` | Done | `agents/sentrix.py` `persist_findings`: fingerprint `sha256(type | subject or source ids | period)`, `exception_sources` roles ORIGINAL/SURPLUS; reruns and new runs leave 7 rows |
| P05-05 | Investigation evidence and classification; no fraud label from a duplicate alone | Done | evidence dicts carry ids and decimal strings; flags are reasons to look; no fraud type exists; standalone SUSPICIOUS only when nothing else covers the transaction |
| P05-06 | SENTRIX tests | Done | `tests/unit/test_anomalies.py` (17), `tests/integration/test_sentrix.py` (7); mutations (flag rule, unstable fingerprint) -> red, restored |

## Phase 06 — TAXORA

| ID | Task | Status | Notes |
|---|---|---|---|
| P06-01 | `calculate_tax_difference` | Done | `tools/tax_calculation.py` `calculate_tax_difference`, `calculate_all`; signed Decimal difference |
| P06-02 | CGST and SGST and total checks | Done | `check_tax_components`: taxable + CGST + SGST = total (ERROR); unequal CGST/SGST (WARNING) |
| P06-03 | Tax-mismatch exception with sources | Done | `agents/taxora.py` `analyze`: TAX_MISMATCH MEDIUM, sources INVOICE + ACCOUNTING_ENTRY key, through the shared fingerprint upsert |
| P06-04 | TAXORA tests: INV-106 = 1,000.00, other six tie | Done | `tests/unit/test_taxora.py` (5), integration test: INV-106 = 1,000.00, six tie; eighth exception present; tolerance mutation -> red, restored. T-16 |

**Phase 05 review (12 Dec 2026, `code-reviewer` agent, ran probes):** 9 findings, re-checked. Fixed: OVERPAYMENT, PARTIAL_PAYMENT, UNPAID and AMBIGUOUS fingerprints used every source id, so a third payment or a changed candidate set opened a second row for the same logical finding (now `subject_ids`: the invoice or transaction); a later run did not refresh severity, amount or explanation of an OPEN finding (now refreshed; closed findings stay frozen); UNPAID now names pending candidates in its evidence; a transaction waiting as a pending candidate is covered, so no standalone SUSPICIOUS; AMOUNT_MISMATCH versus AMBIGUOUS no longer depends on a rationale substring (shared constant); `analyze` takes the reconcile tolerance. Found by my own tests: the `AMOUNT_EQUALS_UNRELATED_INVOICE` flag fired on clean payments (now only with an unusable reference).

**Phase 05 and 06 exit check (12 Dec 2026):** `uv run python -m pytest tests -q` -> 170 passed (141 + 29 new); ruff clean. On the supplied data SENTRIX raises exactly 7 exceptions and TAXORA the eighth (TAX_MISMATCH INV-106 1,000.00): LLD 14.2 reproduced; expected absences hold.

**Phase 05 and 06 internal documents (12 Dec 2026):** four-file set per phase, now in `internal/PhaseN/` (one folder per phase, no subfolders).

**Items not closed (Phases 05-06)**

| Item | Description |
|---|---|
| Period scope | `analyze` reads every stored transaction and invoice; the period is only part of the fingerprint. Fine for the single-period MVP; filter by period before multi-period use |
| Vanished findings | A finding that disappears from the latest attempt stays OPEN (no retirement); a human or a later phase closes it |
| Fingerprint rule | LLD 6 says "sorted source ids"; implemented as the subject ids for findings whose evidence can grow (documented in LLD 6) |
| Suspicious severity | MEDIUM with two or more flags, LOW with one: a project default, not in the LLD (documented) |
| `raises` derivation | AMOUNT_MISMATCH versus AMBIGUOUS is derived from the stored match and the transaction, not stored |
| Orphan accounting entries | An entry with no known invoice is ignored by TAXORA |

## Phase 07 — AUDITRA & Reporting

| ID | Task | Status | Notes |
|---|---|---|---|
| P07-01 | Finding classification and ranking | Done | `tools/evidence.py` `rank`: severity, then amount, then id |
| P07-02 | Evidence traceability: finding → transaction, invoice, file, page | Done | `check_evidence` returns gaps (no sources, record missing, file or page missing); a gap forces the gate; reports print `source (file, page)` |
| P07-03 | Review decisions, append-only | Done | `services/review.py` `submit_decision` validates before storing; trigger from migration 0002 unchanged |
| P07-04 | No resolution without a recorded human decision | Done | only `apply_decision` closes a finding, from a stored decision, only from UNDER_REVIEW, under a row lock |
| P07-05 | CSV report (Pandas) | Done | text cells only; formula-leading cells prefixed with `'` |
| P07-06 | PDF report (ReportLab) | Done | `invariant=1` |
| P07-07 | `generate_audit_report`; templated narrative with the LLM off; tests | Done | `tools/audit_report.py`; files named by content hash; `tests/integration/test_auditra.py` (15). T-27 |

**Phase 07 review (12 Dec 2026, `code-reviewer` agent, static):** 12 findings, re-checked by me. Fixed: report files overwritten per run (now `audit_report_<sha12>.<fmt>`, never overwritten); a MATCH_CANDIDATE decision was stored before validation (now validated first: exists in the latest attempt, PENDING); ABORT was refused on an OPEN finding; the gate test could not fail for its stated reason (isolated, plus a gate-false case); evidence-gap branches untested (three gap tests); `reporting` imported an agent (ranking and evidence moved to `tools/evidence.py`); CSV formula injection; N+1 accounting-key query; ORM `session.get` in the service (repository getter); no row lock (`FOR UPDATE`); missing tests (second decision refused, rerun keeps RESOLVED, DECISION before STATUS_CHANGED). Not changed: finding 9 (a finding a later run does not re-detect is not in that run's report) is intended, see below.

**Phase 07 exit check (12 Dec 2026):** `uv run python -m pytest tests -q` -> 185 passed (170 + 15); `uv run python -m ruff check .` clean. Mutations: CSV neutralisation removed -> red; match PENDING guard removed -> red; earlier guard and APPROVE-mapping mutations -> red. All restored (`cmp`).

**Items not closed (Phase 07)**

| Item | Description |
|---|---|
| Run membership | A report lists findings the run detected or re-confirmed (history rows with its run id). A finding not re-detected by a later run is absent from that run's report; fine for the single-period MVP |
| Accounting-entry evidence | Accounting entries carry no file or page; they are checked for existence only |
| Queue event | The queue step is stored as `STATUS_CHANGED` because the baseline CHECK has no `QUEUED_FOR_REVIEW`; a migration can add it later |
| Gate not wired | `requires_gate` is computed; the interrupt that uses it arrives in Phase 08 |
| Narrative | Templated only; the optional LLM rewording is Phase 09 |

## Phase 08 — NEXUS

| ID | Task | Status | Notes |
|---|---|---|---|
| P08-01 | Graph state | Done | `graph/state.py`; `extracted` is transient (ADR-13) |
| P08-02 | The 14 canonical nodes | Done | `graph/nodes.py`, `graph/builder.py` `CANONICAL_NODES` |
| P08-03 | Conditional edges of §4.2, none to undefined nodes | Done | `graph/edges.py`, `CANONICAL_EDGES`; test asserts required edges present and no extras |
| P08-04 | Repair cycle bound | Done | `graph/retry_policy.py` `can_repair`; `test_repair_cycle_then_human_review_then_correction`. T-25 (repair part) |
| P08-05 | `retry_decision_node`: changed inputs, `result_hash`, no-progress | Done | supplied data: attempt 0 UNRESOLVED, attempt 1 NO_PROGRESS; bound 0 gives EXHAUSTED. T-17 |
| P08-06 | `human_review_node`: interrupt and resume | Done | loops until every gated item is decided; wrong-gate decisions ignored |
| P08-07 | PostgreSQL checkpointer wiring; resume after restart | Done | `open_checkpointer`; subprocess test `graph_runner.py`. T-18 |
| P08-08 | CLI: `run`, `status`, `review list`, `review submit`, `resume`, `report` | Done | `cli.py`; `--reference` JSON supplies vendor master and accounting entries (D-10) |
| P08-09 | Workflow events; terminal `FAILED` routing; code, diagram and docs list the same graph | Done | `instrument`; abort reason `REVIEWER_ABORT` in the completion event |

**Phase 08 review (12 Dec 2026, `code-reviewer` agent, static):** 12 findings, re-checked by me. Fixed: a decision counted at the wrong gate (now bound to the gate kind; CORRECT needs a waiting run; an exception must belong to the run); config hash ignored reference data and thresholds; resume and status lacked `--reference`; a reviewer investigation could repeat identical parameters (now only while unused parameters remain); `human_review_node` and `completion_node` were not wrapped (now wrapped; completion forces FAILED); RESUMED event could repeat; `graph` imported a service (upload validation moved to `extraction/upload.py`, `services/ingestion.py` re-exports); abort reason not recorded; weak tests (attempt parameters, required edges, router unit tests, wrong-gate, reference-data run identity, CLI `run`/`status`). Documented, not fixed: transient `extracted` state (ADR-13).

**Phase 08 exit check (12 Dec 2026):** `uv run python -m pytest tests -q` -> 215 passed; `uv run python -m ruff check .` clean. One run took 447 s while the machine was busy; the re-run took 34 s (215 passed). Mutations (each -> red, restored with `cmp`): previous hash dropped in the retry decision; partial decisions counted as complete; ABORT routed to the report; gate-kind filter removed; vendor master dropped from the run fingerprint.

**Items not closed (Phase 08)**

| Item | Description |
|---|---|
| Reference data after restart | Reference data (vendor master, accounting entries) is not stored; `resume` and `status` need the same `--reference`. Phase 10 decides its permanent home (D-10) |
| Replay events | After a crash replay, SUCCEEDED or INTERRUPTED events may repeat (history only; state and rows stay correct) |
| `extracted` in checkpoints | Document data is stored in the `langgraph` schema until the run ends (ADR-13); clearing it after load is a possible hardening |
| Reviewer investigation | Only runs when an unused parameter set remains; otherwise the decision proceeds to the report |
| Not-wired LLM | `audit_review_node` uses the templated narrative; the optional LLM wording is Phase 09 |

## Phase 09 — EURI & System Integration

| ID | Task | Status | Notes |
|---|---|---|---|
| P09-01 | `LLMClient` interface (`extract_fields`, `classify`, `rank_candidates`, `explain`) | Done | `llm/base.py` |
| P09-02 | `FakeLLMClient` with valid and deliberately invalid outputs | Done | `llm/fake.py` modes: valid, invalid_json, inconsistent_totals, absent_value, invented_number |
| P09-03 | Verify EURI chat, vision, JSON-mode and model IDs; record the result in an ADR | Blocked | Needs a real key and a controlled test; recorded as unverified in ADR-14 (owner decision) |
| P09-04 | EURI adapter for the verified capabilities only | Done (refusing) | `llm/euri.py` raises `CapabilityNotVerified`; no network call |
| P09-05 | Response validation: Pydantic, arithmetic, evidence | Done | `llm/validation.py`; T-21 in `unit/test_llm.py` |
| P09-06 | `LLM_ENABLED=false` fallback | Done | `build_llm_client` returns None; templated narrative |
| P09-07 | LLM usage and latency logging | Done | `llm/logged.py` (method, outcome, ms; no content) |
| P09-08 | Integrate agents with `FakeLLMClient`; full run offline | Done | `GraphContext.llm`; T-20 in `integration/test_graph.py` |

**Phase 09 review (12 Dec 2026, `code-reviewer` agent, static):** 10 findings, re-checked by me. Fixed: a model could state a conclusion or cite nothing (now needs a cited source, no conclusion words, disclaimer always appended); a provider fault could fail the report (any error falls back); substring evidence match (now whole number tokens); NaN confidence crashed; id check used substring (now exact ids); number words bypassed the number check; narrative lacked a model id (`narrative_model` column); rule file contradicted the stub (`.claude/rules/llm.md` updated); weak tests (negative tests added). Documented: only `explain` output reaches a stored record today; the other validators have no production caller yet; a number that appears in the facts can still be reused with a different meaning.

**Items not closed (Phase 09)**

| Item | Description |
|---|---|
| EURI verification | Chat adapter is built (ADR-16) but its live behaviour is unconfirmed: no `EURI_API_KEY` was visible to the app. Vision, PDF input and pricing stay unverified and refused |
| Unused validators | `validate_extraction`, `validate_classification` and `validate_ranking` have no production caller yet |
| Number reuse | A number present in the facts can be reused with a different meaning in model text; the reviewer sees the sources and the template remains the default |

## Phase 10 — Testing, Validation & Demo

| ID | Task | Status | Notes |
|---|---|---|---|
| P10-01 | Full-run oracle: exactly eight exceptions | Done | `integration/test_oracle.py`: types, subjects, amounts, severities, sources, flags, absences, match types, invoice positions. T-24 |
| P10-02 | Clean-fixture run with no review gate, `COMPLETED` | Done | `integration/test_graph.py`. T-20 |
| P10-03 | Malformed input and failure-path tests | Done | malformed PDF to human review (oracle module); bad file rejected; node failure to FAILED; invalid correction refused |
| P10-04 | Report verification | Done | `integration/test_auditra.py`, `test_oracle.py` demonstration. T-27 |
| P10-05 | Run the full 27-test suite; record every result | Done | table in `docs/LLD.md` section 15 |
| P10-06 | Coverage report; check the README quickstart on a clean checkout | Partly | coverage 96 %; README commands and `--help` checked on this checkout; a true clean-checkout run is left to Phase 13 (T-37) |
| P10-07 | Update `MEMORY.md`, README status and remaining risks | Done | |
| P10-08 | MVP demonstration: one workflow from ingestion to reviewed findings and reports | Done | `test_demonstration_ingestion_to_human_reviewed_findings_and_reports` (test database) |

**Phase 10 exit check (12 Dec 2026):** `uv run python -m pytest tests -q --cov=backend/app` -> 261 passed, coverage 96 %; `uv run python -m ruff check .` clean. Mutations (each -> red, restored): tax tolerance widened (oracle), conclusion guard removed, number-token boundary removed, explanation validation removed, page check removed. D-10 decided in practice: `backend/app/seed_data/reference.json` (vendor master and accounting entries equal to the supplied seed, asserted by a test) is passed with `--reference`.

**Items not closed (Phase 10)**

| Item | Description |
|---|---|
| Clean-checkout run | Not done on a fresh clone; covered by Phase 13 (T-37) |
| Demo on the development database | The demonstration ran on the test database only; no data was written to the development database |
| Reference data storage | Still supplied by file at each command (`--reference`); a stored reference table would remove that |

## Phase 11 — FastAPI & REST API

| ID | Task | Status | Notes |
|---|---|---|---|
| P11-01 | Add FastAPI, uvicorn, python-multipart, httpx (dev); record versions | Done | `uv add` |
| P11-02 | App factory, `/health`, error model, `127.0.0.1` default binding | Done | `create_app`, `/health`, one error shape, loopback default |
| P11-03 | API schemas with money as decimal strings | Done | T-28 passed |
| P11-04 | Upload endpoint with validation | Done | T-29 passed (415, 413, 422) |
| P11-05 | Run endpoints (start as background task, status) | Done | T-30 passed; `prepare_run` + background `execute_run` |
| P11-06 | Read endpoints: documents, transactions, matches, exceptions, findings, tax, review items | Done | documents, transactions with matches, findings (filters), tax, review items, decisions |
| P11-07 | Review decision endpoint; reviewer name required and recorded | Done | blank reviewer is 422; double decision is 409 |
| P11-08 | Report download endpoints; `docs/API_CONTRACT.md`; API tests | Done | `docs/API_CONTRACT.md`; download confined to reports dir (mutation checked) |

Result (12 Dec 2026): `uv run python -m pytest tests -q` -> 273 passed; `tests/integration/test_api.py` 12 passed; ruff clean. Mutations red then restored: download path confinement, Origin check, in-flight resume guard. Review fixes: Origin/Host guard against cross-site and DNS-rebinding requests, in-flight resume guard, ASCII-only bounded item ids, `localhost` origins added.

### Items not closed (Phase 11)

| Item | Description |
|---|---|
| Resume race (partly closed) | An in-process guard returns 409 for a second resume while one is in flight (tested). It does not protect against several API processes; a database claim would |
| Transient resume fault | Any exception in a background resume marks the run `FAILED` (terminal), so recorded decisions cannot be applied; a retryable state is needed |
| Reads not scoped per run | `transactions`, `tax-differences` and counts read the global source tables, not only the run's documents; wrong once two runs hold different data |
| LLM on GET | `GET /findings` and `POST /reports` build narratives, which call the LLM when `LLM_ENABLED=true` (validated, template fallback); no caching |
| Upload hardening | The size cap applies after Starlette spools the body; rejected requests leave empty folders; Windows device names (`CON.pdf`) are not blocked; `application/x-pdf` is refused |
| Reference data silent | Without `REFERENCE_FILE` there is no vendor master or booked tax, so TAX_MISMATCH is absent; `/settings` does not say so |
| Error mapping | Handlers map every `ValueError` to 409 and `LookupError` to 404; dedicated domain exceptions are needed |
| Decision timing | A decision is not checked against the run status |
| Orphaned running runs | A run that was executing when the process died stays `RUNNING`; there is no startup sweep |
| No authentication | Reviewer name is typed text (ADR-10); login and roles are future scope |
| No rate limiting | Local use only |
| Stored uploads | Rejected-but-locked files can remain in `data/uploads`; no retention job |

## Phase 12 — Frontend

| ID | Task | Status | Notes |
|---|---|---|---|
| P12-01 | Verify Node; create `frontend/` (Vite, React, TypeScript, Tailwind); record versions | Done | |
| P12-02 | Design tokens and approved text-safe colours | Done | D-08 |
| P12-03 | Assets copied from `assets/branding/` at build time | Done | No second master |
| P12-04 | Layout: sidebar, top bar, responsive | Done | |
| P12-05 | Reusable components | Done | Spec section 8 |
| P12-06 | Typed API client | Done | |
| P12-07 | Screens: dashboard, audit runs, documents, reconciliation | Done | |
| P12-08 | Screens: anomalies, tax intelligence, audit findings, human review, reports | Done | |
| P12-09 | Frontend tests: build, type check, lint, components, axe, no money computed in UI | Done | T-31..T-34 |

Result (12 Dec 2026): `npm run check` (type check, ESLint, Vitest, build) passed; 56 Vitest tests in 3 files (API contract against the OpenAPI snapshot, no money arithmetic, screen states, review decision flow, axe). Backend snapshot test and the full pytest suite pass. A live `ledgerlens serve` run with the supplied PDFs gave 12 transactions and 8 findings and stopped at `WAITING_FOR_REVIEW`. A test found a real bug (Modal stole focus on every keystroke); fixed. Landing wording that drifted (sign in, prototype, demo) corrected.

### Items not closed (Phase 12)

| Item | Description |
|---|---|
| TypeScript pinned to ^6 | `typescript-eslint` does not support TypeScript 7; install needs `--legacy-peer-deps` for the peer range |
| No run-events endpoint | The workflow progress view was removed; Audit Runs shows status and counts |
| No invoice-position endpoint | The invoice tab of Reconciliation was removed |
| Vector logo (F-05) | Not supplied; PNG logos from `assets/branding/` are used |
| Anomalies, Audit Findings | Only type-checked and build-tested, no component test of their own |
| Bundle size | One chunk over 500 kB; no code splitting |

## Phase 13 — Integration & Testing

| ID | Task | Status | Notes |
|---|---|---|---|
| P13-01 | End-to-end journey with Playwright | Done | T-35 |
| P13-02 | Oracle asserted through the UI and API | Done | |
| P13-03 | Full test suite run; record every result | Done | |
| P13-04 | Security checklist | Done | T-36 |
| P13-05 | `pip-audit` and `npm audit` | Done | |
| P13-06 | Docker Compose for API and built frontend; clean-checkout run | Done | T-37 |
| P13-07 | Documentation consistency check of all docs against the as-built code; requirements check; portfolio sync | Done | Final task; ADR-11; see PLAN §16 |
| P13-08 | Final report; update `MEMORY.md`, README | Done | |

Results (12 Dec 2026):
- T-35: `tests/integration/test_browser_journey.py` runs Playwright (Chromium) against a built web app and a real API on the test database: reviewer name, upload of the supplied PDFs, 8 findings, tax page `₹1,000.00`, 8 approvals, continue, completed, CSV and PDF downloads. A second test, `test_e2e_server.py`, runs the same journey over real HTTP without a browser. Both went red when `TAX_TOLERANCE_INR=2000` removed a finding.
- T-36: `tests/integration/test_security.py` (7 checks: no secret-looking values in tracked files, `.env` and keys ignored, all published ports on 127.0.0.1, loopback API defaults, no payment surface, generic 500 body, upload names confined). `pip-audit` on the exported lock: 4 findings, all `orjson 3.13.0` (PYSEC-2026-4403 to 4406), a transitive dependency of LangGraph and LangChain with no fixed version published. `npm audit`: 0 vulnerabilities.
- T-37: `docker compose up -d --build` built and started PostgreSQL, the one-shot migration, the API (port 8001) and the web app (port 8080); the full demo (upload, 8 findings, tax 1000.00, 8 decisions, resume, completed, CSV and PDF) ran through the containers. Clean-checkout run (12 Dec 2026): `git clone` of the committed repository into a new folder, then `uv sync --frozen` (CLI starts, 165 unit tests passed, ruff clean), `npm ci` and `npm run check` (75 tests passed, build ok), and `docker build` of the backend and frontend images from that clone (both built). The database-backed tests were not re-run in the clone because they need your `.env`.
- Closing round (12 Dec 2026, owner asked to close every item that does not need the owner):
  - Engine scope: records carry `source_document_id`; `list_transactions`, `list_invoices_with_vendor`, `list_accounting_entries` take `run_id`; RECONEX, SENTRIX, TAXORA and the reads pass it. Migration `0003` backfills old rows only when one registered document carries the file name. Tests: same file name in two runs stays apart (mutation: scoping disabled -> red); backfill links the unique match and skips an ambiguous name (mutation: guard `= 1` to `>= 1` -> red).
  - Run robustness: `claim_for_resume` (atomic update) replaces the in-process set; a transient resume fault returns a paused run to `WAITING_FOR_REVIEW`, anything else is `FAILED`; startup sweep `fail_unfinished_runs`. The human-review node no longer records a second INTERRUPTED event or hands the run back to WAITING while it is being resumed. Mutations (claim always true, sweep ignoring RUNNING) -> red.
  - Extraction-failure review in the web app: `review-items` lists `EXTRACTION_FAILURE` while the run waits at that gate; Human Review shows the validation issues and offers Submit correction (JSON) and Abort run.
  - API hardening: domain errors `NotFound`/`RuleViolation`; stream-time body cap (`api/limits.py`); Windows device names refused; `application/x-pdf` accepted; `reference_loaded` in `/settings`; validated LLM narratives cached per client; decisions on a run not waiting for review refused. Each has a test; mutations on the cache, device-name check, body cap and status check -> red.
  - Frontend: Modal focus trap, focus restore and no backdrop dismissal for forms; bell menu `aria-expanded`, Escape and outside click; clickable rows answer Space and mark `aria-current`; screens are lazy-loaded (main chunk 349 kB, no size warning); new tests for Anomalies, Audit Findings, Audit Runs, LiveData, the extraction review, Modal, DataTable and the bell. Mutations on focus restore, Tab wrap, Space key, extraction actions, Escape and the payload pass-through -> red.
  - Results: `uv run python -m pytest tests -q` 299 passed; `npm run check` 99 Vitest tests passed and the build is clean; ruff clean.
- Suites: `uv run python -m pytest tests -q` (299 passed) and `npm run check` (99 Vitest tests).

## Phase 14 — Reporting v2 (ADR-15, Part A)

Status: **verified on 12 December 2026.** Built first, then tested as the owner asked.

| ID | Task | Status | Notes |
|---|---|---|---|
| P14-01 | Assessment, plan, ADR-15 accepted, Part A design | Done | `docs/plans/` |
| P14-02 | `openpyxl`; migrations 0004 (actions) and 0005 (XLSX format check); action repository and service | Done | |
| P14-03 | `domain/exposure.py` (no double counting) | Done | oracle: payment-side 177,000.00; sum of finding amounts 408,100.00; 2 overlaps |
| P14-04 | `ReportData` v2, `labels`, `interpretation` (deterministic plus optional validated, cached overview) | Done | |
| P14-05 | PDF rewrite and charts | Done | rendered and inspected, 11 pages |
| P14-06 | XLSX workbook (6 sheets, native charts, filters, validation, deterministic bytes) | Done | structure inspected with openpyxl; no spreadsheet application available to draw it |
| P14-07 | API (XLSX, actions), OpenAPI snapshot, frontend Reports and actions panel | Done | |
| P14-08 | Tests: `tests/unit/test_exposure.py` (6), `tests/integration/test_reports_v2.py` (12); four older tests updated | Done | |
| P14-09 | Verification | Done | see results |
| P14-10 | Docs: LLD, System_Design, API_CONTRACT, USER_GUIDE, `internal/Phase14`, README, MEMORY, PLAN, Project_Tree, `.env.example`, `CLAUDE.md` (owner-approved edit) | Done | |

Results (12 Dec 2026):
- Focused: exposure 6 passed; reports v2 12 passed; `test_auditra`, `test_persistence`, `test_env_example` and the wrong-gate `test_graph` test 46 passed.
- First full backend run: 317 passed, 4 failed. Causes: three tests still expected XLSX to be unsupported (two in `test_api.py`, one in `test_cli.py`; now `docx`); the narrative-cache test counted model calls and the new report overview added uncached calls (now cached, and the test asserts that a second report adds none); my XLSX determinism test caught that openpyxl stamps a fresh `modified` time (fixed in the zip rewrite).
- Defects found earlier by tests and rendering and fixed: the database check rejected `XLSX` (migration 0005); the management-decisions table overflowed with 500 findings; the chart palette had a doubled `#`; chart labels were cut off; the stacked-chart legend overlapped a bar; amounts in text lacked thousands separators; resolved findings showed no decision because decisions were read for this run only (now read by finding, from any run).
- Final: `uv run python -m pytest tests -q`: **321 passed, 0 failed, 0 skipped**; `npm run check`: tsc, eslint, **123 Vitest tests passed**, build clean; ruff check and format clean.
- Rendering: the sample PDF (cover, KPIs, exposure table, five charts, AI Audit Intelligence, register, finding cards, management decisions, final summary) and the XLSX (six sheets, four native charts, filters, frozen headers, conditional formatting, status dropdown) were produced through the live API; a repeated XLSX request returned the same artifact.
- Limits: the XLSX was not drawn by a spreadsheet application (none installed); AI wording is the deterministic text because EURI stays unverified (ADR-14); free text from earlier runs keeps its stored number format (for example `236000.00`).

## Phase 15 — Metrics and observability (ADR-17, Part B) and EURI chat adapter (ADR-16)

Status: **verified on 12 December 2026.** Built first, then tested as the owner asked.

| Id | Task | Status |
|---|---|---|
| P15-01 | EURI chat adapter behind `LLMClient` (explain, classify, rank); vision refused; ADR-16 | Done (live call not run: no key visible to the app) |
| P15-02 | Metric catalogue (40), `RawFacts` repository, pure calculations, collector with group isolation | Done |
| P15-03 | Alerts (OK, FIRING, UNKNOWN) with thresholds in `config.py` and `.env.example` | Done |
| P15-04 | `GET /api/v1/metrics[?run_id=]`, optional `/metrics/prometheus` (off) | Done |
| P15-05 | Frontend Metrics & Observability page with per-metric explanations, nav entry, contract test | Done |
| P15-06 | PDF "Audit run metrics" section and XLSX "Run Metrics" sheet | Done |
| P15-07 | ADR-17, METRIC_CATALOGUE (generated, test-guarded), METRICS_AND_EVALUATION, OBSERVABILITY_ARCHITECTURE; docs sync; `internal/Phase15` | Done |

Results: `uv run python -m pytest tests -q -p no:cacheprovider`: **344 passed, 0 failed** (23 new: 5 adapter, 10 metric arithmetic, 3 metric docs, 3 metrics API, 2 report consistency and formula injection); `npm run check`: tsc, eslint, **130 Vitest tests passed**, build clean; ruff check and format clean. Defects found by the tests and fixed: a deprecated DISTINCT ON replaced by a max-attempt match; two test expectations that were wrong (a real count of zero is OK, a long metric name wraps in the PDF).

Limits: the Prometheus endpoint and the page were exercised only by tests, not against a running Grafana; node durations are approximate; the EURI live test call has not run.

## Phase 16 — Similarity and evaluation (ADR-18, Part C first slice)

Status: **verified on 12 December 2026.** Built first, then tested as the owner asked.

| Id | Task | Status |
|---|---|---|
| P16-01 | RapidFuzz (`uv add rapidfuzz`), `similarity()` and `score()` with algorithm and confidence band; fuzzy rationale records them | Done |
| P16-02 | Evaluation harness (confusion matrix, precision, recall, F1, INSUFFICIENT_DATA rule) and the synthetic `vendor-name-pairs` set (43 pairs) | Done |
| P16-03 | Metric `qual.vendor_similarity` (kind EVAL) and a "scored on an invented test set" label on the Metrics page | Done |
| P16-04 | ADR-18, `docs/ML_GOVERNANCE.md`, docs sync, `internal/Phase16` | Done |
| P16-05 | Isolation Forest (scikit-learn) | Deferred by owner decision (12 Dec 2026); not installed, not built |

Results: `uv run python -m pytest tests -q -p no:cacheprovider`: **354 passed, 0 failed** (oracle findings unchanged under RapidFuzz); `npm run check`: tsc, eslint, **130 Vitest tests passed**, build clean; ruff clean. Evaluation on the synthetic set at 0.85: precision 0.8571, recall 0.8571, F1 0.8571 (tp 18, fp 3, tn 19, fn 3); weakest scenarios: `legal_suffix` 3 of 6 and `similar_but_distinct` 8 of 11.

Limits: the set is invented and hand-labelled, so the numbers describe the scorer on that set only; the supplied sample is INSUFFICIENT_DATA.

### Items not closed (Phase 16 and the whole project)

| Item | Description |
|---|---|
| EURI verification | Chat, vision and PDF capabilities are unverified and need your API key and a controlled test; vision stays refused; the chat adapter (ADR-16) is built but not confirmed live (ADR-14) |
| Vector logo (F-05) | Not supplied by the owner; PNG logos from `assets/branding/` are used |
| orjson advisories | PYSEC-2026-4403..4406 on orjson 3.13.0; no fixed release exists; transitive via LangGraph; re-audit when one appears |
| Startup sweep scope | The sweep that marks `CREATED`/`RUNNING` runs `FAILED` assumes one API process (ADR-10); with several processes a restart of one could fail a run another is executing |
| REQUEST_MORE_EVIDENCE on a finding | Returns it to OPEN, where it is not decidable again in the queue |
| No run-events or invoice-position endpoint | Progress view and invoice tab were removed from the UI |
| TypeScript 6 and `legacy-peer-deps` | typescript-eslint does not support TypeScript 7 |
| Authentication | None by design (ADR-10); roles and two-person approval are future scope |
| Calibration | Numeric defaults (tolerances, windows, thresholds) are uncalibrated |
| CLAUDE.md drift | It says "Phases 00-10"; `PLAN.md` has 14 phases (00-13). Owner-managed, not edited |
| D-09 | LLD Appendix A source_file defaults: owner decision still open |

- Docs-sync pass after Phase 06 (12 Dec 2026): ADR-12 added; README, MEMORY, Project_Tree, LLD section 15, System_Design and Final_Tech_Stack aligned with Phases 00-06; 170 tests passed, ruff clean. Not closed: HLD/System_Design implementation-status notes land with Phase 07.
