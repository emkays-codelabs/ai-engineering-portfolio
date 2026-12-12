# LedgerLens AI — System Design

**Product:** Autonomous Financial Intelligence & Audit Platform
**By:** Saffronyx.in — *Designing Intelligent Systems That Last.*
**Version:** 1.1 | **Status:** Living document (ADR-11, 07 December 2026; updated in the same change as the code) | **Date:** 06 December 2026
**Supersedes:** the v1.0 draft (removed from the repository; this is the only maintained copy). `LLD.md` is canonical for the graph, database, matching rules and expected findings.

**Companion:** `Workflow_and_Agentic_Architecture.md` explains the complete workflow, the agentic control plane, the six agents and the 14 nodes with diagrams, in narrative form. This document and `LLD.md` win on any conflict.

---

## 1. Purpose

End-to-end system design for LedgerLens AI: components, agents, data flow, orchestration, persistence, EURI integration, safety controls, reporting and test strategy. The assignment brief (`material/Client Requirements Document.pdf`) is authoritative for mandatory requirements; anything else is a **proposed design choice**.

## 2. Product overview and boundaries

LedgerLens AI processes a bank-statement PDF, a vendor-invoice PDF and accounting records in PostgreSQL; extracts and validates data; reconciles payments to invoices; identifies exceptions; and generates evidence-backed CSV/PDF reports, pausing for human review where required.

**In scope:** PDF intake, extraction, validation; PostgreSQL persistence; deterministic reconciliation and exception analysis; LangGraph orchestration with two bounded cycles, checkpointing and human interrupt/resume; reporting; testing; a CLI.
**Out of scope:** payments or refunds; automatic ledger changes; tax filing; legal audit opinions; live bank connections; a web UI or public API; RAG, vector search, embeddings; treating synthetic records as real evidence.

## 3. Design principles

1. **Deterministic calculations** — SQL/Python does all arithmetic, matching and tax comparison; an LLM never does.
2. **Evidence-backed conclusions** — every match and exception links to all its source records, with a rationale.
3. **Human control** — approval before an exception is resolved, ledger data changes or money moves. The system must not move money.
4. **Explicit uncertainty** — fuzzy and ambiguous candidates stay reviewable; never silently promoted.
5. **Idempotency** — reruns and resumes create no duplicate source records, matches or exceptions.
6. **Bounded retries** — every loop has a maximum, a changed input and a recorded reason.
7. **Auditability** — provenance, status, decisions and history are preserved.
8. **Modularity** — orchestration, agents, domain rules, data access and reporting are separate.
9. **Safe document handling** — document content is untrusted data, never instructions.
10. **No amount-only matching** — direction, vendor, reference, date and context are all required.

## 4. Architecture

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

Layers: **CLI** → **audit-run service** → **LangGraph runtime** (PostgreSQL checkpointer) → **agents and deterministic services** → **PostgreSQL / file storage** → **report service**. Shared services: PDF parsing and validation, SQLAlchemy repositories, file storage, structured logging and audit events, the `LLMClient` layer.

The figure is the canonical graph (14 nodes); conditional edges decide the actual path. Stage names are nodes or capabilities, not agents.

## 5. Agent design

Six agents: one supervisor and five specialists. Responsibilities, owned nodes and technology: `HLD.md` §3 and `Final_Tech_Stack.md` §4.

| Agent | Primary responsibility | Never does |
|---|---|---|
| NEXUS | Routing, retry bounds, review gates, run status | Decide routing with an LLM; act as a source of financial truth |
| DOCUVISION | Extract, normalize, validate, repair; keep page provenance | Trust a model's arithmetic |
| RECONEX | Run the matching cascade; drive bounded investigation | Auto-confirm an uncertain match |
| SENTRIX | Overpayment, duplicate candidates, unmatched debits, suspicion flags | Declare fraud from a duplicate candidate |
| TAXORA | Invoice GST versus booked tax, with `Decimal` | Let an LLM produce the numbers |
| AUDITRA | Evidence completeness, review queue, narratives | Authorize a financial action or change records |

