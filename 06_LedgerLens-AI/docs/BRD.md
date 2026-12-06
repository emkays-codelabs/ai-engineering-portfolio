# LedgerLens AI

## Business Requirements Document (BRD)

**Project:** LedgerLens AI — Autonomous Financial Intelligence & Audit Platform
**By:** Saffronyx.in — *Designing Intelligent Systems That Last.*
**Version:** 1.1 | **Status:** Frozen baseline (owner instruction, 06 December 2026; change only with owner approval and an ADR) | **Date:** 06 December 2026
**Supersedes:** the v1.0 draft (removed from the repository; this is the only maintained copy)
**Sources:** `material/Client Requirements Document.pdf` (authoritative brief), `material/02_Synthetic_Bank_Statement.pdf`, `material/03_Synthetic_Vendor_Invoices.pdf`, `material/04_database_schema_and_seed.sql`, `material/README.txt`.

---

## 1. Executive summary

LedgerLens AI is a multi-agent financial audit and reconciliation platform for the fictional company Northwind Learning Labs Pvt. Ltd. It ingests a bank statement PDF and a vendor-invoice PDF, validates the extracted records, stores them with accounting entries in PostgreSQL, reconciles payments against invoices, detects exceptions, and produces an evidence-backed CSV/PDF audit report. Every calculation is deterministic Python/SQL; AI is used only to interpret and explain; a human approves every material outcome. It is an educational prototype on fictional data, not a production financial or tax system.

**Business context**

```mermaid
flowchart LR
  BS[Bank statement PDF] --> LL
  INV[Vendor invoice PDF] --> LL
  GL[(Accounting entries)] --> LL
  LL["LedgerLens AI: extract, validate, reconcile, detect"] --> RPT["Audit report: CSV and PDF"]
  LL --> RV[Human review queue]
  RV -->|decisions| LL
```

## 2. Business problem

Comparing bank statements, invoices and ledger entries by hand is slow and inconsistent. Duplicate-looking payments, overpayments, partial payments, missing payments, unmatched debits and tax differences are easy to miss, and findings are hard to trace back to source evidence.

## 3. Business objectives

| ID | Objective |
|---|---|
| BO-01 | Automate extraction of bank transactions and invoice information |
| BO-02 | Reconcile bank transactions with invoices and accounting entries |
| BO-03 | Detect duplicate candidates, overpayments, partial payments, unmatched debits and unpaid invoices |
| BO-04 | Compare invoice tax components with accounting tax entries |
| BO-05 | Preserve source references, matching rationale and confidence |
| BO-06 | Require human approval before resolving exceptions or changing financial records |
| BO-07 | Generate downloadable CSV/PDF audit reports |
| BO-08 | Use AI safely: never for arithmetic, never as the authority for a financial decision |

## 4. Stakeholders

Finance user/accountant (supplies records, investigates); auditor/reviewer (decides on exceptions); audit manager (oversees approval); system administrator (configuration); project/product owner (accepts scope and deliverables).

## 5. Scope

**In scope:** PDF ingestion; extraction and validation (including statement balance integrity); PostgreSQL persistence; deterministic matching cascade with bounded retry; partial-payment, overpayment and duplicate-candidate detection; unmatched and unpaid identification; tax comparison; suspicious-transaction rules; categorization of non-invoice bank items; evidence traceability; human review with interrupt/resume; checkpointing; CSV/PDF reporting; a CLI.

**Out of scope:** real bank connectivity; initiating payments or refunds; automatic ledger modification; tax filing; legally binding audit opinions; autonomous financial approvals; a web dashboard or public API (future); RAG, vector search and embeddings (future).

## 6. Business requirements

| ID | Requirement | Note |
|---|---|---|
| BR-001 | Extract all supplied bank transactions and invoice headers, retaining source file and page | |
| BR-002 | Validate extracted records and represent missing or malformed fields | |
| BR-003 | Persist vendors, invoices, bank transactions, accounting entries, matches and exceptions in a relational database | PostgreSQL |
| BR-004 | Make ingestion idempotent so reruns do not duplicate source records | |
| BR-005 | Support exact, partial, fuzzy/ambiguous and unmatched outcomes; never match on amount alone | |
| BR-006 | Detect duplicate-payment candidates using reference, vendor, amount, date, bank reference and reversal context; never auto-delete | |
| BR-007 | Compare invoice GST components with accounting tax entries and quantify differences | |
| BR-008 | Categorize non-invoice bank items (customer receipts, GST payments, bank charges) without raising them as unresolved exceptions | refined |
| BR-009 | Link every finding to all its source records and explain the rationale | |
| BR-010 | Require human approval before exception resolution, ledger changes or payment/refund initiation | |
| BR-011 | Generate a summary, exception register, transaction-level evidence, suggested next action and CSV/PDF report | |
| BR-012 | Demonstrate LangGraph state, conditional routing, bounded cycles, checkpointing and interrupt/resume | |
| BR-013 | Include at least eight tests, including edge cases and malformed input | 27 designed |
| BR-014 | Detect overpayment as its own exception type, distinct from duplicate candidates | new |
| BR-015 | Validate statement integrity: opening balance + credits − debits = closing balance | new |
| BR-016 | Make derived records (matches, exceptions) idempotent across reruns and workflow resumes | new |
| BR-017 | Use PostgreSQL as the only application database, with decimal-safe money (`NUMERIC(18,2)`, `Decimal`) | new |
| BR-018 | Keep the LLM layer provider-independent and guard-railed; all model output is untrusted until validated | new |
| BR-019 | Operate through a CLI; record the reviewer identity on every decision | new |
| BR-020 | Keep the matching cascade (one deterministic pass) separate from the bounded retry (changed parameters) | new |

