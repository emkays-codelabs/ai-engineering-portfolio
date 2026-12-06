# LedgerLens AI

## Product Requirements Document (PRD)

**Project:** LedgerLens AI — Autonomous Financial Intelligence & Audit Platform
**By:** Saffronyx.in — *Designing Intelligent Systems That Last.*
**Version:** 1.1 | **Status:** Frozen baseline (owner instruction, 06 December 2026; change only with owner approval and an ADR) | **Date:** 06 December 2026
**Supersedes:** the v1.0 draft (removed from the repository; this is the only maintained copy)

---

## 1. Product overview

LedgerLens AI helps a finance or audit user ingest a bank statement and vendor invoices, reconcile them with accounting records, investigate exceptions and export a traceable audit report. The MVP is operated from a **CLI**. Primary users: finance operator/accountant, auditor/reviewer, audit manager, system administrator.

## 2. Goals and non-goals

**Goals:** reliable intake; explainable reconciliation; exception discovery; tax comparison; evidence traceability; safe human review; exportable reports.

**Non-goals (MVP):** moving money; filing taxes; replacing auditors; automatic ledger changes; live bank integration; a web UI or public API; RAG, vector search or embeddings.

## 3. User journeys (CLI)

| Journey | Steps |
|---|---|
| **A — Clean run** | `ledgerlens run` with a clean fixture → no HIGH findings → report generated → `COMPLETED` |
| **B — Exception run with human review** | `run` on the supplied dataset → eight findings → `WAITING_FOR_REVIEW` → `review list` → `review submit` per item (reviewer identity required) → `resume` → report → `COMPLETED` or `COMPLETED_WITH_OPEN_ITEMS` |
| **C — Failed extraction** | `run` on a malformed fixture → validation fails → changed-strategy repair (bounded) → still failing → human correction or abort → resume from checkpoint |
| **D — Restart safety** | Process stops while waiting for review → a new process resumes the same run with no duplicate rows |

**User journeys A to D**

```mermaid
flowchart TD
  R["ledgerlens run"] --> V{Extraction valid?}
  V -->|no| RP[Bounded repair, new strategy each time]
  RP --> V2{Fixed?}
  V2 -->|yes| REC
  V2 -->|no| HC["Human correction or abort"]
  HC -->|corrected| V
  V -->|yes| REC[Reconcile and analyse]
  REC --> H{HIGH finding?}
  H -->|"no (journey A)"| REP[Report]
  REP --> DONE[COMPLETED]
  H -->|"yes (journey B)"| WAIT[WAITING_FOR_REVIEW]
  WAIT --> SUB["review submit"]
  SUB --> RES["resume (journey D: may be a new process)"]
  RES --> REP2[Report]
  REP2 --> DONE2["COMPLETED or COMPLETED_WITH_OPEN_ITEMS"]
```

## 4. Functional requirements

| ID | Requirement |
|---|---|
| FR-001 | **Intake:** accept a bank-statement PDF and a vendor-invoice PDF; validate type and size; hash and register files; record the audit period |
| FR-002 | **Extraction:** transaction id/date/mode/payee/reference/direction/amount/bank reference; statement opening and closing balance; invoice number/vendor/date/taxable value/CGST/SGST/total and available line items |
| FR-003 | **Provenance:** keep source filename, page and record key for every extracted record |
| FR-004 | **Validation:** required fields, types, non-negative amounts, DR/CR direction, invoice total = taxable + CGST + SGST; record errors, never silently drop records |
| FR-005 | **Persistence:** load vendors, invoices, transactions and accounting entries into PostgreSQL; enforce keys and relationships; idempotent imports; never overwrite on a content conflict |
| FR-006 | **Reconciliation:** one deterministic matching cascade with configurable amount tolerance and date window; exact, partial (several payments to one invoice), surplus, fuzzy candidate, non-invoice and unmatched outcomes; one payment covering several invoices is not supported in the MVP (future scope) |
| FR-007 | **Match explanation:** store match type, matched amount, confidence, rationale and linked source ids |
| FR-008 | **Duplicate detection:** candidate repeated payments from multiple signals and reversal/credit context; explain each flag |
| FR-009 | **Exception analysis:** unmatched debits, unpaid invoices, partial payments, amount mismatches, tax mismatches, suspicious transactions |
| FR-010 | **Categorization:** classify customer receipts, GST/statutory payments and bank charges separately; they raise no exception by themselves |
| FR-011 | **Tax review:** compare invoice CGST + SGST with booked tax; quantify variance with `Decimal` |
| FR-012 | **Human review:** pause for high-risk or ambiguous cases; persist reviewer, decision, timestamp and comment |
| FR-013 | **Reporting:** period summary, exception register, transaction-level evidence, suggested next actions, CSV and PDF |
| FR-014 | **Workflow:** LangGraph state, conditional routes, bounded cycles, PostgreSQL checkpointing, interrupt/resume |
| FR-015 | **Observability:** run status, node outcomes, errors, retries and timestamps in `workflow_events` |
| FR-016 | **Balance validation:** opening balance + credits − debits must equal closing balance |
| FR-017 | **Overpayment:** detect payments exceeding an invoice total; report the surplus; separate from duplicate candidates |
| FR-018 | **Cascade versus retry:** a bounded retry changes parameters or inputs, records the reason, detects no-progress and escalates; it never confirms an uncertain match |
| FR-019 | **LLM layer:** provider-independent `LLMClient`; `FakeLLMClient` for tests; validate every model output before use |
| FR-020 | **Derived-record idempotency:** exception fingerprints and unique match keys so reruns and resumes create no duplicate findings |
| FR-021 | **CLI:** commands `db upgrade`, `run`, `status`, `review list`, `review submit`, `resume`, `report` (LLD §13) |

