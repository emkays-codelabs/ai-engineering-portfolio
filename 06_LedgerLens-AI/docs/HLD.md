# LedgerLens AI

## High-Level Design (HLD)

**Project:** LedgerLens AI — Autonomous Financial Intelligence & Audit Platform
**By:** Saffronyx.in — *Designing Intelligent Systems That Last.*
**Version:** 1.1 | **Status:** Living document (ADR-11, 07 December 2026; updated in the same change as the code) | **Date:** 06 December 2026
**Supersedes:** the v1.0 draft (removed from the repository; this is the only maintained copy). Canonical details: `LLD.md`. Technology: `Final_Tech_Stack.md`.

---

## 1. Architecture summary

A modular, CLI-driven application: a LangGraph workflow coordinates six logical agents over deterministic Python/SQL services and a PostgreSQL database. Agents interpret and coordinate; services perform extraction validation, arithmetic, matching and exception rules. The LLM layer (Euron EURI behind `LLMClient`) is optional and advisory.

Layers: CLI → audit-run service → LangGraph workflow (with PostgreSQL checkpointer) → agents and deterministic services → PostgreSQL / file storage → report service.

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

## 2. Canonical workflow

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

Core flow: intake → extraction → validation → database load → reconciliation → retry decision → tax analysis → anomaly analysis → audit review → report generation → completion.

Cycles: **cycle 1** (validation → repair → extraction) is bounded by `MAX_EXTRACTION_REPAIRS`; **cycle 2** (retry decision → investigation → reconciliation) is bounded by `MAX_RECONCILIATION_RETRIES` plus no-progress detection. High-risk findings and unrecoverable extraction failures route to `human_review_node`, which interrupts the graph; a recorded decision resumes it. The exact edge table is `LLD.md` §4.2.

## 3. Agent architecture (exactly six)

| Agent | Role | Nodes |
|---|---|---|
| NEXUS | Supervisor: routing, retry bounds, review gates | `intake_node`, `retry_decision_node`, `human_review_node`, `completion_node` |
| DOCUVISION | Document intelligence: extraction, validation, repair | `extraction_node`, `validation_node`, `repair_node` |
| RECONEX | Reconciliation: matching cascade, bounded investigation | `reconciliation_node`, `investigation_node` |
| SENTRIX | Duplicate, overpayment and anomaly detection | `anomaly_analysis_node` |
| TAXORA | Tax intelligence | `tax_analysis_node` |
| AUDITRA | Audit review: evidence completeness, narratives, review queue | `audit_review_node` |

`database_load_node` (persistence service) and `report_generation_node` (reporting service) belong to no agent; report generation is not a seventh agent. Agents call approved tools and never invent financial facts. The agent-to-technology matrix is in `Final_Tech_Stack.md` §4.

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

## 4. Components

| Component | Responsibility |
|---|---|
| Document adapters | PyMuPDF primary, pdfplumber fallback; EURI Vision only for scanned pages, when enabled |
| Validation service | Pydantic schemas, `Decimal` invariants, statement balance check |
| Reconciliation service | Normalization, categorization, matching cascade, bounded retry parameters |
| Exception service | Overpayment, duplicate, partial, unpaid, unmatched, amount, tax and suspicion rules; fingerprints |
| Persistence layer | SQLAlchemy 2 repositories over PostgreSQL; Alembic migrations; idempotent upserts |
| LLM layer | `LLMClient` interface; `EuriLLMClient` (after verification); `FakeLLMClient` |
| Report service | pandas for tables; ReportLab for PDF; openpyxl for the XLSX workbook; CSV export (ADR-15) |
| Workflow persistence | `langgraph-checkpoint-postgres` in the separate `langgraph` schema |

## 5. Data architecture

PostgreSQL holds business data, run and workflow history, findings and review decisions: 17 tables, with the ER diagram in `LLD.md` §10 and the DDL in its Appendix A. Relationships: vendor 1-to-many invoices; invoice 0..1 accounting entry in the seed (modeled 1-to-many); bank transaction and invoice linked through `reconciliation_matches` (invoice nullable for non-invoice items); an exception has 1-to-many `exception_sources` linking every involved transaction, invoice and entry. Provenance (source file, page, record key, hash) is kept on every source row. Idempotency: unique source keys, per-attempt reconciliation rows, exception fingerprints (`LLD.md` §10.2).

