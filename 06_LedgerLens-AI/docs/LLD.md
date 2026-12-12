# LedgerLens AI

## Low-Level Design (LLD)

**Project:** LedgerLens AI — Autonomous Financial Intelligence & Audit Platform
**By:** Saffronyx.in — *Designing Intelligent Systems That Last.*
**Version:** 1.1 | **Status:** Living document (ADR-11, 07 December 2026; updated in the same change as the code) | **Date:** 06 December 2026
**Supersedes:** the v1.0 draft (removed from the repository; this is the only maintained copy). Technology decisions: `Final_Tech_Stack.md`.

This is the **canonical** definition of the workflow graph, the database, the matching rules and the expected findings. HLD, System Design, PRD and BRD must agree with this document; where they differ, this document wins and the other is a defect.

---

## 1. Canonical terms

| Term | Values |
|---|---|
| Agents (exactly six) | NEXUS, DOCUVISION, RECONEX, SENTRIX, TAXORA, AUDITRA |
| Workflow nodes (exactly fourteen) | `intake_node`, `extraction_node`, `validation_node`, `repair_node`, `database_load_node`, `reconciliation_node`, `retry_decision_node`, `investigation_node`, `tax_analysis_node`, `anomaly_analysis_node`, `audit_review_node`, `human_review_node`, `report_generation_node`, `completion_node` |
| Transaction categories (`txn_category`) | `VENDOR_PAYMENT`, `CUSTOMER_RECEIPT`, `GST_STATUTORY_PAYMENT`, `BANK_CHARGE`, `OTHER` |
| Match types | `EXACT_REF_AMOUNT`, `PARTIAL_REF`, `REF_SURPLUS`, `VENDOR_AMOUNT_WINDOW`, `FUZZY_CANDIDATE`, `NON_INVOICE`, `UNMATCHED` |
| Exception types | `DUPLICATE_PAYMENT_CANDIDATE`, `OVERPAYMENT`, `PARTIAL_PAYMENT`, `UNMATCHED_BANK_DEBIT`, `UNPAID_INVOICE`, `AMOUNT_MISMATCH`, `TAX_MISMATCH`, `UNKNOWN_VENDOR_OR_REFERENCE`, `SUSPICIOUS_TRANSACTION`, `AMBIGUOUS_MATCH_CANDIDATE` |
| Exception status | `OPEN`, `UNDER_REVIEW`, `RESOLVED`, `DISMISSED` (the last two only by a human) |
| Severity | `LOW`, `MEDIUM`, `HIGH` |
| Run status | `CREATED`, `RUNNING`, `WAITING_FOR_REVIEW`, `COMPLETED`, `COMPLETED_WITH_OPEN_ITEMS`, `FAILED` |
| Review decisions | `APPROVE`, `REJECT`, `REQUEST_MORE_EVIDENCE`, `CORRECT`, `ABORT` |
| Error categories | `FILE_INVALID`, `PDF_PARSE_FAILED`, `EXTRACTION_INCOMPLETE`, `VALIDATION_FAILED`, `DB_CONSTRAINT_FAILED`, `MATCHING_FAILED`, `LLM_RESPONSE_INVALID`, `REVIEW_REQUIRED`, `REPORT_FAILED` |

Non-invoice bank items (customer receipts, GST payments, bank charges) are **categories**, not exceptions. They never become unresolved findings by themselves.

## 2. Configuration

All thresholds are configuration with the defaults below. The defaults are **initial, uncalibrated values**; the assignment prescribes none of them except the ±5-day example. Calibrate before any real use. Configuration is hashed into `audit_runs.config_hash`.

| Key | Default | Meaning |
|---|---|---|
| `AMOUNT_TOLERANCE_INR` | `0.00` | Allowed difference for "exact" amount equality |
| `TAX_TOLERANCE_INR` | `0.01` | Allowed rounding difference for tax comparison (the starter SQL uses 0.01) |
| `DATE_WINDOW_DAYS` | `5` | Stage-3 window (assignment example) |
| `RETRY_DATE_WINDOWS` | `[10, 15]` | Date window used by retry attempts 1 and 2 |
| `FUZZY_MIN_SIMILARITY` | `0.85` | Name/reference similarity for a fuzzy candidate; retry attempt 2 uses `0.80` |
| `MIN_CONFIDENCE_AUTO` | `0.90` | Below this a candidate needs human acceptance |
| `MAX_EXTRACTION_REPAIRS` | `2` | Bound for cycle 1 |
| `MAX_RECONCILIATION_RETRIES` | `2` | Bound for cycle 2 |
| `MAX_REVIEWER_INVESTIGATIONS` | `1` | Bound for reviewer-requested investigation |
| `DUPLICATE_CLOSE_DAYS` | `3` | Repeat payments this close are "close" |
| `DUPLICATE_LOOKBACK_DAYS` | `30` | Repeat payments beyond this are not duplicate candidates |
| `UNUSUAL_AMOUNT_MULTIPLE` | `5` | Suspicion rule: amount above N times the vendor's median invoice |
| `HIGH_RISK_SEVERITIES` | `["HIGH"]` | Severities that force the human-review gate |
| `LLM_ENABLED` / `EURI_VISION_ENABLED` | `false` / `false` | The pipeline must work fully with both off |

## 3. Graph state

State holds **identifiers, counters, hashes and statuses**. PostgreSQL holds the records; state is never the source of financial truth.

```text
run_id: UUID                     thread_id: str (= str(run_id))
period_start: date               period_end: date
input_files: list[SourceFile]    # name, sha256, doc_type, page_count
status: RunStatus                error: StructuredError | None
# cycle 1 (extraction)
validation_issue_ids: list[int]  repair_attempts: int   max_extraction_repairs: int
extraction_strategy_log: list[AttemptRecord]      # strategy, reason, outcome per attempt
# cycle 2 (reconciliation)
reconciliation_attempts: int     max_reconciliation_retries: int
last_result_hash: str | None     retry_log: list[RetryRecord]   # attempt, params, reason, outcome
reviewer_investigations: int
# findings
exception_ids: list[int]         tax_difference_ids: list[int]
pending_review_items: list[ReviewItem]
review_decisions: list[ReviewDecision]
extracted: dict                  # transient, pre-load records as JSON (ADR-13)
files: dict                      # input paths
decisions_consumed: int          # how many stored decisions the graph has used
report_artifacts: list[ReportArtifact]
```

`AttemptRecord` and `RetryRecord` are how the graph satisfies "record why the graph looped".

## 4. Canonical workflow