## 6. End-to-end data flow

1. The user runs `ledgerlens run` with the two PDFs and a period.
2. `intake_node` validates, hashes and registers the files and creates the run.
3. `extraction_node` extracts with PyMuPDF; `validation_node` checks schemas, totals, tax and the statement balance.
4. Invalid records go to `repair_node` (a different strategy each time, bounded) or, when exhausted, to a human.
5. `database_load_node` upserts records idempotently and categorizes transactions.
6. `reconciliation_node` runs one matching cascade; `retry_decision_node` decides whether a bounded retry with changed parameters is worthwhile.
7. `tax_analysis_node` and `anomaly_analysis_node` produce evidence-linked findings.
8. `audit_review_node` checks evidence completeness, drafts narratives and builds the review queue.
9. High-risk findings pause at `human_review_node`; decisions resume the graph.
10. `report_generation_node` writes CSV, PDF and XLSX artifacts (ADR-15); `completion_node` sets the final status.

Each stage records status and source identifiers; failed or incomplete records never disappear silently.

## 7. Orchestration

The node table, the exhaustive conditional-edge table, the checkpoint/interrupt/resume procedure and terminal conditions are defined once, in `LLD.md` §4. Summary:

- **After validation:** valid → load; repairable with budget and progress → repair; otherwise → human review.
- **After reconciliation:** unresolved items with budget and progress → investigation; otherwise → tax analysis.
- **After audit review:** any HIGH finding or pending candidate → human review; otherwise → report.
- **After human review:** abort → completion (failed); correct → validation; request more evidence (bounded) → investigation; decided → report.
- **Resume:** the same `thread_id` after a process restart; every writing node is idempotent.
- A completed workflow is never proof that an exception was resolved.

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

## 8. Matching: cascade versus bounded retry

The **matching cascade** is one deterministic pass of five stages (exact reference + amount; partial; vendor + amount + date window; fuzzy candidate; unmatched), guarded by direction, category and vendor identity. The **bounded retry** is a separate loop that re-runs reconciliation with changed parameters (a wider date window, a lower fuzzy threshold, an optional LLM-ranked candidate list), stores each attempt, detects no-progress through a result hash, never confirms a match, and escalates to human review. Human review is a routing outcome, not a retry. Rules, schedule and the expected behaviour on the supplied data (one retry, exit `NO_PROGRESS`): `LLD.md` §5.

## 9. Data architecture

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

PostgreSQL, 17 tables, `NUMERIC(18,2)` money. Non-invoice items are categories (`txn_category`) with `NON_INVOICE` match rows, never manufactured invoices and never automatic exceptions. Idempotency: source keys and content hashes, per-attempt reconciliation rows, exception fingerprints with append-only history. DDL and seed: `LLD.md` Appendices A and B (executed against `postgres:17` on 06 December 2026: all tables and indexes created, seed loaded, three verification queries matched the expected values).

## 10. Exception and tax analysis

| Exception | Detection | Severity (default) |
|---|---|---|
| `OVERPAYMENT` | Matched payments exceed the invoice total | HIGH |
| `DUPLICATE_PAYMENT_CANDIDATE` | Same reference, vendor and amount; scored on proximity and reversal context | HIGH / MEDIUM / LOW |
| `PARTIAL_PAYMENT` | Matched total below invoice total | MEDIUM |
| `UNMATCHED_BANK_DEBIT` | Vendor debit with no confident match after retry | HIGH |
| `UNPAID_INVOICE` | No payment in the period | MEDIUM |
| `AMOUNT_MISMATCH` | Reference-matched payment differs beyond tolerance | MEDIUM |
| `TAX_MISMATCH` | `ABS((cgst + sgst) − booked_tax)` beyond tolerance | MEDIUM |
| `UNKNOWN_VENDOR_OR_REFERENCE` | Debit in category `OTHER` | HIGH |
| `SUSPICIOUS_TRANSACTION` | Rule flags with no other covering exception | by rule |
| `AMBIGUOUS_MATCH_CANDIDATE` | A fuzzy candidate awaiting review | MEDIUM |