## 6. Integration and data flow

Input PDFs → normalized Pydantic records → validated → idempotent load and categorization → matching cascade → bounded retry if needed → tax and anomaly analysis → audit review → human interrupt if required → report artifacts and run result. LLM calls occur only on the optional paths marked in the workflow figure.

## 7. Technology direction

See `Final_Tech_Stack.md`. In short: Python 3.12.x, uv, LangGraph 1.x, LangChain 1.x, Pydantic 2, PyMuPDF/pdfplumber, PostgreSQL with SQLAlchemy 2, Alembic and psycopg 3, `Decimal` + `NUMERIC(18,2)`, pandas + ReportLab, Typer, pytest, Docker Compose, Euron EURI through the OpenAI SDK behind `LLMClient`.

## 8. Cross-cutting concerns

- **Human-in-the-loop:** interrupt before resolving exceptions or any consequential action; decisions append-only.
- **Security:** validate files; isolate uploads; secrets in environment; least privilege; minimal logging of document content.
- **Audit trail:** run id, node status, source references, tool outcomes, reviewer decision and timestamps.
- **Resilience:** bounded retries with changed inputs, error classification, checkpointing, resumable execution.
- **LLM safety:** document text is untrusted; embedded instructions are ignored; explanations are grounded in tool results; routing is never decided by an LLM.

## 9. Deployment view

Development: local `uv` environment, PostgreSQL via Docker Compose (`ledgerlens` and `ledgerlens_test` databases), local file storage. Future (not in MVP): containerized worker, authenticated API/UI, object storage.

## 10. Architecture decisions

Full records (context, decision, consequences) are in the root `adr/` folder; this table is the summary.

| ADR | Decision |
|---|---|
| ADR-01 | Deterministic financial computation is separated from LLM reasoning |
| ADR-02 | LangGraph owns workflow state, routing, checkpointing and interrupt/resume |
| ADR-03 | Six agents (one supervisor, five specialists); report generation is a service/node |
| ADR-04 | PostgreSQL is the only application database; `NUMERIC(18,2)` + `Decimal` |
| ADR-05 | The matching cascade and the bounded retry are separate mechanisms |
| ADR-06 | Non-invoice bank items are categories, not exceptions |
| ADR-07 | The EURI provider sits behind `LLMClient`; unverified capabilities are not integrated |
| ADR-08 | CLI-first MVP; FastAPI and any dashboard are deferred (**superseded by ADR-10**) |
| ADR-09 | Python 3.12.x with uv and a `.venv` |
| ADR-10 | Full-stack product: FastAPI API (Phase 11) and React frontend (Phase 12); CLI stays an optional utility |
| ADR-11 | BRD and PRD frozen; HLD, LLD, System Design and Final Tech Stack are living documents |
| ADR-12 | Exception fingerprints name the subject; open findings refresh, closed findings freeze |
| ADR-13 | Not-yet-loaded extraction output is kept in graph state (transient) |
| ADR-14 | EURI capabilities stay unverified; vision is refused and templates are used (chat adapter added by ADR-16) |
| ADR-16 | EURI chat adapter (explain, classify, rank) behind `LLMClient`; active only when enabled and keyed; output validated |
| ADR-18 | RapidFuzz similarity with provenance and band; evaluation harness; no model trained |
| ADR-17 | Metrics, alerts and observability computed from PostgreSQL; NOT_AVAILABLE instead of zero |

## Implementation status

Phases 00-13 are built (the oracle passes end to end): persistence, domain rules, DOCUVISION, RECONEX, SENTRIX, TAXORA, AUDITRA review and reports, and the NEXUS graph with interrupt and resume. The LLM layer exists with a refusing EURI adapter (ADR-14). The REST API (`/api/v1`, `docs/API_CONTRACT.md`) is built in Phase 11; the React frontend (Phase 12) reads it; end-to-end, security and Docker checks ran in Phase 13.

## 11. Open items

EURI API verification; calibration of numeric defaults. (T-26 is now a repository test and passed; the image tag is pinned to `postgres:17.12`.) Tracked in `Final_Tech_Stack.md` §5.5 and §8 and `LLD.md` §17.

---

**End of High-Level Design (HLD) — LedgerLens AI**