<div style="overflow-x:auto">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1320 790" width="1320" height="790" style="width:100%;max-width:1320px" role="img" aria-labelledby="t-workflow1 d-workflow1"><title id="t-workflow1">LedgerLens AI canonical LangGraph workflow</title><desc id="d-workflow1">Fourteen workflow nodes with the extraction repair cycle, the reconciliation retry cycle and the human review interrupt</desc>
<style>
  .ll-bg{fill:#ffffff}
  .ll-txt{fill:#0f172a;font-family:Consolas,Menlo,monospace}
  .ll-sans{fill:#0f172a;font-family:Segoe UI,Helvetica,Arial,sans-serif}
  .ll-muted{fill:#475569;font-family:Segoe UI,Helvetica,Arial,sans-serif}
  .ll-line{stroke:#334155;fill:none;stroke-width:1.6}
  .ll-dash{stroke:#64748b;fill:none;stroke-width:1.4;stroke-dasharray:6 4}
  .ll-arrowfill{fill:#334155}
  .ll-box{fill:#ffffff;stroke:#334155;stroke-width:1.4}
  .ll-h-blue{fill:#1d4ed8}.ll-h-purple{fill:#6d28d9}.ll-h-orange{fill:#c2410c}
  .ll-n-det{fill:#dbeafe;stroke:#1d4ed8;stroke-width:1.6}
  .ll-n-llm{fill:#fef3c7;stroke:#b45309;stroke-width:1.6}
  .ll-n-human{fill:#fce7f3;stroke:#be185d;stroke-width:1.6}
  .ll-n-end{fill:#dcfce7;stroke:#15803d;stroke-width:1.6}
  .ll-badge{fill:#ffffff;stroke:#0f172a;stroke-width:1.4}
  .ll-hdrtxt{fill:#ffffff;font-family:Segoe UI,Helvetica,Arial,sans-serif;font-weight:700}
  @media (prefers-color-scheme: dark){
    .ll-bg{fill:#0f172a}.ll-txt,.ll-sans{fill:#e2e8f0}.ll-muted{fill:#94a3b8}
    .ll-line{stroke:#cbd5e1}.ll-dash{stroke:#94a3b8}.ll-arrowfill{fill:#cbd5e1}
    .ll-box{fill:#1e293b;stroke:#94a3b8}
    .ll-n-det{fill:#1e3a8a;stroke:#93c5fd}.ll-n-llm{fill:#78350f;stroke:#fcd34d}
    .ll-n-human{fill:#831843;stroke:#f9a8d4}.ll-n-end{fill:#14532d;stroke:#86efac}
    .ll-badge{fill:#0f172a;stroke:#e2e8f0}
  }
</style>
<defs>
  <marker id="arr-workflow1" markerWidth="9" markerHeight="7" refX="8" refY="3.5" orient="auto">
    <polygon points="0 0,9 3.5,0 7" class="ll-arrowfill"/>
  </marker>
</defs>
<rect class="ll-bg" width="1320" height="790"/>
<text class="ll-sans" x="30" y="30" font-size="17" text-anchor="start" font-weight="700">LedgerLens AI — canonical LangGraph workflow (14 nodes)</text>
<rect class="ll-n-det" x="90" y="70" width="190" height="48" rx="9"/>
<text class="ll-txt" x="185.0" y="91" font-size="12" text-anchor="middle" font-weight="700">intake_node</text>
<text class="ll-muted" x="185.0" y="108" font-size="9.5" text-anchor="middle" font-weight="400">NEXUS</text>
<rect class="ll-n-det" x="330" y="70" width="190" height="48" rx="9"/>
<text class="ll-txt" x="425.0" y="91" font-size="12" text-anchor="middle" font-weight="700">extraction_node</text>
<text class="ll-muted" x="425.0" y="108" font-size="9.5" text-anchor="middle" font-weight="400">DOCUVISION</text>
<rect class="ll-n-det" x="570" y="70" width="190" height="48" rx="9"/>
<text class="ll-txt" x="665.0" y="91" font-size="12" text-anchor="middle" font-weight="700">validation_node</text>
<text class="ll-muted" x="665.0" y="108" font-size="9.5" text-anchor="middle" font-weight="400">DOCUVISION</text>
<rect class="ll-n-det" x="810" y="70" width="190" height="48" rx="9"/>
<text class="ll-txt" x="905.0" y="91" font-size="12" text-anchor="middle" font-weight="700">database_load_node</text>
<text class="ll-muted" x="905.0" y="108" font-size="9.5" text-anchor="middle" font-weight="400">platform service</text>
<rect class="ll-n-det" x="1050" y="70" width="190" height="48" rx="9"/>
<text class="ll-txt" x="1145.0" y="91" font-size="12" text-anchor="middle" font-weight="700">reconciliation_node</text>
<text class="ll-muted" x="1145.0" y="108" font-size="9.5" text-anchor="middle" font-weight="400">RECONEX</text>
<rect class="ll-n-llm" x="450" y="230" width="190" height="48" rx="9"/>
<text class="ll-txt" x="545.0" y="251" font-size="12" text-anchor="middle" font-weight="700">repair_node</text>
<text class="ll-muted" x="545.0" y="268" font-size="9.5" text-anchor="middle" font-weight="400">DOCUVISION  (vision optional)</text>
<rect class="ll-n-llm" x="780" y="230" width="190" height="48" rx="9"/>
<text class="ll-txt" x="875.0" y="251" font-size="12" text-anchor="middle" font-weight="700">investigation_node</text>
<text class="ll-muted" x="875.0" y="268" font-size="9.5" text-anchor="middle" font-weight="400">RECONEX  (LLM ranking optional)</text>
<rect class="ll-n-det" x="1050" y="230" width="190" height="48" rx="9"/>
<text class="ll-txt" x="1145.0" y="251" font-size="12" text-anchor="middle" font-weight="700">retry_decision_node</text>
<text class="ll-muted" x="1145.0" y="268" font-size="9.5" text-anchor="middle" font-weight="400">NEXUS</text>
<rect class="ll-n-llm" x="1050" y="400" width="190" height="48" rx="9"/>
<text class="ll-txt" x="1145.0" y="421" font-size="12" text-anchor="middle" font-weight="700">tax_analysis_node</text>
<text class="ll-muted" x="1145.0" y="438" font-size="9.5" text-anchor="middle" font-weight="400">TAXORA  (explanation optional)</text>
<rect class="ll-n-llm" x="810" y="400" width="190" height="48" rx="9"/>
<text class="ll-txt" x="905.0" y="421" font-size="12" text-anchor="middle" font-weight="700">anomaly_analysis_node</text>
<text class="ll-muted" x="905.0" y="438" font-size="9.5" text-anchor="middle" font-weight="400">SENTRIX  (explanation optional)</text>
<rect class="ll-n-llm" x="570" y="400" width="190" height="48" rx="9"/>
<text class="ll-txt" x="665.0" y="421" font-size="12" text-anchor="middle" font-weight="700">audit_review_node</text>
<text class="ll-muted" x="665.0" y="438" font-size="9.5" text-anchor="middle" font-weight="400">AUDITRA  (narrative via LLM)</text>
<rect class="ll-n-det" x="330" y="400" width="190" height="48" rx="9"/>
<text class="ll-txt" x="425.0" y="421" font-size="12" text-anchor="middle" font-weight="700">report_generation_node</text>
<text class="ll-muted" x="425.0" y="438" font-size="9.5" text-anchor="middle" font-weight="400">reporting service</text>
<rect class="ll-n-end" x="90" y="400" width="190" height="48" rx="9"/>
<text class="ll-txt" x="185.0" y="421" font-size="12" text-anchor="middle" font-weight="700">completion_node</text>
<text class="ll-muted" x="185.0" y="438" font-size="9.5" text-anchor="middle" font-weight="400">NEXUS</text>
<rect class="ll-n-human" x="570" y="560" width="190" height="48" rx="9"/>
<text class="ll-txt" x="665.0" y="581" font-size="12" text-anchor="middle" font-weight="700">human_review_node</text>
<text class="ll-muted" x="665.0" y="598" font-size="9.5" text-anchor="middle" font-weight="400">NEXUS  (interrupt gate)</text>
<circle class="ll-n-end" cx="30" cy="94" r="12"/><text class="ll-sans" x="30" y="98" font-size="11" text-anchor="middle" font-weight="700">S</text>
<polyline class="ll-line" points="42,94 90,94" marker-end="url(#arr-workflow1)"/>
<polyline class="ll-line" points="280,94 330,94" marker-end="url(#arr-workflow1)"/>
<polyline class="ll-line" points="520,94 570,94" marker-end="url(#arr-workflow1)"/>
<polyline class="ll-line" points="760,94 810,94" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="785.0" y="86" font-size="10" text-anchor="middle" font-weight="400">valid</text>
<polyline class="ll-line" points="1000,94 1050,94" marker-end="url(#arr-workflow1)"/>
<polyline class="ll-line" points="1190,118 1190,230" marker-end="url(#arr-workflow1)"/>
<text class="ll-muted" x="1182" y="178" font-size="10" text-anchor="end" font-weight="400">every pass</text>
<polyline class="ll-line" points="620,118 620,230" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="628" y="172" font-size="10" text-anchor="start" font-weight="400">invalid &amp; repairable</text>
<polyline class="ll-line" points="480,230 480,118" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="472" y="172" font-size="10" text-anchor="end" font-weight="400">re-extract (cycle 1)</text>
<polyline class="ll-line" points="1050,254 970,254" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="1010.0" y="246" font-size="10" text-anchor="middle" font-weight="400">retry</text>
<polyline class="ll-line" points="875,230 875,170 1090,170 1090,118" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="885" y="162" font-size="10" text-anchor="start" font-weight="400">re-run with changed parameters (cycle 2)</text>
<polyline class="ll-line" points="1190,278 1190,400" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="1182" y="332" font-size="10" text-anchor="end" font-weight="400">resolved / retries exhausted /</text>
<text class="ll-sans" x="1182" y="346" font-size="10" text-anchor="end" font-weight="400">no progress</text>
<polyline class="ll-line" points="1050,424 1000,424" marker-end="url(#arr-workflow1)"/>
<polyline class="ll-line" points="810,424 760,424" marker-end="url(#arr-workflow1)"/>
<polyline class="ll-line" points="570,424 520,424" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="545.0" y="392" font-size="10" text-anchor="middle" font-weight="400">no high-risk</text>
<polyline class="ll-line" points="330,424 280,424" marker-end="url(#arr-workflow1)"/>
<polyline class="ll-line" points="665,448 665,560" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="675" y="505" font-size="10" text-anchor="start" font-weight="400">high-risk / unresolved</text>
<polyline class="ll-line" points="570,574 425,574 425,448" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="435" y="520" font-size="10" text-anchor="start" font-weight="400">approved / rejected</text>
<polyline class="ll-line" points="570,600 185,600 185,448" marker-end="url(#arr-workflow1)"/>
<text class="ll-sans" x="195" y="584" font-size="10" text-anchor="start" font-weight="400">abort</text>
<polyline class="ll-line" points="130,448 130,500" marker-end="url(#arr-workflow1)"/>
<circle class="ll-n-end" cx="130" cy="514" r="12"/>
<text class="ll-sans" x="130" y="518" font-size="11" text-anchor="middle" font-weight="700">E</text>
<circle class="ll-badge" cx="720" cy="60" r="10"/><text class="ll-sans" x="720" y="64" font-size="11" text-anchor="middle" font-weight="700">A</text>
<circle class="ll-badge" cx="810" cy="214" r="10"/><text class="ll-sans" x="810" y="218" font-size="11" text-anchor="middle" font-weight="700">B</text>
<circle class="ll-badge" cx="730" cy="135" r="10"/><text class="ll-sans" x="730" y="139" font-size="11" text-anchor="middle" font-weight="700">C</text>
<circle class="ll-badge" cx="780" cy="568" r="10"/><text class="ll-sans" x="780" y="572" font-size="11" text-anchor="middle" font-weight="700">A</text>
<text class="ll-sans" x="798" y="572" font-size="11" text-anchor="start" font-weight="400">A  → validation_node   (reviewer-corrected records)</text>
<circle class="ll-badge" cx="780" cy="598" r="10"/><text class="ll-sans" x="780" y="602" font-size="11" text-anchor="middle" font-weight="700">B</text>
<text class="ll-sans" x="798" y="602" font-size="11" text-anchor="start" font-weight="400">B  → investigation_node   (request more evidence, bounded)</text>
<circle class="ll-badge" cx="780" cy="628" r="10"/><text class="ll-sans" x="780" y="632" font-size="11" text-anchor="middle" font-weight="700">C</text>
<text class="ll-sans" x="798" y="632" font-size="11" text-anchor="start" font-weight="400">C  ← validation_node   (repairs exhausted / unrepairable)</text>
<text class="ll-sans" x="30" y="668" font-size="11" text-anchor="start" font-weight="400">Any node: terminal error → completion_node with status FAILED  (error recorded in workflow_events).</text>
<text class="ll-muted" x="30" y="686" font-size="11" text-anchor="start" font-weight="400">Cycle 1 is bounded by max_extraction_repairs; cycle 2 by max_reconciliation_retries plus no-progress detection; reviewer-requested investigations by max_reviewer_investigations.</text>
<rect class="ll-n-det" x="30" y="706" width="16" height="16" rx="4"/>
<text class="ll-sans" x="54" y="719" font-size="12" text-anchor="start" font-weight="400">Deterministic Python / SQL node</text>
<rect class="ll-n-llm" x="330" y="706" width="16" height="16" rx="4"/>
<text class="ll-sans" x="354" y="719" font-size="12" text-anchor="start" font-weight="400">Deterministic core, optional LLM assist</text>
<rect class="ll-n-human" x="630" y="706" width="16" height="16" rx="4"/>
<text class="ll-sans" x="654" y="719" font-size="12" text-anchor="start" font-weight="400">Human interrupt (checkpointed)</text>
<rect class="ll-n-end" x="930" y="706" width="16" height="16" rx="4"/>
<text class="ll-sans" x="954" y="719" font-size="12" text-anchor="start" font-weight="400">Start / end / terminal</text>
<text class="ll-muted" x="660.0" y="776" font-size="12" text-anchor="middle" font-weight="400">Figure 1: Canonical LedgerLens AI workflow. Routing is always decided by deterministic code; an LLM never chooses the next node.</text>
</svg>
</div>

**Mermaid source of the canonical graph (editable; same 14 nodes and edges as the figure; the terminal-error edge, any node → `completion_node` with status `FAILED`, is omitted for readability)**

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

### 4.1 Nodes

| Node | Owner | Responsibility | LLM |
|---|---|---|---|
| `intake_node` | NEXUS | Validate file type/size, hash, register `source_documents`, create `audit_runs`, start `workflow_events` | none |
| `extraction_node` | DOCUVISION | Initial extraction: PyMuPDF text; pdfplumber table if needed | none |
| `validation_node` | DOCUVISION | Pydantic + `Decimal` checks, balance check, record `validation_issues` | none |
| `repair_node` | DOCUVISION | Next fallback strategy for failed records (section 9) | EURI Vision, optional, gated |
| `database_load_node` | service | Idempotent upsert of vendors/invoices/statement/transactions/entries; categorize transactions | none |
| `reconciliation_node` | RECONEX | One deterministic cascade pass (section 5.3); writes a `reconciliation_runs` attempt row | none |
| `retry_decision_node` | NEXUS | Decide retry / proceed using attempt counters and `result_hash` | none |
| `investigation_node` | RECONEX | Apply the next parameter set (section 5.4) and re-enter reconciliation | EURI Reasoning ranking, optional |
| `tax_analysis_node` | TAXORA | Per-invoice `Decimal` tax variance | explanation optional |
| `anomaly_analysis_node` | SENTRIX | Overpayment, duplicate candidates, unpaid, partial, unmatched, suspicion rules | explanation optional |
| `audit_review_node` | AUDITRA | Evidence completeness, review queue, narratives | EURI Smart |
| `human_review_node` | NEXUS | `interrupt()`; persists review items; consumes decisions | none |
| `report_generation_node` | service | CSV + PDF + XLSX artifacts (ADR-15) | none |
| `completion_node` | NEXUS | Set final run status; flush events | none |

### 4.2 Conditional edges (complete and exhaustive)

| Edge function | Condition | Next node |
|---|---|---|
| unconditional | file accepted | `intake_node` → `extraction_node` |
| unconditional | | `extraction_node` → `validation_node` |
| `route_after_validation` | no ERROR-level issues | `database_load_node` |
| | ERROR issues, repairable, `repair_attempts < MAX_EXTRACTION_REPAIRS`, last attempt made progress | `repair_node` |
| | otherwise (unrepairable, bound reached, or no progress) | `human_review_node` (item type `EXTRACTION_FAILURE`; badge C) |
| unconditional | increments `repair_attempts`, logs strategy and reason | `repair_node` → `extraction_node` (**cycle 1**) |
| unconditional | | `database_load_node` → `reconciliation_node` |
| unconditional | | `reconciliation_node` → `retry_decision_node` |
| `route_after_retry_decision` | unresolved set non-empty, `reconciliation_attempts < MAX_RECONCILIATION_RETRIES`, `result_hash` changed since last attempt (or first retry) | `investigation_node` |
| | otherwise: resolved, exhausted or **no progress** | `tax_analysis_node` |
| unconditional | increments `reconciliation_attempts`, applies next parameters | `investigation_node` → `reconciliation_node` (**cycle 2**) |
| unconditional | | `tax_analysis_node` → `anomaly_analysis_node` → `audit_review_node` |
| `route_after_audit_review` | any exception with severity in `HIGH_RISK_SEVERITIES`, or any match with `review_status = PENDING` | `human_review_node` |
| | otherwise | `report_generation_node` |
| `route_after_human_review` | any decision `ABORT` | `completion_node` (status `FAILED`, reason `REVIEWER_ABORT`) |
| | decision `CORRECT` on an `EXTRACTION_FAILURE` item | `validation_node` (badge A) |
| | decision `REQUEST_MORE_EVIDENCE` and `reviewer_investigations < MAX_REVIEWER_INVESTIGATIONS` | `investigation_node` (badge B) |
| | all items decided (`APPROVE` / `REJECT`), or the investigation allowance is spent | `report_generation_node` |
| unconditional | | `report_generation_node` → `completion_node` |
| terminal error | any node raises a non-retryable error | `completion_node` (status `FAILED`) |

Decision validity by item type: `APPROVE`, `REJECT` and `REQUEST_MORE_EVIDENCE` apply to `EXCEPTION` and `MATCH_CANDIDATE` items; `CORRECT` applies only to `EXTRACTION_FAILURE` items; `ABORT` applies to any item. The CLI rejects any other combination. On a `MATCH_CANDIDATE` item `APPROVE` sets the match's `review_status` to `ACCEPTED` and `REJECT` to `REJECTED`; this is a recorded decision, not a ledger change.

Completion status: `COMPLETED` when no exception is `OPEN`/`UNDER_REVIEW`; `COMPLETED_WITH_OPEN_ITEMS` when some remain; `FAILED` on terminal error or abort. Report generation never changes an exception's status.

**Implementation notes (Phase 08).** `graph/builder.py` holds `CANONICAL_NODES` and `CANONICAL_EDGES`; every unconditional edge is a conditional edge that also routes a run with an `error` to `completion_node` (the terminal-error edge). State holds ids, counters, hashes and statuses; `extracted` (JSON of records not yet loaded) is the one transient exception so a human correction resumes from the checkpoint. Repair needs budget, an untried strategy (PyMuPDF then pdfplumber), a changed error signature and no human correction in place. `human_review_node` records its WAITING_FOR_REVIEW status and INTERRUPTED event only once, calls `interrupt()` in a loop until every gated item has a decision (or an ABORT, or for an extraction failure a CORRECT arrives), then consumes the decisions recorded after `decisions_consumed`. Gated items: HIGH findings, findings with an evidence gap, PENDING matches. A reviewer investigation runs one further attempt with the widest parameters; with unchanged data its hash is unchanged and the outcome is NO_PROGRESS. Accounting entries and the vendor master enter through `GraphContext`, not state (D-10). `start_run` returns the finished run for identical inputs unless `force_new`.

**Implementation notes (closing round, 12 Dec 2026).** (1) *Claim and re-entry.* Resume first claims the run with one atomic update (`WAITING_FOR_REVIEW` to `RUNNING`, `runs.claim_for_resume`), so only one caller (API process, CLI) resumes it. The graph re-enters `human_review_node` from its first line, so the node treats a last `human_review_node` event of `INTERRUPTED` as a re-entry: it writes no second pause event and does not return the run to `WAITING_FOR_REVIEW` while it is being resumed; if the decisions are still incomplete it sets `WAITING_FOR_REVIEW` again before it pauses. The `INTERRUPTED` event carries `detail.kind` (`EXTRACTION` or `AUDIT`). A fault outside the graph while claimed hands the claim back when the checkpoint is still paused or unreadable (`audit_run._recover_after_fault`) and marks the run `FAILED` when the graph has ended. API start-up marks runs left `CREATED` or `RUNNING` as `FAILED` (single process, ADR-10). (2) *Decisions.* `submit_decision` accepts a decision only while the run is `WAITING_FOR_REVIEW`, only for the gate it waits at (`EXTRACTION_FAILURE` at the extraction gate, `EXCEPTION` and `MATCH_CANDIDATE` at the audit gate; `ABORT` at either), and rejects a correction whose amounts are JSON numbers instead of decimal strings. (3) *Scope.* `database_load_node` stores `source_document_id` on every record and stops the run (`RECORD_CONFLICT` validation issues, status `FAILED`) when a record collides with stored data of different content or from another document; rows are linked to a document only when they are not in conflict. RECONEX, SENTRIX and TAXORA read only the run's documents. (4) *Review queue.* `list_review_items` adds `EXTRACTION_FAILURE` while the run waits at the extraction gate and no decision has answered it.

### 4.3 Checkpointing, interrupt and resume

1. The graph is compiled with a PostgreSQL checkpointer; `thread_id = run_id`.
2. `human_review_node` first writes its review items and sets run status `WAITING_FOR_REVIEW`, then calls `interrupt()` with the pending-review payload. Nothing is written after the interrupt call until it resumes, so the node is safe to re-execute.
3. The CLI process exits. State survives in PostgreSQL.
4. A reviewer records decisions (`ledgerlens review submit`), then `ledgerlens resume <run_id>` starts a **new process**, which resumes the same `thread_id` with the decisions.
5. Every node that writes to PostgreSQL is idempotent (section 10.2), so a node replayed after a crash cannot duplicate rows.

**Interrupt and resume across a process restart**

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

## 5. Matching: cascade versus bounded retry

These are two different mechanisms and must never be conflated.

| | **Matching cascade** | **Bounded retry** |
|---|---|---|
| What it is | One deterministic pass through progressively broader strategies | A separate re-execution of reconciliation with **changed inputs or parameters** |
| Where | Inside `reconciliation_node` | Loop `retry_decision_node` → `investigation_node` → `reconciliation_node` |
| Bounded by | Five fixed stages | `MAX_RECONCILIATION_RETRIES` + no-progress detection |
| May confirm a match | Yes, stages 1–3 | **No.** It only surfaces more candidates |
| Human review | n/a | A **routing outcome**, not a retry |

### 5.1 Normalization (deterministic, tested)

- **Name:** Unicode NFKC → uppercase → replace every character outside `A–Z0–9` with a space → collapse whitespace → trim. Test vectors: `PAPER & PENS CO` → `PAPER PENS CO`; ` acme  office-systems ` → `ACME OFFICE SYSTEMS`.
- **Reference:** uppercase, trim. For fuzzy comparison only, also drop non-alphanumerics (`INV-101` → `INV101`).

### 5.2 Categorization (runs before the cascade, in `database_load_node`)

| Order | Rule | Category |
|---|---|---|
| 1 | direction `CR` | `CUSTOMER_RECEIPT` |
| 2 | mode `BANK CHG`, or reference starts `CHG-`, or description contains `BANK SERVICE CHARGE` | `BANK_CHARGE` |
| 3 | description contains `GST PAYMENT`, or reference starts `GST-` | `GST_STATUTORY_PAYMENT` |
| 4 | direction `DR` and the normalized payee equals a normalized vendor name | `VENDOR_PAYMENT` |
| 5 | otherwise | `OTHER` (a debit here raises `UNKNOWN_VENDOR_OR_REFERENCE`) |

Non-`VENDOR_PAYMENT` transactions get a `NON_INVOICE` match row (confidence 1.0, `invoice_id` NULL) and skip the cascade.

### 5.3 The cascade (for `VENDOR_PAYMENT` debits, chronological, ties by `transaction_id`)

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

**Guards applied at every stage:** direction must be `DR`; category must be `VENDOR_PAYMENT`; for stages 1–3 the normalized payee must equal the invoice's vendor. **Amount alone never matches.**

| Stage | Condition | Match type | Confidence |
|---|---|---|---|
| 1 | Reference equals an invoice; vendor consistent; amount equals the invoice's remaining balance within tolerance | `EXACT_REF_AMOUNT` | 1.00 |
| 1b | Reference equals an invoice that is already fully covered by earlier payments | `REF_SURPLUS` (feeds overpayment and duplicate analysis) | 0.90 |
| 2 | Reference equals an invoice; vendor consistent; amount below remaining balance (payments aggregate) | `PARTIAL_REF` | 0.95 |
| 3 | No usable reference; payee is a vendor; an unsettled invoice of that vendor has equal amount within `DATE_WINDOW_DAYS` | `VENDOR_AMOUNT_WINDOW` (visible to reviewer, `review_status = PENDING`) | 0.80 |
| 4 | (similarity by RapidFuzz with score, algorithm and band in the rationale, ADR-18) Reference differs by one edit, or vendor-name similarity ≥ `FUZZY_MIN_SIMILARITY` with a single candidate, or the reference matches but the vendor differs | `FUZZY_CANDIDATE` (`review_status = PENDING`; raises `AMBIGUOUS_MATCH_CANDIDATE`) | ≤ 0.70 |
| 5 | None of the above | `UNMATCHED` (raises `UNMATCHED_BANK_DEBIT`) | 1.00 (certainty of no match) |

A payment larger than the remaining balance of a not-yet-covered invoice, and not a repeat, is recorded as `FUZZY_CANDIDATE` (`review_status = PENDING`) and raises `AMOUNT_MISMATCH` only: the reference identifies the invoice, so it does not also raise `AMBIGUOUS_MATCH_CANDIDATE`. That exception comes from stage 4 alone.

**Implementation notes (Phase 02, `backend/app/domain/matching.py`).**
- An `OTHER` debit is recorded as `NON_INVOICE` with `raises = UNKNOWN_VENDOR_OR_REFERENCE`; it is never in the unresolved set.
- A reference that differs from an invoice id only in punctuation (`INV101`) or by one edit is stage 4 (`FUZZY_CANDIDATE`, `AMBIGUOUS_MATCH_CANDIDATE`) and is checked before stage 3, so a fuzzy reference is never silently promoted to `VENDOR_AMOUNT_WINDOW`. A punctuation-only match wins over a one-edit match.
- Stage 3 with several fitting invoices gives one pending `FUZZY_CANDIDATE` row per candidate invoice (the table requires an invoice id and accepting one row never confirms another); a reviewer chooses.
- Persistence (Phase 04): `load_records_to_db` loads records with provenance; categories are re-derived against the current vendor master on every load and match (derived data, source fields untouched); `reconcile` writes attempt 0..n, rejects a smaller `max_retries` on a run that already has later attempts, and a reviewer-ACCEPTED/REJECTED match keeps its status and content on replay. The vendor master must be supplied explicitly (`vendor_master=`), because the PDFs do not list payees without invoices.
- `MatchParams.base_date_window_days` (default: equal to `date_window_days`) fixes the window of attempt 0; a stage-3 hit only inside a widened window is `FUZZY_CANDIDATE`, never `VENDOR_AMOUNT_WINDOW`.
- Stage 3 measures the date distance in absolute days, so a payment shortly before the invoice date also qualifies. Open point for the owner (T-nn unchanged).
- `invoice_position` sums the decisions it is given; the caller must pass only the latest attempt (section 5.4). `MatchDecision` carries no attempt number.

### 5.4 The bounded retry

**Unresolved set U** = transactions whose latest match is `UNMATCHED`, or `FUZZY_CANDIDATE` with confidence below `MIN_CONFIDENCE_AUTO`. Non-invoice items are never in U.

| Attempt | Changed parameters | Notes |
|---|---|---|
| 0 | Initial cascade with defaults | Always runs |
| 1 | `DATE_WINDOW_DAYS` 5 → 10 | |
| 2 | `DATE_WINDOW_DAYS` → 15; `FUZZY_MIN_SIMILARITY` → 0.80; if `LLM_ENABLED`, an LLM-ranked candidate list | Ranking is advisory |

- **Never auto-confirm.** Anything found only under widened parameters is stored as `FUZZY_CANDIDATE`, `review_status = PENDING`, never as `VENDOR_AMOUNT_WINDOW`.
- **Guards never relax.** Direction and vendor consistency apply in every attempt.
- **`result_hash`** = SHA-256 over the sorted `(transaction_id, match_type, invoice_id)` of U. It is stored on every `reconciliation_runs` row.
- **Retry condition:** U non-empty, attempts below the bound, and the hash differs from the previous attempt (attempt 1 is compared with attempt 0).
- **Exit conditions:** `RESOLVED` (U empty), `EXHAUSTED` (bound reached), `NO_PROGRESS` (hash unchanged). On exit with U non-empty the items are carried forward as findings and the HIGH-severity ones reach human review.
- Each attempt records its strategy, parameters, candidate count and outcome in `reconciliation_runs` and `retry_log`. Attempts that continue the loop store outcome `UNRESOLVED`; the final attempt stores `RESOLVED`, `EXHAUSTED` or `NO_PROGRESS`.
- **Full re-evaluation, latest attempt wins.** Every attempt re-runs the cascade over all `VENDOR_PAYMENT` debits with that attempt's parameters and writes its own match rows. Every downstream rule (sections 6 to 8, tax and anomaly analysis, review routing, reports) reads only the rows of the latest attempt (highest `attempt_no`) of the run; earlier attempts are history and are never summed. Without this rule INV-101 would be counted twice (472,000 instead of 236,000) after one retry.


**Bounded retry loop (separate from the cascade)**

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
On the supplied dataset U = {TXN-008}. Attempt 1 changes nothing (the vendor has no invoices), so the loop exits with `NO_PROGRESS` after one retry: a real, deterministic demonstration of cycle 2.

## 6. Exception rules

All sums over `reconciliation_matches` use the latest attempt of the run (section 5.4).

| Type | Rule | Default severity |
|---|---|---|
| `OVERPAYMENT` | Σ matched amount of `EXACT_REF_AMOUNT`, `PARTIAL_REF`, `REF_SURPLUS` rows for an invoice exceeds its total by more than tolerance. Amount = surplus | HIGH |
| `DUPLICATE_PAYMENT_CANDIDATE` | Section 7 | HIGH if close, MEDIUM if within lookback, LOW if a reversal exists |
| `PARTIAL_PAYMENT` | Σ matched amount for an invoice is below its total but above zero. Evidence: paid and outstanding | MEDIUM |
| `UNMATCHED_BANK_DEBIT` | `VENDOR_PAYMENT` debit with match type `UNMATCHED` after the retry loop. Evidence includes suspicion flags | HIGH |
| `UNPAID_INVOICE` | Invoice with no payment match in the period | MEDIUM |
| `AMOUNT_MISMATCH` | A reference-matched payment differs from the expected amount beyond tolerance and is not a repeat | MEDIUM |
| `TAX_MISMATCH` | `ABS((cgst + sgst) − booked_tax) > TAX_TOLERANCE_INR`. Amount = signed difference | MEDIUM |
| `UNKNOWN_VENDOR_OR_REFERENCE` | Debit in category `OTHER` | HIGH |
| `SUSPICIOUS_TRANSACTION` | One or more suspicion flags and no other exception already covers the transaction | by rule |
| `AMBIGUOUS_MATCH_CANDIDATE` | A `FUZZY_CANDIDATE` match | MEDIUM |


**Exception lifecycle (the system opens and queues; only a human resolves or dismisses)**

```mermaid
stateDiagram-v2
  [*] --> OPEN: detected (fingerprint upsert)
  OPEN --> UNDER_REVIEW: queued for human review
  UNDER_REVIEW --> RESOLVED: reviewer APPROVE
  UNDER_REVIEW --> DISMISSED: reviewer REJECT
  UNDER_REVIEW --> OPEN: REQUEST_MORE_EVIDENCE
  RESOLVED --> RESOLVED: recurrence flagged in history only
```
**Suspicion flags** (`flag_suspicious_transaction`): `MISSING_REFERENCE`, `VENDOR_WITHOUT_INVOICES`, `AMOUNT_EQUALS_UNRELATED_INVOICE`, `REPEATED_PAYMENT`, `UNUSUAL_AMOUNT`, `UNKNOWN_VENDOR`.

**Implementation notes (Phases 05-06).** The fingerprint uses `sha256(type | sorted subject ids | period)`. The subject is the source ids for duplicates, unmatched debits, unknown vendors, tax and suspicious findings, but only the invoice for OVERPAYMENT, PARTIAL_PAYMENT and UNPAID_INVOICE and only the transaction for AMBIGUOUS_MATCH_CANDIDATE, because their evidence can grow (a third payment, a wider candidate set) and must not open a second row. A later run refreshes severity, amount, explanation and evidence of an OPEN finding; RESOLVED or DISMISSED findings are frozen and only gain a RECURRENCE_FLAGGED history row. `AMOUNT_MISMATCH` is raised for a pending candidate whose reference names the invoice and whose payee agrees; any other pending candidate is `AMBIGUOUS_MATCH_CANDIDATE`. `UNPAID_INVOICE` stays open while only pending candidates exist and lists them in its evidence. `SUSPICIOUS_TRANSACTION` is severity MEDIUM with two or more flags, otherwise LOW, and only when no other exception or pending match covers the transaction. `AMOUNT_EQUALS_UNRELATED_INVOICE` applies only when the reference does not identify an invoice. TAXORA references the accounting entry by its record key.

**Implementation notes (Phase 07).** `agents/auditra.review` ranks findings (severity, amount, id), checks evidence (`tools/evidence.py`: no sources, record missing, file or page missing) and queues OPEN findings to UNDER_REVIEW as a system action (history event `STATUS_CHANGED`). `requires_gate` is true for a HIGH open finding, a PENDING match or an evidence gap. `services/review.submit_decision` validates the item type and state first, then appends the decision, then `apply_decision` moves the finding (APPROVE to RESOLVED, REJECT to DISMISSED, REQUEST_MORE_EVIDENCE to OPEN) under a row lock; ABORT and CORRECT never change a finding. On a MATCH_CANDIDATE the match must be in the run's latest attempt and PENDING. Reports are written to `reports/<run_id>/audit_report_<sha256 first 12>.<csv|pdf>` and never overwritten; CSV cells that start with `= + - @` are prefixed with `'`.

**Duplicate candidates are not confirmed fraud.** The language of every finding is "candidate", and nothing is deleted or reversed.

**Fingerprint:** `sha256(exception_type | sorted source ids | period_start | period_end)`. One logical finding has one row across any number of runs.

## 7. Duplicate-payment detection

Candidate group: two or more `VENDOR_PAYMENT` debits with the **same invoice reference, same vendor and same amount** within `DUPLICATE_LOOKBACK_DAYS`.

| Signal | Effect on score (starting at 0.50) |
|---|---|
| Same amount | +0.20 |
| Days apart ≤ `DUPLICATE_CLOSE_DAYS` | +0.20 |
| Same payment mode | +0.10 |
| Distinct bank references | recorded as evidence (always true here; `bank_reference` is unique) |
| Reversal or credit found (a `CR` of equal amount whose reference equals the invoice reference or whose description names the vendor) | −0.40 and severity LOW |

Severity: HIGH when days apart ≤ close threshold; MEDIUM within the lookback; LOW with a reversal. The score is an uncalibrated default, stored as `confidence`, with every signal listed in `evidence`. The later payment is tagged `SURPLUS`, the earlier `ORIGINAL`, in `exception_sources.role`.

## 8. Tax review

For each invoice with an accounting entry: `invoice_tax = cgst + sgst`, `variance = invoice_tax − booked_tax`, both as `Decimal`. Also compare `total_amount` with `booked_total`. Implementation: `is_mismatch` is true when either the tax variance or the total variance exceeds the tolerance. A variance beyond `TAX_TOLERANCE_INR` raises `TAX_MISMATCH` with the invoice id, the accounting `entry_id`, both values and the signed difference. The LLM may phrase the explanation; it never produces the numbers.

## 9. Extraction and validation

**Hybrid strategy (cycle 1):**

| Attempt | Strategy | When |
|---|---|---|
| 0 | PyMuPDF embedded-text extraction | Always |
| 1 | pdfplumber table/text extraction | A record failed or fields are missing |
| 2 | EURI Vision on the page image | Only if `EURI_VISION_ENABLED`, and the page is scanned or text is inadequate |

**Validators (Pydantic + `Decimal`):** required fields present; amounts non-negative; `direction ∈ {DR, CR}`; dates parse; for invoices `taxable_value + cgst + sgst = total_amount` within `TAX_TOLERANCE_INR`; for the statement **`opening_balance + Σ credits − Σ debits = closing_balance`**. On the supplied statement: 500,000.00 + 59,000.00 − 537,790.00 = 21,210.00. The statement prints the rupee sign as `■`; the balance parser must accept it.

**Implementation notes (Phase 03).** `services/ingestion.validate_upload` runs first (extension, non-empty, `MAX_UPLOAD_MB`, `%PDF-` signature, sha256). Parsers read flattened page text (`PageText.flat`) so PyMuPDF and pdfplumber give identical records. A statement reference must contain a hyphen or a digit, a bank reference must not look like a `TXN-` id, and a balance keeps its sign (`-` or parentheses). Duplicate keys, multi-line-item invoices, over-long ids (more than 40 characters or outside `[A-Za-z0-9._/-]`) and seller names (more than 120) are errors. Repair attempts: 0 PyMuPDF, 1 pdfplumber, 2 EURI Vision (not implemented; `VISION_NOT_VERIFIED` warning). `NO_PROGRESS` = same error codes and record refs as the previous attempt. Instruction-like text produces an `EMBEDDED_INSTRUCTION_IGNORED` WARNING and changes no value.

**Provenance:** every record keeps source file, page number and `source_record_key`.

**LLM-produced fields** (repair path only) pass the same validators, plus evidence validation: each extracted value must be found in, or derivable from, the page text. A response failing any check is rejected with `LLM_RESPONSE_INVALID`.

**Clean fixture** (generated; journey A of the PRD): `clean_statement.pdf` and `clean_invoices.pdf` with a matching accounting-entry seed. Each invoice is paid exactly once with a matching reference, tax ties to booked tax and the statement balances; expected: no exceptions, no review gate, status `COMPLETED`.

**Malformed fixtures** (generated by the test suite, never committed as real data): `truncated.pdf` (not a valid PDF), `statement_missing_amount.pdf`, `statement_balance_mismatch.pdf`, `invoice_bad_tax_total.pdf`, `invoice_missing_number.pdf`, `statement_fuzzy_reference.pdf` (reference `INV101`).

## 10. Database design (PostgreSQL)

<div style="overflow-x:auto">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1250 1125" width="1250" height="1125" style="width:100%;max-width:1250px" role="img" aria-labelledby="t-er1 d-er1"><title id="t-er1">LedgerLens AI entity-relationship diagram</title><desc id="d-er1">PostgreSQL business, workflow and findings tables with their key relationships</desc>
<style>
  .ll-bg{fill:#ffffff}
  .ll-txt{fill:#0f172a;font-family:Consolas,Menlo,monospace}
  .ll-sans{fill:#0f172a;font-family:Segoe UI,Helvetica,Arial,sans-serif}
  .ll-muted{fill:#475569;font-family:Segoe UI,Helvetica,Arial,sans-serif}
  .ll-line{stroke:#334155;fill:none;stroke-width:1.6}
  .ll-dash{stroke:#64748b;fill:none;stroke-width:1.4;stroke-dasharray:6 4}
  .ll-arrowfill{fill:#334155}
  .ll-box{fill:#ffffff;stroke:#334155;stroke-width:1.4}
  .ll-h-blue{fill:#1d4ed8}.ll-h-purple{fill:#6d28d9}.ll-h-orange{fill:#c2410c}
  .ll-n-det{fill:#dbeafe;stroke:#1d4ed8;stroke-width:1.6}
  .ll-n-llm{fill:#fef3c7;stroke:#b45309;stroke-width:1.6}
  .ll-n-human{fill:#fce7f3;stroke:#be185d;stroke-width:1.6}
  .ll-n-end{fill:#dcfce7;stroke:#15803d;stroke-width:1.6}
  .ll-badge{fill:#ffffff;stroke:#0f172a;stroke-width:1.4}
  .ll-hdrtxt{fill:#ffffff;font-family:Segoe UI,Helvetica,Arial,sans-serif;font-weight:700}
  @media (prefers-color-scheme: dark){
    .ll-bg{fill:#0f172a}.ll-txt,.ll-sans{fill:#e2e8f0}.ll-muted{fill:#94a3b8}
    .ll-line{stroke:#cbd5e1}.ll-dash{stroke:#94a3b8}.ll-arrowfill{fill:#cbd5e1}
    .ll-box{fill:#1e293b;stroke:#94a3b8}
    .ll-n-det{fill:#1e3a8a;stroke:#93c5fd}.ll-n-llm{fill:#78350f;stroke:#fcd34d}
    .ll-n-human{fill:#831843;stroke:#f9a8d4}.ll-n-end{fill:#14532d;stroke:#86efac}
    .ll-badge{fill:#0f172a;stroke:#e2e8f0}
  }
</style>
<defs>
  <marker id="arr-er1" markerWidth="9" markerHeight="7" refX="8" refY="3.5" orient="auto">
    <polygon points="0 0,9 3.5,0 7" class="ll-arrowfill"/>
  </marker>
</defs>
<rect class="ll-bg" width="1250" height="1125"/>
<text class="ll-sans" x="30" y="30" font-size="17" text-anchor="start" font-weight="700">LedgerLens AI — PostgreSQL entity-relationship diagram</text>
<rect class="ll-box" x="30" y="56" width="270" height="91" rx="8"/>
<path class="ll-h-blue" d="M30,84 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="42" y="75" font-size="13" text-anchor="start" font-weight="400">vendors</text>
<text class="ll-muted" x="40" y="99" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="68" y="99" font-size="11" text-anchor="start" font-weight="400">vendor_id</text>
<text class="ll-muted" x="40" y="116" font-size="10" text-anchor="start" font-weight="700">UQ</text>
<text class="ll-txt" x="68" y="116" font-size="11" text-anchor="start" font-weight="400">vendor_name</text>
<text class="ll-txt" x="68" y="133" font-size="11" text-anchor="start" font-weight="400">normalized_name</text>
<rect class="ll-box" x="330" y="56" width="270" height="193" rx="8"/>
<path class="ll-h-blue" d="M330,84 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="342" y="75" font-size="13" text-anchor="start" font-weight="400">invoices</text>
<text class="ll-muted" x="340" y="99" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="368" y="99" font-size="11" text-anchor="start" font-weight="400">invoice_id</text>
<text class="ll-muted" x="340" y="116" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="368" y="116" font-size="11" text-anchor="start" font-weight="400">vendor_id</text>
<text class="ll-muted" x="340" y="133" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="368" y="133" font-size="11" text-anchor="start" font-weight="400">source_document_id</text>
<text class="ll-txt" x="368" y="150" font-size="11" text-anchor="start" font-weight="400">invoice_date</text>
<text class="ll-txt" x="368" y="167" font-size="11" text-anchor="start" font-weight="400">taxable_value NUMERIC(18,2)</text>
<text class="ll-txt" x="368" y="184" font-size="11" text-anchor="start" font-weight="400">cgst, sgst NUMERIC(18,2)</text>
<text class="ll-txt" x="368" y="201" font-size="11" text-anchor="start" font-weight="400">total_amount NUMERIC(18,2)</text>
<text class="ll-txt" x="368" y="218" font-size="11" text-anchor="start" font-weight="400">source_page</text>
<text class="ll-muted" x="340" y="235" font-size="10" text-anchor="start" font-weight="700">UQ</text>
<text class="ll-txt" x="368" y="235" font-size="11" text-anchor="start" font-weight="400">source_record_key</text>
<rect class="ll-box" x="630" y="56" width="270" height="159" rx="8"/>
<path class="ll-h-blue" d="M630,84 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="642" y="75" font-size="13" text-anchor="start" font-weight="400">accounting_entries</text>
<text class="ll-muted" x="640" y="99" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="668" y="99" font-size="11" text-anchor="start" font-weight="400">entry_id</text>
<text class="ll-muted" x="640" y="116" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="668" y="116" font-size="11" text-anchor="start" font-weight="400">invoice_id (nullable)</text>
<text class="ll-txt" x="668" y="133" font-size="11" text-anchor="start" font-weight="400">vendor_name</text>
<text class="ll-txt" x="668" y="150" font-size="11" text-anchor="start" font-weight="400">booked_total NUMERIC(18,2)</text>
<text class="ll-txt" x="668" y="167" font-size="11" text-anchor="start" font-weight="400">booked_tax NUMERIC(18,2)</text>
<text class="ll-txt" x="668" y="184" font-size="11" text-anchor="start" font-weight="400">entry_date</text>
<text class="ll-muted" x="640" y="201" font-size="10" text-anchor="start" font-weight="700">UQ</text>
<text class="ll-txt" x="668" y="201" font-size="11" text-anchor="start" font-weight="400">source_record_key</text>
<rect class="ll-box" x="930" y="56" width="270" height="142" rx="8"/>
<path class="ll-h-purple" d="M930,84 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="942" y="75" font-size="13" text-anchor="start" font-weight="400">audit_runs</text>
<text class="ll-muted" x="940" y="99" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="968" y="99" font-size="11" text-anchor="start" font-weight="400">run_id UUID</text>
<text class="ll-muted" x="940" y="116" font-size="10" text-anchor="start" font-weight="700">UQ</text>
<text class="ll-txt" x="968" y="116" font-size="11" text-anchor="start" font-weight="400">thread_id (LangGraph)</text>
<text class="ll-txt" x="968" y="133" font-size="11" text-anchor="start" font-weight="400">period_start, period_end</text>
<text class="ll-txt" x="968" y="150" font-size="11" text-anchor="start" font-weight="400">status</text>
<text class="ll-txt" x="968" y="167" font-size="11" text-anchor="start" font-weight="400">input_fingerprint</text>
<text class="ll-txt" x="968" y="184" font-size="11" text-anchor="start" font-weight="400">config_hash</text>
<rect class="ll-box" x="30" y="311" width="270" height="142" rx="8"/>
<path class="ll-h-blue" d="M30,339 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="42" y="330" font-size="13" text-anchor="start" font-weight="400">bank_statements</text>
<text class="ll-muted" x="40" y="354" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="68" y="354" font-size="11" text-anchor="start" font-weight="400">statement_id</text>
<text class="ll-muted" x="40" y="371" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="68" y="371" font-size="11" text-anchor="start" font-weight="400">source_document_id</text>
<text class="ll-txt" x="68" y="388" font-size="11" text-anchor="start" font-weight="400">account_ref</text>
<text class="ll-txt" x="68" y="405" font-size="11" text-anchor="start" font-weight="400">period_start, period_end</text>
<text class="ll-txt" x="68" y="422" font-size="11" text-anchor="start" font-weight="400">opening_balance NUMERIC(18,2)</text>
<text class="ll-txt" x="68" y="439" font-size="11" text-anchor="start" font-weight="400">closing_balance NUMERIC(18,2)</text>
<rect class="ll-box" x="330" y="311" width="270" height="210" rx="8"/>
<path class="ll-h-blue" d="M330,339 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="342" y="330" font-size="13" text-anchor="start" font-weight="400">bank_transactions</text>
<text class="ll-muted" x="340" y="354" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="368" y="354" font-size="11" text-anchor="start" font-weight="400">transaction_id</text>
<text class="ll-muted" x="340" y="371" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="368" y="371" font-size="11" text-anchor="start" font-weight="400">statement_id</text>
<text class="ll-txt" x="368" y="388" font-size="11" text-anchor="start" font-weight="400">transaction_date</text>
<text class="ll-txt" x="368" y="405" font-size="11" text-anchor="start" font-weight="400">direction DR|CR</text>
<text class="ll-txt" x="368" y="422" font-size="11" text-anchor="start" font-weight="400">amount NUMERIC(18,2)</text>
<text class="ll-txt" x="368" y="439" font-size="11" text-anchor="start" font-weight="400">txn_category</text>
<text class="ll-txt" x="368" y="456" font-size="11" text-anchor="start" font-weight="400">invoice_reference</text>
<text class="ll-muted" x="340" y="473" font-size="10" text-anchor="start" font-weight="700">UQ</text>
<text class="ll-txt" x="368" y="473" font-size="11" text-anchor="start" font-weight="400">bank_reference</text>
<text class="ll-txt" x="368" y="490" font-size="11" text-anchor="start" font-weight="400">source_page</text>
<text class="ll-muted" x="340" y="507" font-size="10" text-anchor="start" font-weight="700">UQ</text>
<text class="ll-txt" x="368" y="507" font-size="11" text-anchor="start" font-weight="400">source_record_key</text>
<rect class="ll-box" x="630" y="311" width="270" height="176" rx="8"/>
<path class="ll-h-purple" d="M630,339 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="642" y="330" font-size="13" text-anchor="start" font-weight="400">reconciliation_matches</text>
<text class="ll-muted" x="640" y="354" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="668" y="354" font-size="11" text-anchor="start" font-weight="400">match_id</text>
<text class="ll-muted" x="640" y="371" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="668" y="371" font-size="11" text-anchor="start" font-weight="400">reconciliation_run_id</text>
<text class="ll-muted" x="640" y="388" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="668" y="388" font-size="11" text-anchor="start" font-weight="400">transaction_id</text>
<text class="ll-muted" x="640" y="405" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="668" y="405" font-size="11" text-anchor="start" font-weight="400">invoice_id (nullable)</text>
<text class="ll-txt" x="668" y="422" font-size="11" text-anchor="start" font-weight="400">matched_amount NUMERIC(18,2)</text>
<text class="ll-txt" x="668" y="439" font-size="11" text-anchor="start" font-weight="400">match_type</text>
<text class="ll-txt" x="668" y="456" font-size="11" text-anchor="start" font-weight="400">confidence, rationale</text>
<text class="ll-txt" x="668" y="473" font-size="11" text-anchor="start" font-weight="400">review_status</text>
<rect class="ll-box" x="930" y="311" width="270" height="142" rx="8"/>
<path class="ll-h-purple" d="M930,339 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="942" y="330" font-size="13" text-anchor="start" font-weight="400">reconciliation_runs</text>
<text class="ll-muted" x="940" y="354" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="968" y="354" font-size="11" text-anchor="start" font-weight="400">reconciliation_run_id</text>
<text class="ll-muted" x="940" y="371" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="968" y="371" font-size="11" text-anchor="start" font-weight="400">run_id</text>
<text class="ll-txt" x="968" y="388" font-size="11" text-anchor="start" font-weight="400">attempt_no (0 = initial)</text>
<text class="ll-txt" x="968" y="405" font-size="11" text-anchor="start" font-weight="400">strategy, parameters JSONB</text>
<text class="ll-txt" x="968" y="422" font-size="11" text-anchor="start" font-weight="400">result_hash</text>
<text class="ll-txt" x="968" y="439" font-size="11" text-anchor="start" font-weight="400">outcome</text>
<rect class="ll-box" x="30" y="583" width="270" height="125" rx="8"/>
<path class="ll-h-blue" d="M30,611 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="42" y="602" font-size="13" text-anchor="start" font-weight="400">source_documents</text>
<text class="ll-muted" x="40" y="626" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="68" y="626" font-size="11" text-anchor="start" font-weight="400">source_document_id</text>
<text class="ll-muted" x="40" y="643" font-size="10" text-anchor="start" font-weight="700">UQ</text>
<text class="ll-txt" x="68" y="643" font-size="11" text-anchor="start" font-weight="400">sha256</text>
<text class="ll-txt" x="68" y="660" font-size="11" text-anchor="start" font-weight="400">doc_type</text>
<text class="ll-txt" x="68" y="677" font-size="11" text-anchor="start" font-weight="400">file_name</text>
<text class="ll-txt" x="68" y="694" font-size="11" text-anchor="start" font-weight="400">page_count</text>
<rect class="ll-box" x="330" y="583" width="270" height="193" rx="8"/>
<path class="ll-h-orange" d="M330,611 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="342" y="602" font-size="13" text-anchor="start" font-weight="400">audit_exceptions</text>
<text class="ll-muted" x="340" y="626" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="368" y="626" font-size="11" text-anchor="start" font-weight="400">exception_id</text>
<text class="ll-muted" x="340" y="643" font-size="10" text-anchor="start" font-weight="700">UQ</text>
<text class="ll-txt" x="368" y="643" font-size="11" text-anchor="start" font-weight="400">fingerprint</text>
<text class="ll-txt" x="368" y="660" font-size="11" text-anchor="start" font-weight="400">exception_type, severity</text>
<text class="ll-muted" x="340" y="677" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="368" y="677" font-size="11" text-anchor="start" font-weight="400">related_transaction_id</text>
<text class="ll-muted" x="340" y="694" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="368" y="694" font-size="11" text-anchor="start" font-weight="400">related_invoice_id</text>
<text class="ll-txt" x="368" y="711" font-size="11" text-anchor="start" font-weight="400">amount NUMERIC(18,2)</text>
<text class="ll-txt" x="368" y="728" font-size="11" text-anchor="start" font-weight="400">status</text>
<text class="ll-muted" x="340" y="745" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="368" y="745" font-size="11" text-anchor="start" font-weight="400">first/last_seen_run_id</text>
<text class="ll-txt" x="368" y="762" font-size="11" text-anchor="start" font-weight="400">evidence JSONB</text>
<rect class="ll-box" x="630" y="583" width="270" height="142" rx="8"/>
<path class="ll-h-orange" d="M630,611 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="642" y="602" font-size="13" text-anchor="start" font-weight="400">exception_history</text>
<text class="ll-muted" x="640" y="626" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="668" y="626" font-size="11" text-anchor="start" font-weight="400">history_id</text>
<text class="ll-muted" x="640" y="643" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="668" y="643" font-size="11" text-anchor="start" font-weight="400">exception_id</text>
<text class="ll-txt" x="668" y="660" font-size="11" text-anchor="start" font-weight="400">event_type</text>
<text class="ll-txt" x="668" y="677" font-size="11" text-anchor="start" font-weight="400">from_status, to_status</text>
<text class="ll-txt" x="668" y="694" font-size="11" text-anchor="start" font-weight="400">actor, comment</text>
<text class="ll-muted" x="640" y="711" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="668" y="711" font-size="11" text-anchor="start" font-weight="400">run_id</text>
<rect class="ll-box" x="930" y="583" width="270" height="125" rx="8"/>
<path class="ll-h-purple" d="M930,611 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="942" y="602" font-size="13" text-anchor="start" font-weight="400">workflow_events</text>
<text class="ll-muted" x="940" y="626" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="968" y="626" font-size="11" text-anchor="start" font-weight="400">event_id</text>
<text class="ll-muted" x="940" y="643" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="968" y="643" font-size="11" text-anchor="start" font-weight="400">run_id</text>
<text class="ll-txt" x="968" y="660" font-size="11" text-anchor="start" font-weight="400">node, status</text>
<text class="ll-txt" x="968" y="677" font-size="11" text-anchor="start" font-weight="400">detail JSONB</text>
<text class="ll-txt" x="968" y="694" font-size="11" text-anchor="start" font-weight="400">created_at</text>
<rect class="ll-box" x="30" y="838" width="270" height="125" rx="8"/>
<path class="ll-h-purple" d="M30,866 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="42" y="857" font-size="13" text-anchor="start" font-weight="400">validation_issues</text>
<text class="ll-muted" x="40" y="881" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="68" y="881" font-size="11" text-anchor="start" font-weight="400">issue_id</text>
<text class="ll-muted" x="40" y="898" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="68" y="898" font-size="11" text-anchor="start" font-weight="400">run_id</text>
<text class="ll-muted" x="40" y="915" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="68" y="915" font-size="11" text-anchor="start" font-weight="400">source_document_id</text>
<text class="ll-txt" x="68" y="932" font-size="11" text-anchor="start" font-weight="400">source_page, record_ref</text>
<text class="ll-txt" x="68" y="949" font-size="11" text-anchor="start" font-weight="400">code, severity, message</text>
<rect class="ll-box" x="330" y="838" width="270" height="125" rx="8"/>
<path class="ll-h-orange" d="M330,866 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="342" y="857" font-size="13" text-anchor="start" font-weight="400">review_decisions</text>
<text class="ll-muted" x="340" y="881" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="368" y="881" font-size="11" text-anchor="start" font-weight="400">review_decision_id</text>
<text class="ll-muted" x="340" y="898" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="368" y="898" font-size="11" text-anchor="start" font-weight="400">run_id</text>
<text class="ll-muted" x="340" y="915" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="368" y="915" font-size="11" text-anchor="start" font-weight="400">exception_id (nullable)</text>
<text class="ll-txt" x="368" y="932" font-size="11" text-anchor="start" font-weight="400">decision, reviewer</text>
<text class="ll-txt" x="368" y="949" font-size="11" text-anchor="start" font-weight="400">comment, payload JSONB</text>
<rect class="ll-box" x="630" y="838" width="270" height="91" rx="8"/>
<path class="ll-h-orange" d="M630,866 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="642" y="857" font-size="13" text-anchor="start" font-weight="400">exception_sources</text>
<text class="ll-muted" x="640" y="881" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="668" y="881" font-size="11" text-anchor="start" font-weight="400">exception_id + source_type + source_id</text>
<text class="ll-txt" x="668" y="898" font-size="11" text-anchor="start" font-weight="400">source_type: TXN | INVOICE | ENTRY</text>
<text class="ll-txt" x="668" y="915" font-size="11" text-anchor="start" font-weight="400">role (e.g. DUPLICATE_OF)</text>
<rect class="ll-box" x="930" y="838" width="270" height="108" rx="8"/>
<path class="ll-h-purple" d="M930,866 v-20 a8,8 0 0 1 8,-8 h254 a8,8 0 0 1 8,8 v20 z"/>
<text class="ll-hdrtxt" x="942" y="857" font-size="13" text-anchor="start" font-weight="400">report_artifacts</text>
<text class="ll-muted" x="940" y="881" font-size="10" text-anchor="start" font-weight="700">PK</text>
<text class="ll-txt" x="968" y="881" font-size="11" text-anchor="start" font-weight="400">artifact_id</text>
<text class="ll-muted" x="940" y="898" font-size="10" text-anchor="start" font-weight="700">FK</text>
<text class="ll-txt" x="968" y="898" font-size="11" text-anchor="start" font-weight="400">run_id</text>
<text class="ll-txt" x="968" y="915" font-size="11" text-anchor="start" font-weight="400">format CSV | PDF</text>
<text class="ll-txt" x="968" y="932" font-size="11" text-anchor="start" font-weight="400">file_path, sha256</text>
<polyline class="ll-line" points="300,101 330,101"/>
<text class="ll-sans" x="310" y="96" font-size="11" text-anchor="middle" font-weight="700">1</text>
<text class="ll-sans" x="320" y="96" font-size="11" text-anchor="middle" font-weight="700">N</text>
<polyline class="ll-line" points="600,101 630,101"/>
<text class="ll-sans" x="610" y="96" font-size="11" text-anchor="middle" font-weight="700">1</text>
<text class="ll-sans" x="620" y="96" font-size="11" text-anchor="middle" font-weight="700">N</text>
<polyline class="ll-line" points="300,356 330,356"/>
<text class="ll-sans" x="310" y="351" font-size="11" text-anchor="middle" font-weight="700">1</text>
<text class="ll-sans" x="320" y="351" font-size="11" text-anchor="middle" font-weight="700">N</text>
<polyline class="ll-line" points="600,356 630,356"/>
<text class="ll-sans" x="610" y="351" font-size="11" text-anchor="middle" font-weight="700">1</text>
<text class="ll-sans" x="620" y="351" font-size="11" text-anchor="middle" font-weight="700">N</text>
<polyline class="ll-line" points="930,356 900,356"/>
<text class="ll-sans" x="920" y="351" font-size="11" text-anchor="middle" font-weight="700">1</text>
<text class="ll-sans" x="910" y="351" font-size="11" text-anchor="middle" font-weight="700">N</text>
<polyline class="ll-line" points="990,198 990,311"/>
<text class="ll-sans" x="1000" y="212" font-size="11" text-anchor="start" font-weight="700">1</text>
<text class="ll-sans" x="1000" y="305" font-size="11" text-anchor="start" font-weight="700">N</text>
<polyline class="ll-line" points="560,249 560,271 690,271 690,311"/>
<text class="ll-sans" x="570" y="263" font-size="11" text-anchor="start" font-weight="700">1</text>
<text class="ll-sans" x="700" y="305" font-size="11" text-anchor="start" font-weight="700">N</text>
<polyline class="ll-line" points="90,583 90,453"/>
<text class="ll-sans" x="100" y="577" font-size="11" text-anchor="start" font-weight="700">1</text>
<text class="ll-sans" x="100" y="467" font-size="11" text-anchor="start" font-weight="700">N</text>
<polyline class="ll-line" points="300,628 315,628 315,259 390,259 390,249"/>
<text class="ll-sans" x="310" y="623" font-size="11" text-anchor="middle" font-weight="700">1</text>
<text class="ll-sans" x="400" y="263" font-size="11" text-anchor="start" font-weight="700">N</text>
<polyline class="ll-line" points="90,708 90,838"/>
<text class="ll-sans" x="100" y="722" font-size="11" text-anchor="start" font-weight="700">1</text>
<text class="ll-sans" x="100" y="832" font-size="11" text-anchor="start" font-weight="700">N</text>
<polyline class="ll-line" points="390,521 390,583"/>
<text class="ll-sans" x="400" y="535" font-size="11" text-anchor="start" font-weight="700">1</text>
<text class="ll-sans" x="400" y="577" font-size="11" text-anchor="start" font-weight="700">N</text>
<polyline class="ll-line" points="600,628 630,628"/>
<text class="ll-sans" x="610" y="623" font-size="11" text-anchor="middle" font-weight="700">1</text>
<text class="ll-sans" x="620" y="623" font-size="11" text-anchor="middle" font-weight="700">N</text>
<polyline class="ll-line" points="390,776 390,838"/>
<text class="ll-sans" x="400" y="790" font-size="11" text-anchor="start" font-weight="700">1</text>
<text class="ll-sans" x="400" y="832" font-size="11" text-anchor="start" font-weight="700">N</text>
<polyline class="ll-line" points="560,776 560,806 690,806 690,838"/>
<text class="ll-sans" x="570" y="790" font-size="11" text-anchor="start" font-weight="700">1</text>
<text class="ll-sans" x="700" y="832" font-size="11" text-anchor="start" font-weight="700">N</text>
<text class="ll-muted" x="30" y="1017" font-size="11" text-anchor="start" font-weight="400">Cardinality: 1 = parent, N = child.  Run-scoped tables also reference audit_runs.run_id (FK not drawn to keep the figure readable):</text>
<text class="ll-muted" x="30" y="1033" font-size="11" text-anchor="start" font-weight="400">exception_history, review_decisions, validation_issues, workflow_events, audit_exceptions (first/last_seen_run_id), report_artifacts, audit_run_documents (join to source_documents).</text>
<text class="ll-muted" x="30" y="1049" font-size="11" text-anchor="start" font-weight="400">audit_exceptions also reference related_invoice_id -&gt; invoices (not drawn).  LangGraph checkpoint tables live in a separate schema `langgraph` and are library-managed.</text>
<rect class="ll-h-blue" x="30" y="1075" width="14" height="14" rx="3"/>
<text class="ll-sans" x="50" y="1087" font-size="12" text-anchor="start" font-weight="400">Source data and ledger</text>
<rect class="ll-h-purple" x="290" y="1075" width="14" height="14" rx="3"/>
<text class="ll-sans" x="310" y="1087" font-size="12" text-anchor="start" font-weight="400">Runs, matching and workflow</text>
<rect class="ll-h-orange" x="550" y="1075" width="14" height="14" rx="3"/>
<text class="ll-sans" x="570" y="1087" font-size="12" text-anchor="start" font-weight="400">Findings and review</text>
<text class="ll-muted" x="625.0" y="1111" font-size="12" text-anchor="middle" font-weight="400">Figure 2: Entity-relationship diagram for LedgerLens AI (PostgreSQL). Money columns are NUMERIC(18,2).</text>
</svg>
</div>

**Mermaid ER source (key columns only; full DDL in Appendix A)**

```mermaid
erDiagram
  VENDORS ||--o{ INVOICES : issues
  INVOICES ||--o{ ACCOUNTING_ENTRIES : booked_as
  SOURCE_DOCUMENTS ||--o{ INVOICES : provenance
  SOURCE_DOCUMENTS ||--o| BANK_STATEMENTS : provenance
  BANK_STATEMENTS ||--o{ BANK_TRANSACTIONS : contains
  AUDIT_RUNS ||--o{ AUDIT_RUN_DOCUMENTS : uses
  SOURCE_DOCUMENTS ||--o{ AUDIT_RUN_DOCUMENTS : used_in
  AUDIT_RUNS ||--o{ RECONCILIATION_RUNS : attempts
  RECONCILIATION_RUNS ||--o{ RECONCILIATION_MATCHES : produces
  BANK_TRANSACTIONS ||--o{ RECONCILIATION_MATCHES : matched
  INVOICES |o--o{ RECONCILIATION_MATCHES : receives
  BANK_TRANSACTIONS |o--o{ AUDIT_EXCEPTIONS : concerns
  INVOICES |o--o{ AUDIT_EXCEPTIONS : concerns
  AUDIT_RUNS ||--o{ AUDIT_EXCEPTIONS : first_last_seen
  AUDIT_EXCEPTIONS ||--o{ EXCEPTION_SOURCES : links
  AUDIT_EXCEPTIONS ||--o{ EXCEPTION_HISTORY : history
  AUDIT_EXCEPTIONS |o--o{ REVIEW_DECISIONS : decided
  AUDIT_RUNS ||--o{ REVIEW_DECISIONS : records
  AUDIT_RUNS ||--o{ VALIDATION_ISSUES : records
  AUDIT_RUNS ||--o{ WORKFLOW_EVENTS : logs
  AUDIT_RUNS ||--o{ REPORT_ARTIFACTS : produces
  VENDORS {
    bigint vendor_id PK
    text vendor_name UK
  }
  INVOICES {
    text invoice_id PK
    bigint vendor_id FK
    numeric total_amount
    text source_record_key UK
  }
  BANK_TRANSACTIONS {
    text transaction_id PK
    bigint statement_id FK
    text direction
    numeric amount
    text txn_category
    text source_record_key UK
  }
  RECONCILIATION_MATCHES {
    bigint match_id PK
    bigint reconciliation_run_id FK
    text transaction_id FK
    text invoice_id FK
    text match_type
  }
  AUDIT_EXCEPTIONS {
    bigint exception_id PK
    char fingerprint UK
    text exception_type
    text severity
    text status
  }
```

### 10.1 Tables

Seventeen tables in the default schema; LangGraph checkpoint tables are in the separate `langgraph` schema and are library-managed. The full DDL is Appendix A; the seed is Appendix B. Both were executed against `postgres:17` on 06 December 2026: all 17 tables and 12 indexes were created, the seed loaded, and verification queries Q1–Q3 returned the expected values.

| Group | Tables |
|---|---|
| Source data and ledger | `source_documents`, `audit_run_documents`, `vendors`, `invoices`, `bank_statements`, `bank_transactions`, `accounting_entries` |
| Runs, matching, workflow | `audit_runs`, `reconciliation_runs`, `reconciliation_matches`, `workflow_events`, `validation_issues`, `report_artifacts` |
| Findings and review | `audit_exceptions`, `exception_sources`, `exception_history`, `review_decisions` |

Money columns are `NUMERIC(18,2)`; dates are `DATE`; ids are identity columns, `UUID` (`run_id`) or natural text keys (`invoice_id`, `transaction_id`). `reconciliation_matches.invoice_id` is nullable, constrained so it may be NULL only for `NON_INVOICE` and `UNMATCHED`; no invoice is ever manufactured.

### 10.2 Idempotency design

| Concern | Mechanism |
|---|---|
| Re-ingesting the same file | `source_documents.sha256` unique; same file registered once |
| Re-importing records | `source_record_key` unique on invoices, transactions and accounting entries; `INSERT … ON CONFLICT (source_record_key) DO NOTHING` |
| Same key, different content | `record_hash` differs → a `DATA_CONFLICT` row in `validation_issues`; the existing row is **not** overwritten |
| Replayed reconciliation after resume | `UNIQUE (run_id, attempt_no)` on `reconciliation_runs`; matches unique on `(reconciliation_run_id, transaction_id, COALESCE(invoice_id,''))`; upserts |
| Repeated audit run, same inputs | `audit_runs.input_fingerprint`; the CLI returns the existing completed run unless `--force-new` |
| Repeated audit run with `--force-new` | New run and attempt rows (history), but **findings are keyed by `fingerprint`**: the existing exception row is updated (`last_seen_run_id`, `evidence`) and no duplicate is created |
| A previously resolved finding recurs | Status is **not** reopened automatically; `RECURRENCE_FLAGGED` is appended to `exception_history` |
| Decisions | `exception_history` and `review_decisions` are append-only; Alembic revision `0002` adds triggers that refuse UPDATE and DELETE on both tables |

## 11. LLM integration contracts

`LLMClient` methods and the guardrails are defined in `Final_Tech_Stack.md` section 5. Contract summary:

1. Every call returns a Pydantic-typed object or raises `LLM_RESPONSE_INVALID`.
2. Numeric content is never taken from an LLM response without re-validation by `Decimal` checks and evidence search.
3. `FakeLLMClient` returns canned, deterministic outputs, including deliberately invalid ones for the failure tests.
4. With `LLM_ENABLED=false` the system completes the whole workflow; narratives fall back to templated text built from the structured findings.

## 12. Mandatory tools

| Tool | Returns | Responsibility |
|---|---|---|
| `read_bank_statement(file_path)` | `list[BankTransaction]` + statement header | Parse the statement; page and source references; opening/closing balance |
| `extract_invoice_data(file_path)` | `list[Invoice]` | Header, vendor, date, taxable value, CGST, SGST, total, line items |
| `load_records_to_db(records)` | `LoadResult` | Validate; idempotent insert; categorize transactions |
| `match_transactions(period, tolerance)` | `ReconciliationResult` | One cascade pass; matched, partial, ambiguous, unmatched with rationale |
| `detect_duplicate_payments(period)` | `list[DuplicateCandidate]` | Section 7 |
| `calculate_tax_difference(period)` | `list[TaxDifference]` | Section 8 |
| `flag_suspicious_transaction(txn_id)` | `SuspicionAssessment` | Section 6 flags |
| `generate_audit_report(period)` | `ReportArtifact` | CSV, PDF and XLSX, evidence, follow-up |

Tools take typed arguments, return structured errors, log identifiers, use explicit transactions, and **no tool can initiate a payment, refund or ledger change**.

## 13. CLI (MVP interface)

```text
ledgerlens db upgrade                          # Alembic migrations
ledgerlens run --statement <pdf> --invoices <pdf> --period-start 2026-04-01 --period-end 2026-04-30
ledgerlens status <run_id>
ledgerlens review list <run_id>
ledgerlens review submit <run_id> --item <id> --decision APPROVE|REJECT|REQUEST_MORE_EVIDENCE|CORRECT|ABORT \
                          --reviewer <name> [--comment "..."]
ledgerlens resume <run_id>
ledgerlens report <run_id> --format csv,pdf
```

`run` prints the `run_id` and, when the gate is reached, `WAITING_FOR_REVIEW`. There is no authentication in the MVP: `--reviewer` is a required, recorded identity, not an access control.

## 14. Expected-findings oracle (supplied dataset)

These are the **expected outputs** derived from the source records. Tests assert against them; production logic must discover them and never hardcode these ids.

### 14.1 Transactions

| Txn | Category | Match type | Invoice | Note |
|---|---|---|---|---|
| TXN-001 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-101 | First payment (original) |
| TXN-002 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-102 | First payment (original) |
| TXN-003 | VENDOR_PAYMENT | REF_SURPLUS | INV-102 | Same day as TXN-002, bank ref U203 vs U202 |
| TXN-004 | CUSTOMER_RECEIPT | NON_INVOICE | — | Amount equals INV-106; must not match (direction guard) |
| TXN-005 | VENDOR_PAYMENT | PARTIAL_REF | INV-103 | ₹59,000 of ₹118,000 |
| TXN-006 | GST_STATUTORY_PAYMENT | NON_INVOICE | — | |
| TXN-007 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-104 | |
| TXN-008 | VENDOR_PAYMENT | UNMATCHED | — | Amount equals INV-105; must not match (vendor guard) |
| TXN-009 | BANK_CHARGE | NON_INVOICE | — | |
| TXN-010 | VENDOR_PAYMENT | REF_SURPLUS | INV-101 | 16 days after TXN-001 |
| TXN-011 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-106 | |
| TXN-012 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-105 | |

Totals: 5 × `EXACT_REF_AMOUNT`, 1 × `PARTIAL_REF`, 2 × `REF_SURPLUS`, 3 × `NON_INVOICE`, 1 × `UNMATCHED` (12).

### 14.2 Exceptions (exactly eight)

| # | Type | Subject | Amount (₹) | Severity | Sources |
|---|---|---|---:|---|---|
| 1 | `OVERPAYMENT` | INV-101 | 118,000.00 | HIGH | TXN-001, TXN-010, INV-101 |
| 2 | `DUPLICATE_PAYMENT_CANDIDATE` | INV-101 | 118,000.00 | MEDIUM (16 days apart) | TXN-001, TXN-010 |
| 3 | `OVERPAYMENT` | INV-102 | 23,600.00 | HIGH | TXN-002, TXN-003, INV-102 |
| 4 | `DUPLICATE_PAYMENT_CANDIDATE` | INV-102 | 23,600.00 | HIGH (same day) | TXN-002, TXN-003 |
| 5 | `PARTIAL_PAYMENT` | INV-103 | paid 59,000.00; outstanding 59,000.00 | MEDIUM | TXN-005, INV-103 |
| 6 | `UNMATCHED_BANK_DEBIT` | TXN-008 | 35,400.00 | HIGH | TXN-008 (flags: `MISSING_REFERENCE`, `VENDOR_WITHOUT_INVOICES`, `AMOUNT_EQUALS_UNRELATED_INVOICE`) |
| 7 | `UNPAID_INVOICE` | INV-107 | 29,500.00 | MEDIUM | INV-107 |
| 8 | `TAX_MISMATCH` | INV-106 | 1,000.00 (invoice 9,000.00 vs booked 8,000.00) | MEDIUM | INV-106, accounting entry for INV-106 |

**Expected absences:** no exception for TXN-004, TXN-006, TXN-009; none for INV-104 or INV-105; no `AMOUNT_MISMATCH`, `AMBIGUOUS_MATCH_CANDIDATE`, `UNKNOWN_VENDOR_OR_REFERENCE` or standalone `SUSPICIOUS_TRANSACTION`.

### 14.3 Invoices

| Invoice | Total | Matched | State |
|---|---:|---:|---|
| INV-101 | 118,000.00 | 236,000.00 | Overpaid by 118,000.00 |
| INV-102 | 23,600.00 | 47,200.00 | Overpaid by 23,600.00 |
| INV-103 | 118,000.00 | 59,000.00 | Partial; outstanding 59,000.00 |
| INV-104 | 47,200.00 | 47,200.00 | Settled |
| INV-105 | 35,400.00 | 35,400.00 | Settled |
| INV-106 | 59,000.00 | 59,000.00 | Settled; tax variance 1,000.00 |
| INV-107 | 29,500.00 | 0.00 | Unpaid |

### 14.4 Run-level expectations

- Statement balance check passes (computed closing 21,210.00 = stated closing).
- Two `reconciliation_runs` rows: attempt 0 (initial) and attempt 1 (`DATE_WINDOW_DAYS` 10); attempt 1 outcome `NO_PROGRESS`; `result_hash` identical.
- Four HIGH exceptions (#1, #3, #4, #6) force the human-review gate; four MEDIUM (#2, #5, #7, #8).
- After a second run with `--force-new`: still exactly eight rows in `audit_exceptions`.

## 15. Test design

Assignment minimum is eight tests including edge cases and a malformed input. This design defines 27. Status: see the executed results below.

| ID | Test | Traces to |
|---|---|---|
| T-01 | Extract all 12 bank statement transactions with page references | BR-001 |
| T-02 | Extract all 7 invoice headers and tax fields | BR-001 |
| T-03 | Malformed / truncated PDF → `PDF_PARSE_FAILED`, issue recorded, no crash | BR-002 |
| T-04 | Pydantic failure: missing required field, negative amount, bad direction | BR-002 |
| T-05 | Incorrect tax total (taxable + CGST + SGST ≠ total) rejected | BR-002 |
| T-06 | Statement balance mismatch detected (and the real statement passes) | BR-002, BR-015 |
| T-07 | Exact match: TXN-001/002/007/011/012 → `EXACT_REF_AMOUNT` | BR-005 |
| T-08 | Fuzzy reference (`INV101`) stays `FUZZY_CANDIDATE`, never confirmed | BR-005 |
| T-09 | Partial payment INV-103: paid 59,000, outstanding 59,000 | BR-005 |
| T-10 | Duplicate candidates: INV-102 HIGH (same day), INV-101 MEDIUM (16 days); nothing deleted | BR-006 |
| T-11 | INV-101 overpayment of 118,000 | BR-014 |
| T-12 | INV-102 overpayment of 23,600 | BR-014 |
| T-13 | Unpaid invoice INV-107 | BR-003, BR-005 |
| T-14 | Unmatched debit TXN-008 is not matched to INV-105 despite equal amount | BR-005 |
| T-15 | TXN-004, TXN-006, TXN-009 categorized separately, no exceptions raised | BR-008 |
| T-16 | Tax mismatch INV-106 = 1,000.00; the other six invoices tie | BR-007 |
| T-17 | Retry bounds and no-progress: dataset exits `NO_PROGRESS` after one retry; a fixture exhausts `MAX_RECONCILIATION_RETRIES` | BR-012, BR-020 |
| T-18 | Human interrupt and resume **after a process restart** using the PostgreSQL checkpoint | BR-010, BR-012, BR-019 |
| T-19 | Idempotent reruns: source ingestion, matches, exceptions; row counts unchanged | BR-003, BR-004, BR-016, BR-017 |
| T-20 | `FakeLLMClient`: full pipeline runs with no network (clean fixture: no review gate, `COMPLETED`) | BR-018 |
| T-21 | EURI/LLM response validation failure (invalid JSON, inconsistent totals, value absent from page) is rejected | BR-018 |
| T-22 | Direction and vendor guards: TXN-004 never matches INV-106; amount-only matching is impossible | BR-005 |
| T-23 | Name and reference normalization test vectors | BR-005 |
| T-24 | Full-run oracle: exactly the eight expected exceptions with the expected sources | BR-009, BR-011 |
| T-25 | Extraction repair cycle: malformed fixture → repair attempts → bound reached → human review | BR-012 |
| T-26 | Python 3.12.x compatibility smoke test (stack, checkpointer, driver, Alembic) | BR-017 |
| T-27 | Report artifacts: CSV and PDF exist (XLSX added by ADR-15, `test_reports_v2.py`); every finding lists its source ids | BR-011 |

**Executed results (12 December 2026, `uv run python -m pytest tests -q --cov=backend/app`: 261 passed, total coverage 96%).** Each row names the test module that asserts it; all passed.

| ID | Executed in | ID | Executed in |
|---|---|---|---|
| T-01, T-02 | `unit/test_docuvision.py` (supplied PDFs, both extractors) | T-15 | `unit/test_domain_rules.py`, `integration/test_reconciliation.py` |
| T-03 | `unit/test_docuvision.py`; `integration/test_oracle.py` (malformed to human review) | T-16 | `unit/test_taxora.py`, `integration/test_oracle.py` |
| T-04 | `unit/test_schemas.py`; `integration/test_persistence.py` | T-17 | `integration/test_graph.py` (NO_PROGRESS; bound 0 EXHAUSTED); `unit/test_graph_routing.py` |
| T-05, T-06 | `unit/test_domain_rules.py`, `unit/test_docuvision.py` | T-18 | `integration/test_graph.py` (start and resume in separate processes) |
| T-07, T-08, T-09 | `unit/test_domain_rules.py`, `integration/test_reconciliation.py` | T-19 | `integration/test_persistence.py`, `test_sentrix.py`, `test_oracle.py` (`--force-new`) |
| T-10, T-11, T-12 | `unit/test_anomalies.py`, `integration/test_sentrix.py`, `test_oracle.py` | T-20, T-21 | `integration/test_graph.py` (T-20); `unit/test_llm.py` (T-21) |
| T-13, T-14 | `integration/test_reconciliation.py`, `test_oracle.py` | T-22, T-23 | `integration/test_reconciliation.py`; `unit/test_domain_rules.py`, `test_no_float_in_financial_paths.py` |
| T-24 | `integration/test_oracle.py` | T-25 | `unit/test_docuvision.py`; `integration/test_graph.py` (repair, human review, correction) |
| T-26 | `integration/test_dependency_smoke.py` | T-27 | `integration/test_auditra.py` |

The LLD's separate "Status" sentence above lists earlier partial runs; this table is the current record. T-28 to T-30 (API) were executed in Phase 11 (`tests/integration/test_api.py`, 12 tests passed). T-31 to T-34 (frontend build, type check, lint, component states, axe, no money computed) were executed in Phase 12 (`npm run check`, 56 tests passed). T-35 (Playwright browser journey and an HTTP journey, both on the oracle), T-36 (`test_security.py`, `pip-audit`, `npm audit`) and T-37 (`docker compose up -d --build` with the full demo through the containers) were executed in Phase 13; results and the open items are in `TASK_TRACKER.md`. The endpoint list is in `docs/API_CONTRACT.md`. As built after the Phase 13 closing round: `tests/integration/test_api.py` has 34 tests and `npm run check` runs 130 Vitest tests (after Part B) (the earlier counts above are the Phase 11 and 12 results). Loaded records carry `source_document_id` (migration `0003`), the engine and the reads are scoped to the run's documents, resume is claimed by one atomic update of `audit_runs.status`, and the human-review node records its INTERRUPTED event once per gate.

Assertions check computed outcomes and source traceability, never LLM-generated prose.

## 16. Security and audit controls

Validate extension, MIME type and size; controlled upload storage. Treat extracted text as untrusted and ignore embedded instructions. Keep `EURI_API_KEY` in the environment; never log it or document contents unnecessarily. Record reviewer identity, decision, timestamp and comment in append-only tables. Expose no payment, refund or ledger-mutation tool. Log node status, retries and errors to `workflow_events`.

## 17. Open items

| Item | Status |
|---|---|
| EURI chat/vision/model/JSON-mode/PDF details | UNVERIFIED (`Final_Tech_Stack.md` §5) |
| Dependency compatibility on Python 3.12.x; checkpointer in the `langgraph` schema | Ad hoc smoke test passed on 06 Dec 2026 (`Final_Tech_Stack.md` section 8); the T-26 repository test is not written |
| PostgreSQL image tag and major version | Resolved: pinned to `postgres:17.12` (owner decision D-02, 07 December 2026) |
| Numeric defaults in section 2 | Uncalibrated |
| Assignment source file | `material/Client Requirements Document.pdf` is the confirmed file. `README.txt` and the earlier v1.0 drafts (since removed) cited `01_Assignment_Brief.pdf`, which is not in the repository; equivalence is **not assumed** |

---

## Appendix A — PostgreSQL schema (executed on `postgres:17`)

```sql
-- LedgerLens AI — PostgreSQL schema (design baseline)
-- Ported from material/04_database_schema_and_seed.sql (SQLite) and extended.
-- Fictional training data only. The Alembic baseline migration must mirror this file.
--
-- Port notes (SQLite -> PostgreSQL):
--   AUTOINCREMENT        -> GENERATED BY DEFAULT AS IDENTITY
--   PRAGMA foreign_keys  -> removed (PostgreSQL always enforces foreign keys)
--   REAL money columns   -> NUMERIC(18,2)
--   TEXT dates           -> DATE
--   Added: provenance + idempotency keys, txn_category, run/workflow/finding tables.
--
-- LangGraph checkpoint tables are NOT defined here. They live in the separate
-- schema `langgraph` and are created by the library's checkpointer setup step.

CREATE SCHEMA IF NOT EXISTS langgraph;

-- ---------------------------------------------------------------- source data
CREATE TABLE audit_runs (
  run_id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  thread_id         TEXT NOT NULL UNIQUE,              -- LangGraph thread id (= run_id as text)
  period_start      DATE NOT NULL,
  period_end        DATE NOT NULL,
  status            TEXT NOT NULL DEFAULT 'CREATED'
                    CHECK (status IN ('CREATED','RUNNING','WAITING_FOR_REVIEW',
                                      'COMPLETED','COMPLETED_WITH_OPEN_ITEMS','FAILED')),
  input_fingerprint TEXT NOT NULL,                     -- sha256 of input file hashes + period
  config_hash       TEXT NOT NULL,                     -- sha256 of effective configuration
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
  completed_at      TIMESTAMPTZ,
  CHECK (period_end >= period_start)
);

CREATE TABLE source_documents (
  source_document_id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  sha256             CHAR(64) NOT NULL UNIQUE,         -- content hash: same file is registered once
  doc_type           TEXT NOT NULL CHECK (doc_type IN ('BANK_STATEMENT','VENDOR_INVOICES','OTHER')),
  file_name          TEXT NOT NULL,
  page_count         INTEGER CHECK (page_count > 0),
  registered_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_run_documents (
  run_id             UUID   NOT NULL REFERENCES audit_runs(run_id),
  source_document_id BIGINT NOT NULL REFERENCES source_documents(source_document_id),
  PRIMARY KEY (run_id, source_document_id)
);

CREATE TABLE vendors (
  vendor_id       BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  vendor_name     TEXT NOT NULL UNIQUE,
  normalized_name TEXT NOT NULL
);

CREATE TABLE invoices (
  invoice_id         TEXT PRIMARY KEY,                 -- invoice number, e.g. INV-101
  vendor_id          BIGINT NOT NULL REFERENCES vendors(vendor_id),
  invoice_date       DATE NOT NULL,
  taxable_value      NUMERIC(18,2) NOT NULL CHECK (taxable_value >= 0),
  cgst               NUMERIC(18,2) NOT NULL CHECK (cgst >= 0),
  sgst               NUMERIC(18,2) NOT NULL CHECK (sgst >= 0),
  total_amount       NUMERIC(18,2) NOT NULL CHECK (total_amount >= 0),
  currency           CHAR(3) NOT NULL DEFAULT 'INR',
  source_document_id BIGINT REFERENCES source_documents(source_document_id),
  source_file        TEXT NOT NULL DEFAULT '03_Synthetic_Vendor_Invoices.pdf',
  source_page        INTEGER CHECK (source_page > 0),
  source_record_key  TEXT NOT NULL UNIQUE,             -- 'INV:<invoice_id>'
  record_hash        CHAR(64),                         -- hash of normalized content (conflict detection)
  extracted_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (ABS(total_amount - (taxable_value + cgst + sgst)) <= 0.01)
);

CREATE TABLE bank_statements (
  statement_id       BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  source_document_id BIGINT UNIQUE REFERENCES source_documents(source_document_id),
  account_ref        TEXT NOT NULL,
  period_start       DATE NOT NULL,
  period_end         DATE NOT NULL,
  opening_balance    NUMERIC(18,2) NOT NULL,
  closing_balance    NUMERIC(18,2) NOT NULL,
  currency           CHAR(3) NOT NULL DEFAULT 'INR',
  CHECK (period_end >= period_start)
);

CREATE TABLE bank_transactions (
  transaction_id     TEXT PRIMARY KEY,                 -- e.g. TXN-001
  statement_id       BIGINT NOT NULL REFERENCES bank_statements(statement_id),
  transaction_date   DATE NOT NULL,
  mode               TEXT NOT NULL,
  description        TEXT NOT NULL,
  invoice_reference  TEXT,
  direction          TEXT NOT NULL CHECK (direction IN ('DR','CR')),
  amount             NUMERIC(18,2) NOT NULL CHECK (amount >= 0),
  bank_reference     TEXT UNIQUE,
  txn_category       TEXT CHECK (txn_category IN ('VENDOR_PAYMENT','CUSTOMER_RECEIPT',
                                                  'GST_STATUTORY_PAYMENT','BANK_CHARGE','OTHER')),
                                                       -- NULL = not yet categorized
  source_document_id BIGINT REFERENCES source_documents(source_document_id),
  source_file        TEXT NOT NULL DEFAULT '02_Synthetic_Bank_Statement.pdf',
  source_page        INTEGER CHECK (source_page > 0),
  source_record_key  TEXT NOT NULL UNIQUE,             -- 'BANK:<transaction_id>:<bank_reference>'
  record_hash        CHAR(64),
  extracted_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE accounting_entries (
  entry_id          BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  invoice_id        TEXT REFERENCES invoices(invoice_id),
  vendor_name       TEXT NOT NULL,
  booked_total      NUMERIC(18,2) NOT NULL,
  booked_tax        NUMERIC(18,2) NOT NULL,
  entry_date        DATE NOT NULL,
  source_record_key TEXT NOT NULL UNIQUE               -- 'ACC:<invoice_id>:<entry_date>'
);

-- ------------------------------------------------------- matching and findings
CREATE TABLE reconciliation_runs (
  reconciliation_run_id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  run_id                UUID NOT NULL REFERENCES audit_runs(run_id),
  attempt_no            INTEGER NOT NULL CHECK (attempt_no >= 0),   -- 0 = initial cascade pass
  strategy              TEXT NOT NULL,                              -- e.g. INITIAL, WIDEN_DATE_WINDOW
  parameters            JSONB NOT NULL DEFAULT '{}',
  result_hash           CHAR(64) NOT NULL,                          -- hash of unresolved set (no-progress check)
  unresolved_count      INTEGER NOT NULL DEFAULT 0,
  outcome               TEXT NOT NULL CHECK (outcome IN ('RESOLVED','UNRESOLVED','NO_PROGRESS','EXHAUSTED')),
  created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (run_id, attempt_no)
);

CREATE TABLE reconciliation_matches (
  match_id              BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  reconciliation_run_id BIGINT NOT NULL REFERENCES reconciliation_runs(reconciliation_run_id),
  transaction_id        TEXT NOT NULL REFERENCES bank_transactions(transaction_id),
  invoice_id            TEXT REFERENCES invoices(invoice_id),       -- NULL for NON_INVOICE / UNMATCHED
  matched_amount        NUMERIC(18,2) NOT NULL CHECK (matched_amount >= 0),
  match_type            TEXT NOT NULL CHECK (match_type IN
                          ('EXACT_REF_AMOUNT','PARTIAL_REF','REF_SURPLUS','VENDOR_AMOUNT_WINDOW',
                           'FUZZY_CANDIDATE','NON_INVOICE','UNMATCHED')),
  confidence            NUMERIC(4,3) NOT NULL CHECK (confidence BETWEEN 0 AND 1),
  rationale             TEXT NOT NULL,
  review_status         TEXT NOT NULL DEFAULT 'NOT_REQUIRED'
                        CHECK (review_status IN ('NOT_REQUIRED','PENDING','ACCEPTED','REJECTED')),
  created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (invoice_id IS NOT NULL OR match_type IN ('NON_INVOICE','UNMATCHED'))
);
CREATE UNIQUE INDEX uq_match_logical
  ON reconciliation_matches (reconciliation_run_id, transaction_id, COALESCE(invoice_id, ''));

CREATE TABLE audit_exceptions (
  exception_id           BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  fingerprint            CHAR(64) NOT NULL UNIQUE,   -- sha256(type | sorted source ids | period)
  exception_type         TEXT NOT NULL CHECK (exception_type IN
                           ('DUPLICATE_PAYMENT_CANDIDATE','OVERPAYMENT','PARTIAL_PAYMENT',
                            'UNMATCHED_BANK_DEBIT','UNPAID_INVOICE','AMOUNT_MISMATCH','TAX_MISMATCH',
                            'UNKNOWN_VENDOR_OR_REFERENCE','SUSPICIOUS_TRANSACTION',
                            'AMBIGUOUS_MATCH_CANDIDATE')),
  severity               TEXT NOT NULL CHECK (severity IN ('LOW','MEDIUM','HIGH')),
  related_transaction_id TEXT REFERENCES bank_transactions(transaction_id),
  related_invoice_id     TEXT REFERENCES invoices(invoice_id),
  amount                 NUMERIC(18,2),
  explanation            TEXT NOT NULL,
  evidence               JSONB NOT NULL DEFAULT '{}',
  status                 TEXT NOT NULL DEFAULT 'OPEN'
                         CHECK (status IN ('OPEN','UNDER_REVIEW','RESOLVED','DISMISSED')),
  first_seen_run_id      UUID NOT NULL REFERENCES audit_runs(run_id),
  last_seen_run_id       UUID NOT NULL REFERENCES audit_runs(run_id),
  created_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at             TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Every finding links to ALL of its source records (duplicates involve two or more).
CREATE TABLE exception_sources (
  exception_id BIGINT NOT NULL REFERENCES audit_exceptions(exception_id),
  source_type  TEXT   NOT NULL CHECK (source_type IN ('BANK_TRANSACTION','INVOICE','ACCOUNTING_ENTRY')),
  source_id    TEXT   NOT NULL,
  role         TEXT   NOT NULL DEFAULT 'EVIDENCE',
  PRIMARY KEY (exception_id, source_type, source_id)
);

-- Append-only: decisions and status changes are never overwritten.
CREATE TABLE exception_history (
  history_id   BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  exception_id BIGINT NOT NULL REFERENCES audit_exceptions(exception_id),
  event_type   TEXT NOT NULL CHECK (event_type IN
                 ('DETECTED','EVIDENCE_UPDATED','STATUS_CHANGED','DECISION_RECORDED','RECURRENCE_FLAGGED')),
  from_status  TEXT,
  to_status    TEXT,
  actor        TEXT NOT NULL,                            -- 'system' or reviewer identity
  comment      TEXT,
  run_id       UUID REFERENCES audit_runs(run_id),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE review_decisions (
  review_decision_id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  run_id             UUID NOT NULL REFERENCES audit_runs(run_id),
  exception_id       BIGINT REFERENCES audit_exceptions(exception_id),
  review_item_type   TEXT NOT NULL CHECK (review_item_type IN ('EXCEPTION','EXTRACTION_FAILURE','MATCH_CANDIDATE')),
  decision           TEXT NOT NULL CHECK (decision IN ('APPROVE','REJECT','REQUEST_MORE_EVIDENCE','CORRECT','ABORT')),
  reviewer           TEXT NOT NULL,
  comment            TEXT,
  payload            JSONB NOT NULL DEFAULT '{}',        -- e.g. corrected records for CORRECT
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE validation_issues (
  issue_id           BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  run_id             UUID NOT NULL REFERENCES audit_runs(run_id),
  source_document_id BIGINT REFERENCES source_documents(source_document_id),
  source_page        INTEGER,
  record_ref         TEXT,
  code               TEXT NOT NULL,        -- FILE_INVALID, PDF_PARSE_FAILED, EXTRACTION_INCOMPLETE, VALIDATION_FAILED ...
  severity           TEXT NOT NULL CHECK (severity IN ('WARNING','ERROR')),
  message            TEXT NOT NULL,
  resolved           BOOLEAN NOT NULL DEFAULT FALSE,
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE report_artifacts (
  artifact_id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  run_id      UUID NOT NULL REFERENCES audit_runs(run_id),
  format      TEXT NOT NULL CHECK (format IN ('CSV','PDF')),  -- migration 0005 adds 'XLSX' (ADR-15)
  file_path   TEXT NOT NULL,
  sha256      CHAR(64) NOT NULL,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (run_id, format, sha256)
);

CREATE TABLE workflow_events (
  event_id   BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  run_id     UUID NOT NULL REFERENCES audit_runs(run_id),
  node       TEXT NOT NULL,
  status     TEXT NOT NULL CHECK (status IN ('STARTED','SUCCEEDED','FAILED','RETRY_SCHEDULED','INTERRUPTED','RESUMED')),
  detail     JSONB NOT NULL DEFAULT '{}',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- -------------------------------------------------------------------- indexes
CREATE INDEX idx_invoice_vendor_date ON invoices (vendor_id, invoice_date);
CREATE INDEX idx_bank_invoice_ref    ON bank_transactions (invoice_reference);
CREATE INDEX idx_bank_date           ON bank_transactions (transaction_date);
CREATE INDEX idx_bank_category       ON bank_transactions (txn_category);
CREATE INDEX idx_accounting_invoice  ON accounting_entries (invoice_id);
CREATE INDEX idx_match_txn           ON reconciliation_matches (transaction_id);
CREATE INDEX idx_match_invoice       ON reconciliation_matches (invoice_id);
CREATE INDEX idx_exception_status    ON audit_exceptions (status, severity);
CREATE INDEX idx_exception_txn       ON audit_exceptions (related_transaction_id);
CREATE INDEX idx_exception_invoice   ON audit_exceptions (related_invoice_id);
CREATE INDEX idx_events_run          ON workflow_events (run_id, created_at);
```

## Appendix B — PostgreSQL seed and verification queries (executed on `postgres:17`)

```sql
-- LedgerLens AI — PostgreSQL seed (ported from material/04_database_schema_and_seed.sql)
-- Fictional training data only. Values are identical to the starter seed; only the
-- types, provenance keys and the bank_statements header row are new.
-- txn_category is left NULL on purpose: categorization is performed by the pipeline.

INSERT INTO vendors (vendor_name, normalized_name) VALUES
('ACME OFFICE SYSTEMS','ACME OFFICE SYSTEMS'),
('PAPER & PENS CO','PAPER PENS CO'),
('TECHNOVA SERVICES','TECHNOVA SERVICES'),
('METRO FACILITIES','METRO FACILITIES'),
('NORTHSTAR LOGISTICS','NORTHSTAR LOGISTICS'),
('BRIGHT CLOUD HOSTING','BRIGHT CLOUD HOSTING'),
('PIXELWORKS DESIGN','PIXELWORKS DESIGN'),
('UNKNOWN CONSULTING','UNKNOWN CONSULTING');

INSERT INTO invoices
  (invoice_id, vendor_id, invoice_date, taxable_value, cgst, sgst, total_amount, currency, source_file, source_page, source_record_key) VALUES
('INV-101',1,'2026-04-01',100000.00,9000.00,9000.00,118000.00,'INR','03_Synthetic_Vendor_Invoices.pdf',1,'INV:INV-101'),
('INV-102',2,'2026-04-02', 20000.00,1800.00,1800.00, 23600.00,'INR','03_Synthetic_Vendor_Invoices.pdf',2,'INV:INV-102'),
('INV-103',3,'2026-04-04',100000.00,9000.00,9000.00,118000.00,'INR','03_Synthetic_Vendor_Invoices.pdf',3,'INV:INV-103'),
('INV-104',4,'2026-04-08', 40000.00,3600.00,3600.00, 47200.00,'INR','03_Synthetic_Vendor_Invoices.pdf',4,'INV:INV-104'),
('INV-105',5,'2026-04-19', 30000.00,2700.00,2700.00, 35400.00,'INR','03_Synthetic_Vendor_Invoices.pdf',5,'INV:INV-105'),
('INV-106',6,'2026-04-19', 50000.00,4500.00,4500.00, 59000.00,'INR','03_Synthetic_Vendor_Invoices.pdf',6,'INV:INV-106'),
('INV-107',7,'2026-04-21', 25000.00,2250.00,2250.00, 29500.00,'INR','03_Synthetic_Vendor_Invoices.pdf',7,'INV:INV-107');

INSERT INTO bank_statements (account_ref, period_start, period_end, opening_balance, closing_balance) VALUES
('XXXX-TRAINING-0042','2026-04-01','2026-04-30',500000.00,21210.00);

INSERT INTO bank_transactions
  (transaction_id, statement_id, transaction_date, mode, description, invoice_reference, direction, amount, bank_reference, source_file, source_page, source_record_key) VALUES
('TXN-001',1,'2026-04-02','NEFT','ACME OFFICE SYSTEMS','INV-101','DR',118000.00,'N101','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-001:N101'),
('TXN-002',1,'2026-04-03','UPI','PAPER & PENS CO','INV-102','DR',23600.00,'U202','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-002:U202'),
('TXN-003',1,'2026-04-03','UPI','PAPER & PENS CO','INV-102','DR',23600.00,'U203','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-003:U203'),
('TXN-004',1,'2026-04-05','NEFT','CLIENT RECEIPT - ORBIT','ORBIT-APR','CR',59000.00,'C405','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-004:C405'),
('TXN-005',1,'2026-04-07','NEFT','TECHNOVA SERVICES','INV-103','DR',59000.00,'N407','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-005:N407'),
('TXN-006',1,'2026-04-09','NEFT','GST PAYMENT','GST-APR','DR',18000.00,'G409','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-006:G409'),
('TXN-007',1,'2026-04-10','NEFT','METRO FACILITIES','INV-104','DR',47200.00,'N410','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-007:N410'),
('TXN-008',1,'2026-04-12','NEFT','UNKNOWN CONSULTING','NO-REF','DR',35400.00,'N412','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-008:N412'),
('TXN-009',1,'2026-04-15','BANK CHG','BANK SERVICE CHARGE','CHG-APR','DR',590.00,'B415','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-009:B415'),
('TXN-010',1,'2026-04-18','NEFT','ACME OFFICE SYSTEMS','INV-101','DR',118000.00,'N418','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-010:N418'),
('TXN-011',1,'2026-04-20','NEFT','BRIGHT CLOUD HOSTING','INV-106','DR',59000.00,'N420','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-011:N420'),
('TXN-012',1,'2026-04-22','NEFT','NORTHSTAR LOGISTICS','INV-105','DR',35400.00,'N422','02_Synthetic_Bank_Statement.pdf',1,'BANK:TXN-012:N422');

INSERT INTO accounting_entries (invoice_id, vendor_name, booked_total, booked_tax, entry_date, source_record_key) VALUES
('INV-101','ACME OFFICE SYSTEMS',118000.00,18000.00,'2026-04-02','ACC:INV-101:2026-04-02'),
('INV-102','PAPER & PENS CO',      23600.00, 3600.00,'2026-04-03','ACC:INV-102:2026-04-03'),
('INV-103','TECHNOVA SERVICES',   118000.00,18000.00,'2026-04-07','ACC:INV-103:2026-04-07'),
('INV-104','METRO FACILITIES',     47200.00, 7200.00,'2026-04-10','ACC:INV-104:2026-04-10'),
('INV-105','NORTHSTAR LOGISTICS',  35400.00, 5400.00,'2026-04-22','ACC:INV-105:2026-04-22'),
('INV-106','BRIGHT CLOUD HOSTING', 59000.00, 8000.00,'2026-04-20','ACC:INV-106:2026-04-20'),
('INV-107','PIXELWORKS DESIGN',    29500.00, 4500.00,'2026-04-21','ACC:INV-107:2026-04-21');

-- ----------------------------------------------------------------------------
-- Verification queries (not part of the load). Expected results are listed below
-- and form part of the expected-findings oracle in LLD.md section 14.
-- ----------------------------------------------------------------------------

-- Q1 repeated references for debits. Expected: INV-101 (2, 236000.00), INV-102 (2, 47200.00).
-- SELECT invoice_reference, COUNT(*) AS payment_count, SUM(amount) AS total_paid
-- FROM bank_transactions WHERE direction='DR' AND invoice_reference LIKE 'INV-%'
-- GROUP BY invoice_reference HAVING COUNT(*) > 1;

-- Q2 invoice tax vs booked tax. Expected: exactly one row, INV-106, difference 1000.00.
-- SELECT i.invoice_id, (i.cgst + i.sgst) AS invoice_tax, a.booked_tax,
--        (i.cgst + i.sgst - a.booked_tax) AS tax_difference
-- FROM invoices i JOIN accounting_entries a ON a.invoice_id = i.invoice_id
-- WHERE ABS((i.cgst + i.sgst) - a.booked_tax) > 0.01;

-- Q3 statement balance integrity. Expected: computed_closing = closing_balance = 21210.00.
-- SELECT s.opening_balance + SUM(CASE WHEN t.direction='CR' THEN t.amount ELSE -t.amount END) AS computed_closing,
--        s.closing_balance
-- FROM bank_statements s JOIN bank_transactions t USING (statement_id)
-- GROUP BY s.statement_id, s.opening_balance, s.closing_balance;
```

---

**End of Low-Level Design (LLD) — LedgerLens AI**

### Reporting v2 (ADR-15, Phase 14, built 12 Dec 2026, not yet tested)

`build_report_data` returns one `ReportData` for the CSV, PDF and XLSX writers: findings with plain explanation, impact lines per type, evidence with file and page, decisions with reviewer and time, recommended remedy and pending-action block; invoice and transaction rows; KPIs; chart series; management groups; an interpretation; limitations; a data classification (`SYNTHETIC SAMPLE DATA` only when every source file name says synthetic). `domain/exposure.py` computes exposure from invoice positions and distinct records (overpayment surplus, duplicate-candidate amount, outstanding balance, unmatched debit, tax variance) and lists overlaps instead of adding them; `payment_side` is surplus + unmatched + uncovered duplicate amount. The interpretation is computed in code; one overview paragraph may be reworded through `LLMClient.explain` and is kept only if `validate_explanation` passes, otherwise the deterministic text stays. Tables `finding_actions` and `finding_action_events` (append-only) hold follow-up work; action status is independent of `audit_exceptions.status`. CSV columns are unchanged. Severity values remain LOW, MEDIUM, HIGH.


### Metrics and observability (ADR-17, built 12 Dec 2026)

`metrics/definitions.py` is the catalogue (40 metrics: id, name, category, kind, unit, formula, source, note). `repositories/metrics.py::collect(session, run_id | None)` returns `RawFacts` (counts and timestamps only; the single place metric SQL lives). `metrics/calculations.py` turns facts into `Calc(value, numerator, denominator, breakdown, note)`: `ratio()` returns `value=None` for a zero denominator, `node_durations()` is the gap between completion events and skips the gap after INTERRUPTED. `metrics/collector.py::collect_metrics` builds `Metric` objects (status AVAILABLE, NOT_AVAILABLE or PROPOSED); each group is isolated, so one failing group never hides the rest. `metrics/alerts.py::evaluate` gives OK, FIRING or UNKNOWN from thresholds in `Settings` (`alert_*`). `llm/stats.py` holds in-process EURI call counters fed by `LoggedLLMClient`. API: `GET /api/v1/metrics[?run_id=]`, `GET /api/v1/metrics/prometheus` (flag). Reports: `ReportData.metrics` (a fixed, clock-free subset) feeds the PDF section and the XLSX "Run Metrics" sheet. Tests: `tests/unit/test_metrics.py`, `test_metrics_docs.py`, `tests/integration/test_metrics_api.py`, `test_reports_v2.py::test_report_metrics_match_the_metrics_api_in_pdf_and_xlsx`.

### EURI chat adapter (ADR-16)

`llm/euri.py::EuriLLMClient(transport)`: with no transport every method raises `CapabilityNotVerified`; with the OpenAI-SDK transport (`openai_transport`, built by `build_llm_client` only when `LLM_ENABLED` and a key exist) `explain` uses `euri-chat-smart`, `classify` `euri-chat-fast` and `rank_candidates` `euri-reasoning`. Replies are parsed into the strict `schemas/llm.py` types and checked by `llm/validation.py`. `extract_fields` (vision) always refuses. Tests: `tests/unit/test_euri_adapter.py`.

### Similarity and evaluation (ADR-18, built 12 Dec 2026)

`domain/similarity.py`: `similarity(a, b)` is `max(fuzz.ratio, fuzz.token_sort_ratio)` from RapidFuzz as a `Decimal` (3 places); `score(a, b, threshold)` adds `algorithm` and `band` (HIGH >= 0.95, MEDIUM >= threshold, LOW). `matching.py` stage 4 writes the score, algorithm and band into the FUZZY_CANDIDATE rationale; the candidate is still `pending` review. `evaluation/harness.py::evaluate(dataset, threshold)` returns a `Report` (confusion matrix, precision, recall, F1, per-scenario results, wrong cases, dataset and version, INSUFFICIENT_DATA below 30 cases or 10 per class). `evaluation/datasets.py` holds the synthetic `vendor-name-pairs` set (43 pairs). The result feeds metric `qual.vendor_similarity` (kind EVAL). Tests: `tests/unit/test_similarity_eval.py`; the oracle tests confirm the findings are unchanged.