Every exception carries type, severity, all related source ids, amount, explanation, status, evidence and a fingerprint. Severity defaults are uncalibrated configuration.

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

## 11. EURI integration architecture

**LLM call path and validation**

```mermaid
flowchart LR
  N[Workflow node] --> I[LLMClient interface]
  I --> F["FakeLLMClient: tests and LLM_ENABLED=false"]
  I --> E["EuriLLMClient: only after verification"]
  E --> V1[Pydantic schema]
  V1 --> V2[Decimal arithmetic checks]
  V2 --> V3[Source-evidence check]
  V3 -->|pass| OK[Advisory use or persisted extraction field]
  V3 -->|fail| BAD["LLM_RESPONSE_INVALID: repair or human review"]
```

- **Models:** `euri-vision` (scanned pages, repair path, off by default), `euri-chat-smart` (narratives), `euri-reasoning` (optional candidate ranking and explanation), `euri-chat-fast` (optional classification). Image-generation and embedding models are not used.
- **Verification status:** SDK, base URL, `EURI_API_KEY` and `images.generate` are confirmed from a user-supplied example; chat, vision input, PDF input, JSON mode, model-id availability, limits and pricing are **UNVERIFIED**. The official page `https://euron.one/euri` returned only a title when fetched. See `Final_Tech_Stack.md` §5.
- **Guardrails:** an LLM never calculates, approves or confirms a match; ranked candidates stay `FUZZY_CANDIDATE`; the pipeline completes with `LLM_ENABLED=false`.

## 12. Reporting

Contents: audit period and run metadata; executive summary; source documents processed; extraction and validation summary; reconciliation totals; matched, partial, ambiguous and unmatched records; duplicate candidates; overpayments; unpaid invoices; unmatched debits; tax differences; suspicious findings; non-invoice categorization; transaction-level evidence with page references; suggested next actions; human decisions and outstanding items. Formats: CSV and PDF (`report_artifacts` records path and hash). Report generation never changes an exception's status. Reporting policy: a payment can appear both as a match allocation and in a finding; totals are reported so that an amount is not double-counted (match totals and finding totals are separate sections).

## 13. Code organization

See `Project_Tree.md` in the repository root.

## 14. Security, safety and auditability

Treat PDF text and model output as untrusted; ignore instructions inside documents; validate file type, size and extraction output; keep `EURI_API_KEY` and database credentials outside source control; least privilege; record reviewer identity, decision, timestamp and comment; expose no payment, refund or ledger-mutation tool; keep report explanations grounded in stored evidence.

## 15. Failure handling and recovery

Categories: `FILE_INVALID`, `PDF_PARSE_FAILED`, `EXTRACTION_INCOMPLETE`, `VALIDATION_FAILED`, `DB_CONSTRAINT_FAILED`, `MATCHING_FAILED`, `LLM_RESPONSE_INVALID`, `REVIEW_REQUIRED`, `REPORT_FAILED`. For each failure: record run and source ids; record stage and category; classify transient, repairable or terminal; retry only when it can change the outcome and within the bound; otherwise route to human review or a clear `FAILED` state; keep the checkpoint.

## 16. Testing strategy

Twenty-seven tests are designed (`LLD.md` §15): extraction, malformed input, validation, balance, each matching and exception case, direction and vendor guards, normalization, retry bounds and no-progress, restart-safe interrupt/resume, idempotent reruns, fake-LLM and invalid-LLM-response behaviour, the full-run oracle, report artifacts and the Python 3.12.x smoke test. PostgreSQL tests use a real PostgreSQL test database. Executed so far: T-26 and 6 unit tests (12 passed, 06 Dec 2026); the other 26 are not yet written.

## 17. Acceptance criteria

As `BRD.md` §9. The design is implemented when all nine criteria hold and the oracle (exactly eight exceptions) is reproduced by logic.

## 18. MVP versus future