## 7. Business rules

- SQL/Python performs all arithmetic and matching; the LLM interprets ambiguous evidence and writes explanations.
- Matching cascade (assignment order): exact reference + exact amount; exact reference + partial amount (aggregation); vendor + amount + date window; fuzzy candidate for review; otherwise unmatched.
- A retry must change a parameter or input; repeating an identical operation is not a retry. Human review is a routing outcome, not a retry.
- Direction, vendor identity, reference, date tolerance and payment context are all required; **amount alone never matches**.
- Not every same-amount payment is a duplicate. A duplicate is a *candidate* until a human verifies it; it is never treated as confirmed fraud.
- High-risk findings pause for human review. The system must not move money.

## 8. Supplied training data and expected findings

The statement holds 12 transactions for 01–30 April 2026 (opening ₹500,000.00, closing ₹21,210.00); the invoice bundle holds 7 invoices. The planted cases are expected to be **discovered**, not hardcoded. The expected-findings oracle is in `LLD.md` §14:

| Case | Expected |
|---|---|
| INV-101 paid twice (TXN-001, TXN-010, 16 days apart) | Overpayment ₹118,000 and a duplicate candidate |
| INV-102 paid twice (TXN-002, TXN-003, same day) | Overpayment ₹23,600 and a duplicate candidate |
| INV-103 partial (TXN-005) | Paid ₹59,000; outstanding ₹59,000 |
| TXN-008 UNKNOWN CONSULTING, no reference | Unmatched debit ₹35,400 — not matched to INV-105 despite the equal amount |
| INV-107 | Unpaid, ₹29,500 |
| INV-106 | Tax mismatch ₹1,000 (invoice 9,000 vs booked 8,000) |
| TXN-004 | Customer receipt (credit), not an invoice payment |
| TXN-006, TXN-009 | GST/statutory payment; bank service charge |

## 9. Success and acceptance criteria

1. All 12 transactions and 7 invoice headers are extracted and validated with source references.
2. Records persist in PostgreSQL; rerunning ingestion creates no duplicates; reruns create no duplicate matches or exceptions.
3. Exact, partial, ambiguous and unmatched matches are separate, each with rationale and confidence.
4. Duplicate candidates carry evidence and are never deleted automatically; overpayments are separate findings.
5. Tax differences are quantified invoice by invoice.
6. Every finding links to all its source transaction/invoice/accounting identifiers.
7. LangGraph demonstrates state, conditional edges, two bounded cycles, PostgreSQL checkpointing and human interrupt/resume after a process restart.
8. The 27 designed tests pass (assignment minimum: eight), including a deliberately malformed input.
9. Deliverables: source code and README; ER diagram and schema/seed; LangGraph architecture and state explanation; audit report; tests and results; short demo (a clean path, an exception path with approval/resume, and a malformed-input path).

## 10. Risks and constraints

| Risk | Mitigation |
|---|---|
| PDF extraction errors | Validation; fallback parser; bounded repair; human correction |
| False-positive matching or duplicates | Rationale and confidence stored; ambiguous cases require review |
| LLM hallucination | LLM never computes; output validated against schema, `Decimal` checks and source evidence |
| EURI API behaviour unverified | Behind `LLMClient`; fake client for tests; capabilities marked UNVERIFIED until checked |
| Dependency compatibility on Python 3.12.x | Ad hoc smoke test passed on 06 Dec 2026; keep T-26 as a repository test |
| Workflow failure | Checkpointing, bounded retries, explicit failed state |
| Financial safety | No payment/refund tool; no automatic ledger mutation |

## 11. Assumptions and approval

The prototype uses the supplied fictional dataset. PostgreSQL, Python 3.12.x, uv, a CLI-first MVP and the EURI API are decided (`Final_Tech_Stack.md`). Approval status: draft; business owner, product owner and technical lead review are pending.

## 12. Change log from v1.0

PostgreSQL replaces SQLite; BR-014 to BR-020 added; BR-008 refined; overpayment added to the expected findings (INV-101, INV-102); CLI-first scope stated; RAG/vector search explicitly out of scope.

---

**End of Business Requirements Document (BRD) — LedgerLens AI**