## 5. Business and user rules

LLMs never perform arithmetic that SQL/Python can. Fuzzy candidates are never silently accepted. Duplicate candidates are never deleted or declared fraudulent automatically. Only an authorized human action may resolve an exception or authorize a ledger change; the prototype executes no payment or refund. Every report finding traces to source records.

## 6. Product modules (CLI-first)

| Module | MVP form |
|---|---|
| Audit workspace | `run`, `status` |
| Document intake | `run` registers and hashes the files |
| Extraction and validation | validation issues listed in `status` and the report |
| Reconciliation | matches by type in the report |
| Exception center | exception register (CSV/PDF); `review list` |
| Human review | `review list`, `review submit`, `resume` |
| Reports | `report --format csv,pdf` |
| Administration | configuration file and environment |

A web dashboard, role-based permissions and a FastAPI interface are **future scope**.

## 7. Information requirements

Core entities: vendors, invoices, bank_statements, bank_transactions, accounting_entries, reconciliation_matches, audit_exceptions plus run, workflow, review and report tables (17 in total; `LLD.md` §10). Money is `NUMERIC(18,2)` in PostgreSQL and `Decimal` in Python; no binary floating point.

## 8. Non-functional requirements

Reliability (idempotent ingestion; resume from checkpoints). Auditability (provenance, decisions and tool outcomes retained; append-only history). Security (controlled uploads; secrets in the environment; no sensitive content in logs). Correctness (deterministic arithmetic unit-tested). Explainability (reason and linked evidence on every exception). Maintainability (separate extraction, domain, persistence, orchestration, reporting). Performance (sized for the supplied dataset; no production throughput claim).

## 9. Acceptance criteria

1. All 12 transactions and 7 invoice headers are represented after extraction and validation; the statement balance check passes.
2. Rerunning ingestion, reconciliation or a resumed workflow creates no duplicates.
3. All planted case categories are surfaced by logic, not hardcoded ids, and match the oracle (`LLD.md` §14: exactly eight exceptions).
4. Partial payments, overpayments and duplicate candidates are distinct outcomes.
5. Tax variance is calculated and shown with invoice-level evidence.
6. At least eight automated tests pass; 27 are designed (success, edge, retry, malformed, restart, idempotency, fake-LLM).
7. The demo shows a clean path, an exception path with human approval/resume, and a malformed-input repair path.

## 10. MVP prioritization

| Priority | Scope |
|---|---|
| P0 | intake, extraction, validation, PostgreSQL, deterministic reconciliation, duplicate/overpayment/anomaly checks, tax comparison, evidence, human interrupt/resume, report, tests, CLI |
| P1 | review dashboard, configurable tolerance UI, richer filtering, role-based permissions, FastAPI |
| P2 | one payment settling several invoices, CSV/XLSX imports, OCR engine comparison, two-person approvals, accounting integrations, EURI Vision for scanned PDFs, embeddings/RAG |

## 11. Decisions and open items

| Item | Status |
|---|---|
| Interface | **Decided:** CLI-first |
| Database | **Decided:** PostgreSQL |
| LLM provider | **Decided:** Euron EURI via `LLMClient`; API details UNVERIFIED |
| Numeric defaults (tolerances, windows, confidence, severity) | Initial defaults set in `LLD.md` §2; uncalibrated |
| Python | **Decided:** 3.12.x (`>=3.12,<3.13`); ad hoc dependency smoke test passed on 06 Dec 2026; T-26 repository test pending |

## 12. Traceability matrix (BR → FR → component → test)

| BR | FR | Component | Tests |
|---|---|---|---|
| BR-001 | FR-001, 002, 003 | DOCUVISION: `extraction_node` | T-01, T-02 |
| BR-002 | FR-004 | `validation_node`, Pydantic | T-03, T-04, T-05, T-06 |
| BR-003 | FR-005 | `database_load_node`, repositories, Alembic | T-13, T-19 |
| BR-004 | FR-005, FR-020 | idempotency keys | T-19 |
| BR-005 | FR-006, FR-007 | RECONEX: `reconciliation_node` | T-07, T-08, T-09, T-13, T-14, T-22, T-23 |
| BR-006 | FR-008 | SENTRIX: `anomaly_analysis_node` | T-10 |
| BR-007 | FR-011 | TAXORA: `tax_analysis_node` | T-16 |
| BR-008 | FR-010 | categorizer in `database_load_node` | T-15 |
| BR-009 | FR-007, FR-009, FR-020 | `exception_sources`, exception service | T-24 |
| BR-010 | FR-012 | `human_review_node` | T-18 |
| BR-011 | FR-013 | `report_generation_node` | T-24, T-27 |
| BR-012 | FR-014 | LangGraph graph, checkpointer | T-17, T-18, T-25 |
| BR-013 | all | test suite (`LLD.md` §15) | all |
| BR-014 | FR-017 | SENTRIX | T-11, T-12 |
| BR-015 | FR-016 | `validation_node` | T-06 |
| BR-016 | FR-020 | fingerprints, upserts | T-19 |
| BR-017 | FR-005 | PostgreSQL, Alembic | T-19, T-26 |
| BR-018 | FR-019 | `LLMClient`, `FakeLLMClient` | T-20, T-21 |
| BR-019 | FR-021 | Typer CLI | T-18 |
| BR-020 | FR-018 | `retry_decision_node`, `investigation_node` | T-17 |

Test definitions: `LLD.md` §15. Test status: none executed yet.

---

**End of Product Requirements Document (PRD) — LedgerLens AI**