| MVP | Future |
|---|---|
| CLI; PostgreSQL; 6 agents; 14 nodes; CSV/PDF; `FakeLLMClient`; optional EURI chat | FastAPI; review dashboard; role-based and two-person approval |
| Text-based PDF extraction | EURI Vision for scans; OCR comparison |
| Deterministic matching with fuzzy candidates | Embeddings/RAG over audit history |
| Local file storage | Object storage; containerized worker |

## 19. Open decisions and verification items

1. EURI: chat endpoint and payload, auth, model ids, vision input, PDF input, JSON mode — UNVERIFIED.
2. Python 3.12.x with LangGraph PostgreSQL checkpointer, SQLAlchemy and psycopg — ad hoc smoke test passed on 06 Dec 2026; the T-26 repository test is written and passed (12 repository tests passed on 06 Dec 2026).
3. Phase 10 status: the 14-node graph, the review gate, the CLI, the LLM guardrails and the oracle run are implemented and tested, including a restart.
3. Checkpointer in the `langgraph` schema — works through the connection `search_path` option (smoke test); to be exercised with the 14-node graph in Phase 08.
4. PostgreSQL image tag — pinned to `postgres:17.12` (owner decision D-02, 07 Dec 2026).
5. Numeric defaults (tolerances, windows, thresholds, severities) — uncalibrated.
6. Which model, if any, is enabled for narratives in the demo.

## 20. Source alignment and unresolved contradictions

Based on `material/`: `Client Requirements Document.pdf`, `02_Synthetic_Bank_Statement.pdf`, `03_Synthetic_Vendor_Invoices.pdf`, `04_database_schema_and_seed.sql`, `README.txt`. The agent names and node names are the agreed project vocabulary.

Unresolved from the available sources:
- `material/README.txt` and the earlier v1.0 drafts (since removed) cited `01_Assignment_Brief.pdf`; that file is not in the repository. Equivalence with `Client Requirements Document.pdf` is not assumed.
- An earlier technology baseline (FastAPI, React, Python 3.11+, a differently named graph) was removed on the owner's instruction; follows `CLAUDE.md`.
- `material/README.txt` calls the seed "SQLite-compatible"; superseded by the PostgreSQL port.

---

**End of System Design — LedgerLens AI**

## Reporting v2 and action tracking (ADR-15)

The report service renders one `ReportData` into PDF (ReportLab), XLSX (openpyxl, seven sheets including Run Metrics (ADR-17), native charts, deterministic bytes) and CSV (unchanged). Exposure is computed by `domain/exposure.py` from stored records and is shown per category with its overlaps; it is never one summed loss figure. AI interpretation is optional and validated; EURI is the only provider (ADR-14, unverified), so the deterministic text is what ships until it is verified. Follow-up actions are stored apart from findings (`finding_actions`) and never change a finding's status. See `plans/PART_A_DESIGN.md`.


## Metrics and observability (ADR-17)

Metrics are computed on request from PostgreSQL (`repositories/metrics.py` gathers counts and timestamps, `metrics/calculations.py` does the pure arithmetic, `metrics/collector.py` shapes them against the catalogue in `metrics/definitions.py`). Missing data is NOT_AVAILABLE, never zero; alerts over missing data are UNKNOWN. `GET /api/v1/metrics` serves them, the frontend page explains them, the PDF and XLSX carry a run-metrics section, and `GET /api/v1/metrics/prometheus` is an optional text endpoint that is off by default. Details: `docs/OBSERVABILITY_ARCHITECTURE.md`, `docs/METRICS_AND_EVALUATION.md`, `docs/METRIC_CATALOGUE.md`.

## Similarity and evaluation (ADR-18)

Vendor-name similarity (matching cascade stage 4) is scored by RapidFuzz and recorded with its algorithm and a confidence band; it only nominates a candidate for human review. `backend/app/evaluation/` measures the scorer on labelled pairs (precision, recall, F1, confusion matrix) and reports INSUFFICIENT_DATA instead of a rate when there is too little data. No model is trained; governance is in `docs/ML_GOVERNANCE.md`.
