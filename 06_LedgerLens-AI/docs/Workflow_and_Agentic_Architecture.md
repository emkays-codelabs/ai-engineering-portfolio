# LedgerLens AI — Complete System Workflow, Agentic AI & Functional Architecture

**Product:** LedgerLens AI  
**Product descriptor:** Autonomous Financial Intelligence & Audit Platform  
**Company attribution:** By Saffronyx.in  
**Company tagline:** Designing Intelligent Systems That Last.  
**Document version:** 2.0  
**Architecture reference:** LLD v1.1, HLD v1.1, System Design v1.1, Final Tech Stack v1.1, Frontend Design Specification and owner-provided Project Tree v1.1  
**Reference date in supplied project materials:** 06–07 December 2026  
**Document purpose:** Explain the complete product, business workflow, Agentic AI architecture, agents, LangGraph graph, financial rules, data model, API/frontend surface, reporting, controls, and proposed intelligence extensions in one readable Markdown document.

> **How to read the status labels**
>
> - **[EXISTS — PROJECT TREE]**: listed as present in the owner-provided Project Tree v1.1. This is a repository-status assertion, not an independent code inspection.
> - **[CANONICAL DESIGN]**: defined by the frozen LLD/PRD/HLD baseline.
> - **[PROPOSED ENHANCEMENT]**: an extension discussed for the next evolution; it must not be mistaken for an existing feature.
> - **[VERIFY]**: source documents conflict or the implementation status is not established. Inspect the repository, current ADRs and tests before changing it.


> **Status of this copy (12 Dec 2026).** Imported from the owner-supplied architecture document as the narrative companion to `System_Design.md`. Its design content (agents, 14-node graph, two bounded cycles, rules, oracle) matches `LLD.md`, which stays canonical. Its *implementation-status* statements reflect Project Tree v1.1 (6 Dec 2026) and are **superseded by the code**: the API (Phase 11), the React frontend (Phases 12-13), PDF and CSV reports, the resume claim and the extraction-failure review all exist now, and the suite has 299 backend and 122 frontend tests. Sections 20-22 (NLP, ML, XLSX, metrics) are proposals, not features; they need an ADR before work starts (ADR-11).


---

# 1. What LedgerLens AI does

LedgerLens AI helps finance teams and auditors examine financial records in a repeatable, traceable workflow.

It accepts:

1. Bank statement PDF files.
2. Vendor invoice PDF files.
3. Accounting entries already stored in PostgreSQL.

It then:

1. Registers and validates source documents.
2. Extracts transactions and invoice information.
3. checks extracted data and statement balances.
4. Stores validated records with source provenance.
5. Categorises bank transactions.
6. Reconciles vendor payments against invoices.
7. Detects overpayments, duplicate-payment candidates, partial payments, unpaid invoices, unmatched debits, tax differences and suspicious transactions.
8. Investigates ambiguous or unresolved cases.
9. Pauses for human review when required.
10. Resumes safely from a persisted checkpoint.
11. Produces evidence-backed audit reports and operational views.

## 1.1 The central design principle

> **Deterministic financial truth + Agentic AI orchestration + document/NLP understanding + optional ML signals + LLM interpretation + human accountability.**

These responsibilities are deliberately separated:

| Capability | Responsibility | Authority |
|---|---|---|
| Agentic AI / LangGraph | Coordinates the workflow, specialised agents, tools, state, retries and review interrupts | Controls workflow execution within the approved graph |
| Deterministic Python / SQL | Validates, matches, calculates and classifies financial outcomes | Authoritative for financial results |
| NLP / document intelligence | Extracts and normalises text and entities from financial documents | Produces candidate structured data subject to validation |
| Machine Learning | May identify patterns and prioritise investigation | Advisory signal only; not proof or financial truth |
| LLM | Explains evidence, summarises findings and suggests follow-up | Advisory only |
| Human reviewer | Accepts/rejects candidates, corrects extraction, requests evidence, resolves or dismisses findings | Final authority for review decisions |

**Agentic AI is not a seventh agent.** It is the controlled orchestration architecture: NEXUS + LangGraph + the five specialist agents + approved tools + persisted state + conditional routing + checkpointed human review.

---

# 2. Product boundaries and users

## 2.1 Primary users

| User | Main responsibility |
|---|---|
| Finance operator / accountant | Supplies financial records and investigates discrepancies |
| Auditor / reviewer | Reviews evidence and records decisions |
| Audit manager | Oversees findings, review progress and management actions |
| System administrator | Manages configuration and runtime operation |
| Product / project owner | Approves scope, architecture and changes |

## 2.2 In-scope financial capabilities

- PDF bank statement and invoice intake.
- PDF text/table extraction and conditional scanned-page understanding.
- Field validation and statement balance validation.
- PostgreSQL persistence and idempotent ingestion.
- Vendor and transaction categorisation.
- Deterministic transaction-to-invoice matching.
- Partial payment and overpayment calculations.
- Duplicate-payment candidate detection.
- Unmatched debit and unpaid invoice detection.
- Tax comparison between invoice and accounting records.
- Suspicious transaction rules.
- Evidence provenance and match rationale.
- LangGraph orchestration, bounded retries, checkpointing and interrupt/resume.
- Human review and append-only decision history.
- CSV and PDF report generation.
- CLI workflow.

## 2.3 Explicit non-goals in the frozen MVP baseline

- Initiating payments or refunds.
- Automatic ledger changes or journal posting.
- Tax filing.
- Replacing auditors or issuing legal audit opinions.
- Live bank connectivity.
- Treating duplicate candidates as confirmed fraud.
- Autonomous financial approval.
- RAG, embeddings, vector databases or semantic retrieval.
- Treating synthetic data as real financial evidence.

The owner-provided Project Tree also reports a FastAPI package and React frontend as present in Phases 11–12. This is addressed in Section 14 because it differs from the older frozen CLI-first scope documents.

---

# 3. Complete product workflow

The following is the end-to-end business view. It shows how a user request moves through the product and where the agentic workflow operates.

```mermaid
flowchart TD
    U(["Finance user / auditor"]):::actor
    U --> UI["CLI / FastAPI API / React frontend"]:::interface
    UI --> RUN["Create or retrieve audit run"]:::orchestrator
    RUN --> NEXUS["NEXUS — LangGraph supervisor"]:::agent

    SRC["Source records"]:::source
    BANK["Bank statement PDF"]:::source
    INV["Vendor invoice PDF"]:::source
    ACC[("Accounting entries in PostgreSQL")]:::database
    BANK --> SRC
    INV --> SRC
    ACC --> SRC
    SRC --> NEXUS

    NEXUS --> DOC["DOCUVISION — extract and validate"]:::agent
    DOC --> NLP["Document / NLP understanding"]:::intelligence
    NLP --> VALID{"Validated records?"}:::decision
    VALID -->|"No: repairable and budget remains"| REPAIR["Bounded extraction repair"]:::retry
    REPAIR --> DOC
    VALID -->|"No: exhausted / unrepairable"| HUMAN["Human correction or abort"]:::human
    VALID -->|"Yes"| LOAD["Idempotent database load"]:::service

    LOAD --> RECON["RECONEX — deterministic reconciliation"]:::agent
    RECON --> RETRY{"Unresolved candidates and progress?"}:::decision
    RETRY -->|"Yes, retry budget remains"| INVEST["Investigation and changed parameters"]:::retry
    INVEST --> RECON
    RETRY -->|"Resolved / no progress / exhausted"| ANALYSIS["Tax + anomaly + audit analysis"]:::service

    ANALYSIS --> TAX["TAXORA"]:::agent
    ANALYSIS --> SENTRIX["SENTRIX"]:::agent
    TAX --> AUDITRA["AUDITRA — evidence review"]:::agent
    SENTRIX --> AUDITRA
    AUDITRA --> INTERPRET["Optional LLM explanation and recommendations"]:::intelligence
    INTERPRET --> GATE{"Human review required?"}:::decision
    GATE -->|"Yes"| HUMAN2["Checkpointed human review"]:::human
    GATE -->|"No"| REPORT["Report generation service"]:::service
    HUMAN2 -->|"Decision recorded; resume"| REPORT
    HUMAN2 -->|"Request more evidence"| INVEST
    HUMAN2 -->|"Abort"| FAILED["Controlled failed run"]:::error

    REPORT --> PDF["PDF audit report"]:::output
    REPORT --> CSV["CSV export"]:::output
    REPORT --> XLSX["XLSX workbook — proposed enhancement"]:::proposed
    REPORT --> DASH["Dashboard / API views"]:::interface
    PDF --> DONE(["Completed / completed with open items"]):::success
    CSV --> DONE
    XLSX --> DONE
    DASH --> DONE

    classDef actor fill:#0B1F3A,color:#FFFFFF,stroke:#0B1F3A,stroke-width:2px;
    classDef interface fill:#E0F2FE,color:#0C4A6E,stroke:#0284C7,stroke-width:1.5px;
    classDef orchestrator fill:#123B63,color:#FFFFFF,stroke:#0B1F3A,stroke-width:2px;
    classDef agent fill:#DBEAFE,color:#123B63,stroke:#2563EB,stroke-width:1.5px;
    classDef source fill:#F1F5F9,color:#334155,stroke:#64748B,stroke-width:1.5px;
    classDef database fill:#EDE9FE,color:#4C1D95,stroke:#7C3AED,stroke-width:1.5px;
    classDef service fill:#CCFBF1,color:#134E4A,stroke:#0F766E,stroke-width:1.5px;
    classDef intelligence fill:#FEF3C7,color:#78350F,stroke:#D97706,stroke-width:1.5px;
    classDef decision fill:#FFF7ED,color:#9A3412,stroke:#EA580C,stroke-width:2px;
    classDef retry fill:#FFEDD5,color:#9A3412,stroke:#C2410C,stroke-width:1.5px;
    classDef human fill:#FCE7F3,color:#831843,stroke:#DB2777,stroke-width:2px;
    classDef output fill:#DCFCE7,color:#14532D,stroke:#16A34A,stroke-width:1.5px;
    classDef proposed fill:#F3E8FF,color:#6B21A8,stroke:#9333EA,stroke-dasharray:5 4;
    classDef success fill:#15803D,color:#FFFFFF,stroke:#166534,stroke-width:2px;
    classDef error fill:#FEE2E2,color:#991B1B,stroke:#DC2626,stroke-width:1.5px;
```

## 3.1 The workflow in plain language

| Step | What happens | Main component |
|---|---|---|
| 1 | User starts an audit run and supplies source PDFs and period | CLI / API / UI entry point |
| 2 | A run ID and workflow thread are established | Audit-run service / NEXUS |
| 3 | Source documents are registered, hashed and extracted | DOCUVISION |
| 4 | Extracted records are validated against required fields and arithmetic rules | Pydantic + Decimal |
| 5 | Failed extraction follows a bounded repair path or human correction | DOCUVISION / LangGraph |
| 6 | Valid records are loaded idempotently | Database loader / PostgreSQL |
| 7 | Transactions are categorised and reconciled against invoices | RECONEX |
| 8 | Unresolved cases may enter a separate bounded retry/investigation cycle | NEXUS / RECONEX |
| 9 | Tax and anomaly analysis run on the latest reconciliation attempt | TAXORA / SENTRIX |
| 10 | Evidence completeness and review routing are evaluated | AUDITRA |
| 11 | Required human review interrupts the workflow and checkpoints state | NEXUS / LangGraph |
| 12 | Reviewer decision is appended and workflow resumes | Review service / LangGraph |
| 13 | PDF/CSV reports are generated; XLSX is a proposed reporting extension | Reporting service |
| 14 | Run reaches a terminal status | NEXUS |

---

# 4. Agentic AI architecture — the control centre

## 4.1 What makes LedgerLens AI agentic?

LedgerLens AI uses a **bounded, graph-orchestrated multi-agent architecture**.

It is agentic because specialised agents perform different tasks, call approved tools, read and update workflow state, and pass results into a supervisor-controlled graph. The graph evaluates explicit conditions and chooses the next step. It supports bounded recovery, persistent checkpoints and human interrupts.

It is deliberately **not** an unrestricted autonomous agent that can invent its own workflow, take arbitrary actions or modify financial records.

### Agentic capabilities

1. **Orchestration:** NEXUS supervises the workflow.
2. **Specialisation:** five domain agents own defined responsibilities.
3. **Tool use:** agents call typed, approved tools.
4. **Statefulness:** LangGraph state carries run identifiers, counters, hashes and statuses.
5. **Conditional routing:** deterministic edge functions select the next node.
6. **Bounded retry:** extraction and reconciliation have separate retry controls.
7. **Memory across restart:** PostgreSQL checkpointing allows the graph to resume with the same thread ID.
8. **Human-in-the-loop:** workflow pauses for reviewer decisions and resumes after they are persisted.
9. **Auditability:** node events, tool outcomes, evidence and reviewer decisions are recorded.

## 4.2 Agentic architecture diagram

```mermaid
flowchart TB
    USER["User request / audit run"]:::actor

    subgraph CONTROL["AGENTIC CONTROL PLANE"]
      NEXUS["NEXUS — Supervisor Agent"]:::supervisor
      STATE[("LangGraph State<br/>run_id · counters · hashes · statuses")]:::state
      ROUTER{"Deterministic conditional<br/>edge functions"}:::decision
      CHECKPOINT[("PostgreSQL Checkpointer<br/>thread_id = run_id")]:::database
      NEXUS <--> STATE
      NEXUS --> ROUTER
      STATE <--> CHECKPOINT
      ROUTER --> NEXUS
    end

    subgraph SPECIALISTS["SPECIALIST AGENTS"]
      DOC["DOCUVISION<br/>Document intelligence"]:::agent
      REC["RECONEX<br/>Reconciliation"]:::agent
      SEN["SENTRIX<br/>Anomaly / suspicious activity"]:::agent
      TAX["TAXORA<br/>Tax intelligence"]:::agent
      AUD["AUDITRA<br/>Audit review"]:::agent
    end

    subgraph TOOLS["APPROVED TOOL AND SERVICE LAYER"]
      EXTRACT["PDF extraction tools"]:::service
      VALIDATE["Validation and repair"]:::service
      MATCH["Matching and investigation tools"]:::service
      DUP["Duplicate / suspicion tools"]:::service
      TAXTOOL["Tax calculation tool"]:::service
      PERSIST["Repositories and persistence"]:::service
      REPORT["Reporting service"]:::service
    end

    DB[("PostgreSQL business data<br/>17 application tables")]:::database
    HUMAN["Human review interrupt<br/>APPROVE · REJECT · CORRECT<br/>REQUEST_MORE_EVIDENCE · ABORT"]:::human
    LLM["Optional LLMClient<br/>EURI / Fake"]:::llm

    USER --> NEXUS
    ROUTER --> DOC
    ROUTER --> REC
    ROUTER --> SEN
    ROUTER --> TAX
    ROUTER --> AUD

    DOC --> EXTRACT
    DOC --> VALIDATE
    REC --> MATCH
    SEN --> DUP
    TAX --> TAXTOOL
    AUD --> PERSIST

    EXTRACT --> PERSIST
    VALIDATE --> PERSIST
    MATCH --> PERSIST
    DUP --> PERSIST
    TAXTOOL --> PERSIST
    PERSIST <--> DB

    DOC -. "optional repair assistance" .-> LLM
    REC -. "optional candidate ranking" .-> LLM
    SEN -. "optional explanation" .-> LLM
    TAX -. "optional variance narrative" .-> LLM
    AUD -. "audit narrative / follow-up" .-> LLM
    LLM -. "typed, validated advisory output" .-> AUD

    AUD --> HUMAN
    HUMAN -->|"record decision and resume"| NEXUS
    AUD --> REPORT
    REPORT --> DB

    classDef actor fill:#0B1F3A,color:#FFFFFF,stroke:#0B1F3A,stroke-width:2px;
    classDef supervisor fill:#123B63,color:#FFFFFF,stroke:#0B1F3A,stroke-width:2px;
    classDef agent fill:#DBEAFE,color:#123B63,stroke:#2563EB,stroke-width:1.5px;
    classDef service fill:#CCFBF1,color:#134E4A,stroke:#0F766E,stroke-width:1.5px;
    classDef state fill:#EDE9FE,color:#4C1D95,stroke:#7C3AED,stroke-width:1.5px;
    classDef database fill:#F1F5F9,color:#334155,stroke:#64748B,stroke-width:1.5px;
    classDef decision fill:#FFF7ED,color:#9A3412,stroke:#EA580C,stroke-width:2px;
    classDef human fill:#FCE7F3,color:#831843,stroke:#DB2777,stroke-width:2px;
    classDef llm fill:#FEF3C7,color:#78350F,stroke:#D97706,stroke-dasharray:5 4;
```

## 4.3 The six agents

There are exactly six logical agents in the canonical design. Report generation is a service/node, not a seventh agent.

| Agent | Role | Owned LangGraph nodes | Main responsibilities |
|---|---|---|---|
| **NEXUS** | Supervisor / orchestrator | `intake_node`, `retry_decision_node`, `human_review_node`, `completion_node`, conditional-edge functions | Run coordination, state, routing, retry limits, review gates, completion |
| **DOCUVISION** | Document intelligence | `extraction_node`, `validation_node`, `repair_node` | Read PDFs, parse records, validate fields, repair extraction failures |
| **RECONEX** | Reconciliation | `reconciliation_node`, `investigation_node` | Categorisation-aware matching, explain matches, investigate unresolved candidates |
| **SENTRIX** | Fraud and anomaly analysis | `anomaly_analysis_node` | Duplicate candidates, overpayments, suspicion flags and anomaly findings |
| **TAXORA** | Tax intelligence | `tax_analysis_node` | Compare invoice GST components and accounting tax values |
| **AUDITRA** | Audit review | `audit_review_node` | Evidence completeness, audit findings, review queue, narrative and follow-up |

**Important:** Agent names describe responsibilities. The actual financial work is performed by deterministic Python/SQL services and approved tools. LLM use is optional and advisory.

## 4.4 Agent-to-technology allocation

| Agent | Deterministic technology | Optional LLM use |
|---|---|---|
| NEXUS | LangGraph, PostgreSQL checkpointer, SQLAlchemy | Failure/status summaries; never routing |
| DOCUVISION | PyMuPDF, pdfplumber, Pydantic, Decimal | Vision-assisted extraction repair when enabled |
| RECONEX | SQL and Python matching; name/reference normalisation | Candidate ranking during investigation |
| SENTRIX | Python rules and SQL | Explain why a finding merits investigation |
| TAXORA | Decimal arithmetic and SQL | Natural-language explanation of computed variance |
| AUDITRA | Python evidence-completeness checks | Audit narrative and recommended follow-up |

---

# 5. Canonical LangGraph workflow — all 14 nodes

The LLD defines exactly fourteen workflow nodes. Preserve their names and responsibilities unless an approved ADR changes the canonical design.

```mermaid
flowchart TD
    START((START)):::start
    N1["01 · intake_node<br/>NEXUS"]:::orchestrator
    N2["02 · extraction_node<br/>DOCUVISION"]:::document
    N3["03 · validation_node<br/>DOCUVISION"]:::document
    N4["04 · repair_node<br/>DOCUVISION"]:::optional
    N5["05 · database_load_node<br/>Persistence service"]:::data
    N6["06 · reconciliation_node<br/>RECONEX"]:::reconcile
    N7["07 · retry_decision_node<br/>NEXUS"]:::orchestrator
    N8["08 · investigation_node<br/>RECONEX"]:::reconcile
    N9["09 · tax_analysis_node<br/>TAXORA"]:::analysis
    N10["10 · anomaly_analysis_node<br/>SENTRIX"]:::analysis
    N11["11 · audit_review_node<br/>AUDITRA"]:::analysis
    N12["12 · human_review_node<br/>NEXUS / human interrupt"]:::human
    N13["13 · report_generation_node<br/>Reporting service"]:::report
    N14["14 · completion_node<br/>NEXUS"]:::orchestrator
    END((END)):::start

    START --> N1 --> N2 --> N3
    N3 -->|"Valid"| N5
    N3 -->|"Invalid, repairable, budget and progress remain"| N4
    N4 -->|"Changed extraction strategy"| N2
    N3 -->|"Unrepairable / exhausted / no progress"| N12

    N5 --> N6 --> N7
    N7 -->|"Unresolved + retry budget + changed result hash"| N8
    N8 -->|"Apply changed parameters; rerun full cascade"| N6
    N7 -->|"Resolved / exhausted / no progress"| N9
    N9 --> N10 --> N11

    N11 -->|"HIGH severity or pending candidate"| N12
    N11 -->|"No review gate"| N13
    N12 -->|"All items decided"| N13
    N12 -->|"CORRECT extraction failure"| N3
    N12 -->|"REQUEST_MORE_EVIDENCE, bounded"| N8
    N12 -->|"ABORT"| N14

    N13 --> N14 --> END

    classDef start fill:#15803D,color:#FFFFFF,stroke:#166534,stroke-width:2px;
    classDef orchestrator fill:#123B63,color:#FFFFFF,stroke:#0B1F3A,stroke-width:2px;
    classDef document fill:#DBEAFE,color:#123B63,stroke:#2563EB,stroke-width:1.5px;
    classDef optional fill:#FEF3C7,color:#78350F,stroke:#D97706,stroke-dasharray:5 4;
    classDef data fill:#EDE9FE,color:#4C1D95,stroke:#7C3AED,stroke-width:1.5px;
    classDef reconcile fill:#CCFBF1,color:#134E4A,stroke:#0F766E,stroke-width:1.5px;
    classDef analysis fill:#F3E8FF,color:#6B21A8,stroke:#9333EA,stroke-width:1.5px;
    classDef human fill:#FCE7F3,color:#831843,stroke:#DB2777,stroke-width:2px;
    classDef report fill:#DCFCE7,color:#14532D,stroke:#16A34A,stroke-width:1.5px;
```

## 5.1 Node-by-node explanation

| # | Node | What it does | Output / next step |
|---:|---|---|---|
| 1 | `intake_node` | Establishes run context, period, files, identifiers and initial status | Extraction |
| 2 | `extraction_node` | Extracts bank statement and invoice data using the configured PDF strategy | Candidate structured records |
| 3 | `validation_node` | Validates required fields, data types, amounts, tax totals and statement balance | Load, repair or human review |
| 4 | `repair_node` | Attempts bounded repair using a changed extraction strategy | Re-extraction |
| 5 | `database_load_node` | Validates persistence inputs, inserts records idempotently and categorises transactions | Reconciliation |
| 6 | `reconciliation_node` | Runs one deterministic matching cascade over vendor-payment debits | Match rows and rationale |
| 7 | `retry_decision_node` | Evaluates unresolved set, retry count, result hash and progress | Investigate/retry or continue |
| 8 | `investigation_node` | Applies changed retry parameters and may rank candidates; never confirms fuzzy matches | Full reconciliation pass |
| 9 | `tax_analysis_node` | Computes invoice-versus-booked tax differences | Tax findings |
| 10 | `anomaly_analysis_node` | Runs duplicate, overpayment and suspicious-transaction analysis | Anomaly findings |
| 11 | `audit_review_node` | Checks evidence completeness, builds review items and determines whether review is required | Human gate or reporting |
| 12 | `human_review_node` | Persists review items, interrupts graph and later resumes from checkpoint | Decision-driven continuation |
| 13 | `report_generation_node` | Generates report artifacts from persisted results | Report references |
| 14 | `completion_node` | Sets terminal run status and records completion/failure | End |

## 5.2 Two separate bounded cycles

Do not confuse the extraction repair cycle with the reconciliation retry cycle.

### Cycle 1 — Extraction repair

```mermaid
flowchart LR
    PDF["PDF page / document"]:::source
    PYM["Attempt 0<br/>PyMuPDF embedded text"]:::step
    PL["Attempt 1<br/>pdfplumber tables / text"]:::step
    VIS["Attempt 2<br/>EURI Vision, only if enabled"]:::optional
    VAL{"Pydantic + Decimal<br/>validation passes?"}:::decision
    HUMAN["Human correction or abort"]:::human
    NEXT["Continue to database load"]:::success

    PDF --> PYM --> VAL
    VAL -->|"No; repair budget remains"| PL --> VAL
    VAL -->|"Still invalid; Vision enabled and needed"| VIS --> VAL
    VAL -->|"Pass"| NEXT
    VAL -->|"Unrepairable / attempts exhausted / no progress"| HUMAN

    classDef source fill:#F1F5F9,color:#334155,stroke:#64748B;
    classDef step fill:#DBEAFE,color:#123B63,stroke:#2563EB;
    classDef optional fill:#FEF3C7,color:#78350F,stroke:#D97706,stroke-dasharray:5 4;
    classDef decision fill:#FFF7ED,color:#9A3412,stroke:#EA580C,stroke-width:2px;
    classDef human fill:#FCE7F3,color:#831843,stroke:#DB2777,stroke-width:2px;
    classDef success fill:#DCFCE7,color:#14532D,stroke:#16A34A;
```

- Attempt 0: PyMuPDF embedded-text extraction.
- Attempt 1: pdfplumber table/text fallback when a record fails or fields are missing.
- Attempt 2: EURI Vision on a page image only when `EURI_VISION_ENABLED` is true and the page is scanned or text is inadequate.
- Maximum extraction repairs: 2.
- Each repair records strategy, reason and outcome.
- If validation still fails, the workflow routes to human correction or abort.

### Cycle 2 — Reconciliation retry

```mermaid
flowchart TD
    A0["Attempt 0<br/>Initial matching cascade"]:::step
    U{"Unresolved set U empty?"}:::decision
    HASH{"Retry budget remains<br/>AND result hash changed?"}:::decision
    I1["Attempt 1<br/>Date window 10 days"]:::retry
    I2["Attempt 2<br/>Date window 15 days<br/>Fuzzy threshold 0.80"]:::retry
    R["Re-run the full matching cascade"]:::step
    DONE["Resolved"]:::success
    ESC["NO_PROGRESS / EXHAUSTED<br/>Carry findings forward"]:::human

    A0 --> U
    U -->|"Yes"| DONE
    U -->|"No"| HASH
    HASH -->|"Yes"| I1 --> R --> U
    R -->|"Further retry if eligible"| I2
    HASH -->|"No"| ESC

    classDef step fill:#DBEAFE,color:#123B63,stroke:#2563EB;
    classDef retry fill:#FFEDD5,color:#9A3412,stroke:#C2410C;
    classDef decision fill:#FFF7ED,color:#9A3412,stroke:#EA580C,stroke-width:2px;
    classDef success fill:#DCFCE7,color:#14532D,stroke:#16A34A;
    classDef human fill:#FCE7F3,color:#831843,stroke:#DB2777,stroke-width:2px;
```

The retry is a new reconciliation execution with changed parameters. It is not another matching stage.

- Attempt 0: initial cascade.
- Attempt 1: widen `DATE_WINDOW_DAYS` from 5 to 10.
- Attempt 2: widen to 15 days and lower `FUZZY_MIN_SIMILARITY` to 0.80; optional LLM candidate ranking may be used if enabled.
- Direction and vendor guards never relax.
- A candidate discovered only by a widened retry remains `FUZZY_CANDIDATE` and requires human acceptance.
- `result_hash` is based on the sorted unresolved `(transaction_id, match_type, invoice_id)` set.
- Exit when resolved, retry budget exhausted or no progress is detected.
- Downstream analysis reads only the latest reconciliation attempt; earlier attempts are retained as history and must not be summed.

## 5.3 Human interrupt and resume

```mermaid
sequenceDiagram
    autonumber
    actor Reviewer
    participant CLI as CLI / API
    participant Graph as LangGraph
    participant PG as PostgreSQL

    CLI->>Graph: Start run (thread_id = run_id)
    Graph->>PG: Persist findings and review items
    Graph->>PG: Save checkpoint and WAITING_FOR_REVIEW
    Graph-->>CLI: Interrupt with pending review payload
    Note over CLI,Graph: The original process can exit safely
    Reviewer->>CLI: Submit decision, identity and comment
    CLI->>PG: Append review_decisions
    CLI->>Graph: Resume in a new process, same thread_id
    Graph->>PG: Load checkpoint and decision records
    Graph->>PG: Perform idempotent continuation
    Graph->>PG: Generate report artifacts and final status
    Graph-->>CLI: COMPLETED or COMPLETED_WITH_OPEN_ITEMS
```

- `thread_id = str(run_id)`.
- Review items and `WAITING_FOR_REVIEW` are written before `interrupt()`.
- The graph is resumed in a new process using the same thread ID.
- Nodes that write to PostgreSQL must be idempotent so replay after interruption or crash does not duplicate rows.
- `review_decisions` and `exception_history` are append-only.

---

# 6. Document intake, extraction and validation

## 6.1 Inputs

| Input | Required content |
|---|---|
| Bank statement PDF | Transaction rows, date, mode, payee, reference, direction, amount, bank reference, opening balance and closing balance |
| Vendor invoice PDF bundle | Invoice number, vendor, invoice date, taxable value, CGST, SGST, total and available line items |
| Accounting entries | Booked tax and total values, invoice/vendor references and accounting entry identifiers |

## 6.2 Extraction strategy

| Attempt | Technology | When used |
|---|---|---|
| 0 | PyMuPDF | Always; embedded text |
| 1 | pdfplumber | When extraction failed or fields/tables are missing |
| 2 | EURI Vision | Only when enabled and scanned/poor-quality pages require visual extraction |

The current stack names PyMuPDF as primary and pdfplumber as fallback. EURI Vision is conditional and disabled by default pending provider verification.

## 6.3 Extracted fields

**Bank transaction fields**

- Transaction ID.
- Transaction date.
- Transaction mode.
- Payee.
- Invoice/reference number.
- Direction (`DR` or `CR`).
- Amount.
- Bank reference.
- Source file and page.
- Source record key.

**Statement header fields**

- Account reference.
- Statement period.
- Opening balance.
- Closing balance.

**Invoice fields**

- Invoice number.
- Vendor.
- Invoice date.
- Taxable value.
- CGST.
- SGST.
- Total amount.
- Available line items.
- Source file, page and source record key.

## 6.4 Validation rules

- Required fields must be present.
- Amounts must be non-negative.
- Direction must be `DR` or `CR`.
- Dates must parse.
- Invoice arithmetic must satisfy:

  `taxable_value + cgst + sgst = total_amount`

  within `TAX_TOLERANCE_INR`.

- Bank statement integrity must satisfy:

  `opening_balance + Σ credits − Σ debits = closing_balance`

- Every extracted record retains source filename, page number and `source_record_key`.
- LLM-produced extraction candidates must pass the same Pydantic and Decimal validation plus source-evidence verification.
- Invalid model output raises `LLM_RESPONSE_INVALID`; it is not silently accepted.

## 6.5 Supplied statement balance example

`₹500,000.00 + ₹59,000.00 − ₹537,790.00 = ₹21,210.00`

The supplied statement prints the rupee sign as a square glyph in the source PDF; the parser must handle that representation.

---

# 7. Transaction categorisation and deterministic reconciliation

## 7.1 Transaction categories

Categorisation occurs before matching, in `database_load_node`.

| Rule order | Condition | Category |
|---:|---|---|
| 1 | Direction is `CR` | `CUSTOMER_RECEIPT` |
| 2 | Mode is `BANK CHG`, reference starts `CHG-`, or description contains `BANK SERVICE CHARGE` | `BANK_CHARGE` |
| 3 | Description contains `GST PAYMENT` or reference starts `GST-` | `GST_STATUTORY_PAYMENT` |
| 4 | Direction is `DR` and normalised payee equals a normalised vendor name | `VENDOR_PAYMENT` |
| 5 | Otherwise | `OTHER` |

Non-vendor transactions receive a `NON_INVOICE` match row with a null invoice ID and skip the invoice-matching cascade. They are not manufactured into invoices and do not create exceptions merely because they are non-invoice items.

An `OTHER` debit can raise `UNKNOWN_VENDOR_OR_REFERENCE`.

## 7.2 Deterministic normalisation

**Vendor name normalisation**

1. Unicode NFKC.
2. Uppercase.
3. Replace characters outside `A–Z0–9` with spaces.
4. Collapse whitespace.
5. Trim.

Examples:

- `PAPER & PENS CO` → `PAPER PENS CO`
- ` acme  office-systems ` → `ACME OFFICE SYSTEMS`

**Reference normalisation**

- Uppercase and trim.
- For fuzzy comparison only, remove non-alphanumeric characters (`INV-101` → `INV101`).

## 7.3 Matching types

| Match type | Meaning |
|---|---|
| `EXACT_REF_AMOUNT` | Invoice reference, vendor and remaining amount match within tolerance |
| `PARTIAL_REF` | Invoice reference and vendor match; payment is below the remaining invoice balance |
| `REF_SURPLUS` | Reference points to an invoice already fully covered; surplus feeds overpayment/duplicate analysis |
| `VENDOR_AMOUNT_WINDOW` | No usable reference; vendor, amount and date window match |
| `FUZZY_CANDIDATE` | Similar reference/vendor or ambiguous candidate; human acceptance required |
| `NON_INVOICE` | Customer receipt, GST/statutory payment or bank charge; no invoice match |
| `UNMATCHED` | No valid match after the cascade/retry |

## 7.4 Matching cascade

```mermaid
flowchart TD
    TX["Bank transaction"]:::source --> CAT{"Transaction category"}:::decision
    CAT -->|"Customer receipt / GST / bank charge"| NI["NON_INVOICE<br/>No exception by itself"]:::neutral
    CAT -->|"OTHER debit"| UV["UNKNOWN_VENDOR_OR_REFERENCE"]:::risk
    CAT -->|"VENDOR_PAYMENT"| GUARD{"Debit direction and<br/>vendor consistent?"}:::decision

    GUARD -->|"No"| NO["Do not match"]:::risk
    GUARD -->|"Yes"| REF{"Invoice reference matches?"}:::decision
    REF -->|"Yes; invoice already fully covered"| SUR["REF_SURPLUS"]:::risk
    REF -->|"Yes; amount = remaining balance"| EXACT["EXACT_REF_AMOUNT"]:::success
    REF -->|"Yes; amount < remaining balance"| PART["PARTIAL_REF"]:::info
    REF -->|"No usable reference"| VENDOR{"Vendor + amount + date window?"}:::decision
    VENDOR -->|"Yes"| WINDOW["VENDOR_AMOUNT_WINDOW<br/>Review pending"]:::info
    VENDOR -->|"No"| FUZZY{"Fuzzy candidate meets<br/>threshold?"}:::decision
    FUZZY -->|"Yes"| CAND["FUZZY_CANDIDATE<br/>Human acceptance required"]:::warning
    FUZZY -->|"No"| UNMATCHED["UNMATCHED<br/>UNMATCHED_BANK_DEBIT"]:::risk

    classDef source fill:#F1F5F9,color:#334155,stroke:#64748B;
    classDef decision fill:#FFF7ED,color:#9A3412,stroke:#EA580C,stroke-width:2px;
    classDef success fill:#DCFCE7,color:#14532D,stroke:#16A34A;
    classDef info fill:#DBEAFE,color:#123B63,stroke:#2563EB;
    classDef neutral fill:#E2E8F0,color:#334155,stroke:#64748B;
    classDef warning fill:#FEF3C7,color:#78350F,stroke:#D97706;
    classDef risk fill:#FEE2E2,color:#991B1B,stroke:#DC2626;
```

## 7.5 Matching cascade stages

| Stage | Condition | Match type | Confidence |
|---|---|---|---:|
| 1 | Reference = invoice; vendor consistent; amount equals remaining balance within tolerance | `EXACT_REF_AMOUNT` | 1.00 |
| 1b | Reference = invoice already fully covered by earlier payments | `REF_SURPLUS` | 0.90 |
| 2 | Reference = invoice; vendor consistent; payment below remaining balance | `PARTIAL_REF` | 0.95 |
| 3 | No usable reference; vendor and equal amount within configured date window | `VENDOR_AMOUNT_WINDOW` | 0.80 |
| 4 | Reference differs by one edit, or vendor similarity reaches threshold with one candidate, or reference matches but vendor differs | `FUZZY_CANDIDATE` | ≤ 0.70 |
| 5 | No preceding condition matches | `UNMATCHED` | 1.00 certainty of no match |

**Guards at every stage**

- Direction must be `DR`.
- Category must be `VENDOR_PAYMENT`.
- For stages 1–3, normalised payee must equal invoice vendor.
- Amount alone never matches.
- A customer receipt must never be matched to a vendor invoice.
- An unrelated invoice with the same amount must not be matched.

A payment above the remaining balance that is not a repeat is recorded as a pending `FUZZY_CANDIDATE` and raises `AMOUNT_MISMATCH`; it does not also raise `AMBIGUOUS_MATCH_CANDIDATE` unless it arose from the fuzzy stage.

---

# 8. Exception and anomaly intelligence

## 8.1 Canonical exception types

| Exception | Detection rule | Default severity |
|---|---|---|
| `OVERPAYMENT` | Matched amount for an invoice exceeds its total by more than tolerance; finding amount is surplus | HIGH |
| `DUPLICATE_PAYMENT_CANDIDATE` | Same reference, vendor and amount, assessed with date and reversal context | HIGH / MEDIUM / LOW |
| `PARTIAL_PAYMENT` | Matched amount is above zero but below invoice total | MEDIUM |
| `UNMATCHED_BANK_DEBIT` | Vendor debit remains unmatched after retry | HIGH |
| `UNPAID_INVOICE` | No payment match in the period | MEDIUM |
| `AMOUNT_MISMATCH` | Reference-matched payment differs beyond tolerance and is not a repeat | MEDIUM |
| `TAX_MISMATCH` | Invoice tax and booked tax differ beyond tolerance | MEDIUM |
| `UNKNOWN_VENDOR_OR_REFERENCE` | Debit classified as `OTHER` | HIGH |
| `SUSPICIOUS_TRANSACTION` | Suspicion flags exist and no other exception covers the transaction | By rule |
| `AMBIGUOUS_MATCH_CANDIDATE` | A fuzzy candidate awaits review | MEDIUM |

Each exception stores type, severity, source identifiers, amount, explanation, status, evidence and fingerprint.

## 8.2 Suspicion flags

The `flag_suspicious_transaction` tool can return:

- `MISSING_REFERENCE`
- `VENDOR_WITHOUT_INVOICES`
- `AMOUNT_EQUALS_UNRELATED_INVOICE`
- `REPEATED_PAYMENT`
- `UNUSUAL_AMOUNT`
- `UNKNOWN_VENDOR`

## 8.3 Duplicate-payment candidate scoring

Candidate group: two or more vendor-payment debits with the same invoice reference, vendor and amount within the configured lookback period.

| Signal | Score effect from starting 0.50 |
|---|---:|
| Same amount | +0.20 |
| Days apart within close threshold | +0.20 |
| Same payment mode | +0.10 |
| Reversal or matching credit found | −0.40 and LOW severity |

- HIGH when payment dates are within the close threshold.
- MEDIUM within the lookback window.
- LOW when a reversal/credit is found.
- Store all signals and evidence.
- Tag later payment as `SURPLUS`, earlier as `ORIGINAL`.
- The score and severity thresholds are initial defaults and uncalibrated.
- A duplicate candidate is never described as confirmed fraud.

## 8.4 Tax analysis

For every invoice with an accounting entry:

- `invoice_tax = cgst + sgst`
- `variance = invoice_tax − booked_tax`
- Compare invoice total to booked total as well.
- Use Decimal arithmetic.
- Raise `TAX_MISMATCH` only when absolute variance exceeds `TAX_TOLERANCE_INR`.
- Store invoice ID, accounting entry ID, both tax values and signed difference.
- The LLM may explain the computed variance but never creates the numeric result.

## 8.5 Exception lifecycle

```mermaid
stateDiagram-v2
    [*] --> OPEN: detected / fingerprint upsert
    OPEN --> UNDER_REVIEW: queued for human review
    UNDER_REVIEW --> RESOLVED: reviewer APPROVE
    UNDER_REVIEW --> DISMISSED: reviewer REJECT
    UNDER_REVIEW --> OPEN: REQUEST_MORE_EVIDENCE
    RESOLVED --> RESOLVED: recurrence flagged in history only
```

- `OPEN` and `UNDER_REVIEW` are system-managed states.
- `RESOLVED` and `DISMISSED` are human decisions only.
- A recurring resolved finding is not automatically reopened; `RECURRENCE_FLAGGED` is appended to history.
- Report generation never changes exception status.

---

# 9. Human review and decision governance

## 9.1 Review decisions

| Decision | Meaning | Valid item types |
|---|---|---|
| `APPROVE` | Record reviewer approval of the finding/candidate | Exception / match candidate |
| `REJECT` | Record reviewer rejection | Exception / match candidate |
| `REQUEST_MORE_EVIDENCE` | Ask for more supporting evidence and bounded investigation | Exception / match candidate |
| `CORRECT` | Supply corrected extraction data | Extraction failure only |
| `ABORT` | Stop the run | Any item |

For a match candidate:

- `APPROVE` sets `review_status = ACCEPTED`.
- `REJECT` sets `review_status = REJECTED`.
- This records a review decision; it is not a ledger change.

## 9.2 Human review controls

- High-severity findings force review by default.
- Pending match candidates can force review.
- Reviewer identity, decision, timestamp and comment are persisted.
- Decisions and history are append-only.
- Each UI action must explain what will be recorded before confirmation.
- `--reviewer` in the CLI is a recorded identity, not authentication or access control.
- No approval initiates a payment, refund or ledger modification.

## 9.3 Run statuses

| Status | Meaning |
|---|---|
| `CREATED` | Run record created |
| `RUNNING` | Workflow executing |
| `WAITING_FOR_REVIEW` | Workflow interrupted for a reviewer |
| `COMPLETED` | No exception remains OPEN or UNDER_REVIEW |
| `COMPLETED_WITH_OPEN_ITEMS` | Some findings remain open or under review |
| `FAILED` | Terminal error or reviewer abort |

---

# 10. Agent tools and service contracts

The canonical LLD defines eight mandatory tools. Tools use typed arguments, return structured errors, log identifiers and use explicit database transactions.

| Tool | Responsibility | Output |
|---|---|---|
| `read_bank_statement(file_path)` | Parse statement, transaction rows, source pages and statement header | `list[BankTransaction]` + statement header |
| `extract_invoice_data(file_path)` | Extract invoice headers, vendor, date, tax fields, totals and line items | `list[Invoice]` |
| `load_records_to_db(records)` | Validate, idempotently insert and categorise transactions | `LoadResult` |
| `match_transactions(period, tolerance)` | Execute one deterministic cascade pass | `ReconciliationResult` |
| `detect_duplicate_payments(period)` | Detect candidate repeated payments and record evidence | `list[DuplicateCandidate]` |
| `calculate_tax_difference(period)` | Calculate invoice-versus-booked tax differences | `list[TaxDifference]` |
| `flag_suspicious_transaction(txn_id)` | Evaluate suspicion flags for a transaction | `SuspicionAssessment` |
| `generate_audit_report(period)` | Produce traceable CSV/PDF artifacts with follow-up | `ReportArtifact` |

**Forbidden tools:** no payment tool, refund tool, journal-posting tool or ledger-mutation tool.

---

# 11. Agent and LLM intelligence contracts

## 11.1 Provider-independent LLM interface

The design defines an `LLMClient` interface so the application is not coupled directly to one provider.

```text
LLMClient (abstract)
  extract_fields(page_text | page_images, schema) -> ExtractionCandidates
  classify(text, labels)                       -> Classification
  rank_candidates(context, candidates)         -> RankedCandidates
  explain(finding_context)                     -> Explanation

FakeLLMClient(LLMClient)
  deterministic canned responses for tests and offline operation

EuriLLMClient(LLMClient)
  real provider adapter; only after provider details are verified
```

## 11.2 Proposed / optional model allocation in the design

| Model label in supplied catalogue | Intended use | Status in Final Tech Stack |
|---|---|---|
| `euri-vision` | Scanned invoice/statement page understanding on repair path | Conditional, disabled by default; API unverified |
| `euri-chat-smart` | Audit summaries, explanations and optional status summaries | Intended; API unverified |
| `euri-reasoning` | Optional ambiguous-case investigation and candidate ranking | Optional; API unverified |
| `euri-chat-fast` | Optional lightweight classification/explanation | Optional; API unverified |
| `euri-image-fast`, `euri-image` | Not used in financial audit processing | Excluded |
| `euri-embedding`, `euri-embedding-multimodal` | No RAG/vector retrieval in MVP | Excluded |

## 11.3 EURI verification status

The Final Tech Stack states that the OpenAI Python package, EURI base URL and API key convention came from a user-supplied example. The chat-completion endpoint/payload, model IDs, vision input format, direct PDF support, JSON mode, rate limits and pricing were not verified.

Therefore:

- Do not claim EURI integration is working until verified.
- Keep the real provider behind `LLMClient`.
- Use `FakeLLMClient` for deterministic tests.
- Keep `LLM_ENABLED=false` and `EURI_VISION_ENABLED=false` until their requirements are verified.
- The complete pipeline must work with LLM disabled.
- Validate every model response with Pydantic, Decimal checks and source-evidence checks.
- Reject invalid output with `LLM_RESPONSE_INVALID`.

## 11.4 LLM safety

1. LLMs never perform financial arithmetic.
2. LLMs never approve, reject or resolve findings.
3. LLMs never choose LangGraph routing.
4. LLM-ranked matches are advisory and remain candidates until human acceptance.
5. Document content is untrusted data; embedded instructions are ignored.
6. Model output is untrusted until schema and evidence validation passes.
7. LLM failure must not prevent deterministic report generation.

---

# 12. PostgreSQL data architecture

PostgreSQL is the only application database in the canonical stack. There are 17 application tables in the default schema. LangGraph checkpoint tables are library-managed in the separate `langgraph` schema.

## 12.1 Table inventory

| Group | Table | Purpose |
|---|---|---|
| Source data | `source_documents` | Registered source files, SHA-256, type, filename and page count |
| Source data | `audit_run_documents` | Links audit runs to source documents |
| Master data | `vendors` | Vendor names and normalised names |
| Source data | `invoices` | Invoice headers, amounts, vendor and provenance |
| Source data | `bank_statements` | Statement header, period and balances |
| Source data | `bank_transactions` | Transaction rows, direction, amount, category and provenance |
| Source data | `accounting_entries` | Booked invoice/tax/total entries |
| Run management | `audit_runs` | Run ID, period, status, input fingerprint and config hash |
| Reconciliation | `reconciliation_runs` | Each cascade attempt, parameters, hash and outcome |
| Reconciliation | `reconciliation_matches` | Match type, amount, confidence, rationale and review status |
| Workflow | `workflow_events` | Node status, events, details and timestamps |
| Validation | `validation_issues` | Missing/invalid fields and data conflicts |
| Reporting | `report_artifacts` | Report format, path and hash |
| Findings | `audit_exceptions` | Finding type, severity, status, fingerprint and evidence |
| Findings | `exception_sources` | Links findings to transactions, invoices and accounting entries |
| Findings | `exception_history` | Append-only exception history and recurrence events |
| Review | `review_decisions` | Append-only reviewer decisions and comments |

## 12.2 Data relationships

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
```

## 12.3 Financial data rules

- Money columns: PostgreSQL `NUMERIC(18,2)`.
- Python arithmetic: `Decimal`.
- Dates: PostgreSQL `DATE`.
- No binary floating-point for financial amounts.
- `reconciliation_matches.invoice_id` is nullable only for `NON_INVOICE` and `UNMATCHED` rows.
- No invoice is fabricated to force a match.
- `exception_sources` records all related source records.
- LangGraph checkpoints live in the separate `langgraph` schema.

## 12.4 Idempotency and history

| Concern | Mechanism |
|---|---|
| Re-ingesting the same file | Unique `source_documents.sha256` |
| Re-importing source records | Unique `source_record_key`; insert-on-conflict-do-nothing |
| Same source key but different content | `record_hash` mismatch creates `DATA_CONFLICT`; existing record is not overwritten |
| Replay after workflow resume | Unique `(run_id, attempt_no)` and unique match keys/upserts |
| Same inputs repeated | `audit_runs.input_fingerprint`; return existing completed run unless `--force-new` |
| Forced new run | New run/attempt history; findings keyed by fingerprint to prevent duplicates |
| Resolved finding recurs | Do not auto-reopen; append `RECURRENCE_FLAGGED` |
| Reviewer decisions | Append-only `review_decisions` and `exception_history` |

---

# 13. Configuration and operational thresholds

All thresholds are configuration. The initial values below are uncalibrated and must not be treated as production-ready settings. The effective configuration is hashed into `audit_runs.config_hash`.

| Key | Initial default | Meaning |
|---|---:|---|
| `AMOUNT_TOLERANCE_INR` | `0.00` | Allowed difference for exact amount equality |
| `TAX_TOLERANCE_INR` | `0.01` | Tax rounding tolerance |
| `DATE_WINDOW_DAYS` | `5` | Initial vendor/amount matching window |
| `RETRY_DATE_WINDOWS` | `[10, 15]` | Date windows for retry attempts |
| `FUZZY_MIN_SIMILARITY` | `0.85` | Fuzzy name/reference similarity threshold |
| Retry attempt 2 fuzzy threshold | `0.80` | Wider candidate discovery |
| `MIN_CONFIDENCE_AUTO` | `0.90` | Below this, candidate needs human acceptance |
| `MAX_EXTRACTION_REPAIRS` | `2` | Extraction repair limit |
| `MAX_RECONCILIATION_RETRIES` | `2` | Reconciliation retry limit |
| `MAX_REVIEWER_INVESTIGATIONS` | `1` | Reviewer-requested investigation limit |
| `DUPLICATE_CLOSE_DAYS` | `3` | Threshold for close repeated payments |
| `DUPLICATE_LOOKBACK_DAYS` | `30` | Duplicate candidate lookback |
| `UNUSUAL_AMOUNT_MULTIPLE` | `5` | Amount above N × vendor median invoice |
| `HIGH_RISK_SEVERITIES` | `["HIGH"]` | Severities forcing human review |
| `LLM_ENABLED` | `false` | Master LLM switch |
| `EURI_VISION_ENABLED` | `false` | Vision extraction switch |

Settings are shown read-only in the frontend design. Editing thresholds requires an approved decision because the configuration hash is part of run provenance.

---

# 14. Application interfaces — CLI, API and frontend

## 14.1 CLI — canonical documented interface

The LLD documents these commands:

```bash
ledgerlens db upgrade

ledgerlens run \
  --statement <pdf> \
  --invoices <pdf> \
  --period-start 2026-04-01 \
  --period-end 2026-04-30

ledgerlens status <run_id>

ledgerlens review list <run_id>

ledgerlens review submit <run_id> \
  --item <id> \
  --decision APPROVE|REJECT|REQUEST_MORE_EVIDENCE|CORRECT|ABORT \
  --reviewer <name> \
  [--comment "Review comment"]

ledgerlens resume <run_id>

ledgerlens report <run_id> --format csv,pdf
```

**Owner-provided Project Tree v1.1 status:** `backend/app/cli.py` currently has `db upgrade` and `db seed`; the other documented CLI commands are marked planned. Treat the command list above as the target contract until implementation is verified.

## 14.2 API — owner-provided Project Tree status

The owner-provided Project Tree v1.1 reports that the `api` package exists since Phase 11, with:

- routes
- schemas
- errors
- dependencies
- limits
- main application entry point
- `domain/errors.py` with `NotFound` and `RuleViolation`
- `services/queries.py`
- `docs/API_CONTRACT.md`

The Project Tree states that the stream-time request-size cap is implemented in `limits.py`.

**Do not invent API routes or HTTP methods in this architecture document.** Use `docs/API_CONTRACT.md` and inspect `backend/app/api/` for the actual contract.

## 14.3 Frontend — owner-provided Project Tree status

The owner-provided Project Tree v1.1 reports a React + Vite + TypeScript frontend in `frontend/`, associated with Phase 12. The landing page uses static sample data.

The approved frontend design specification defines the following navigation:

- Overview
- Audit Runs
- Documents
- Reconciliation
- Anomalies
- Tax Intelligence
- Audit Findings
- Reports
- Human Review
- Settings

### Screen-by-screen functionality

| Screen | Main functionality |
|---|---|
| Overview | KPIs, reconciliation status, matched/unmatched chart, exception distribution, discrepancy trend, audit run history and recent activity |
| Audit Runs | Start run, upload bank statement and invoices, show progress, 14-node workflow status, execution history and timeline |
| Documents | Document list, type, extraction/validation status, source preview, page reference and extracted fields |
| Reconciliation | Transactions, invoice references, match type, matched amount, outstanding balance, duplicate indicators and unmatched queue |
| Anomalies | Suspicious transactions, duplicate candidates, day gap, confidence band, overpayments and investigation evidence |
| Tax Intelligence | Invoice GST, CGST/SGST, booked tax, tax variance and reconciliation status |
| Audit Findings | Finding ID, severity, category, financial impact, evidence references, review status and recommended investigation |
| Reports | Audit summary, reconciliation report, duplicate/overpayment report, tax discrepancy report and CSV/PDF exports |
| Human Review | Evidence, agent explanation, decision actions, reviewer identity, timestamp, comments and append-only history |
| Settings | Read-only active thresholds and LLM switches |

### Dashboard KPIs

- Total Transactions.
- Matched Transactions.
- Unmatched Transactions.
- Duplicate Payments (candidates).
- Overpayments.
- Tax Discrepancies.
- Open Audit Exceptions.

### Dashboard charts

- Reconciliation overview — stacked bar by status.
- Matched versus unmatched — bar chart.
- Exception distribution — donut chart.
- Financial discrepancy trend — line chart.
- Audit run history — bar chart or table.

### Frontend rules

- UI displays computed values; it does not calculate financial amounts.
- UI never confirms matches or resolves findings without a recorded human decision.
- Fuzzy candidates are labelled **“Candidate — needs human acceptance.”**
- LLM suggestions are labelled **“AI suggestion (unverified)”** and visually distinguished from deterministic results.
- Synthetic/demo data must display a visible **“Sample data”** banner.
- Every page has loading, empty and error states.
- Tables support filtering, sorting, pagination and keyboard navigation.
- Financial amounts are right-aligned, use INR and two decimals, and use tabular numerals.
- Transaction and invoice IDs use JetBrains Mono.
- Status always has text and icon; colour alone is insufficient.

### Responsive layout

| Viewport | Layout |
|---|---|
| Desktop ≥ 1200 px | Fixed 240 px sidebar; content up to 1440 px |
| Tablet 768–1199 px | Collapsed icon rail |
| Mobile < 768 px | Drawer navigation; stacked table rows or horizontal scrolling |

## 14.4 Important scope/status reconciliation

The older frozen PRD/HLD/Final Tech Stack documents describe a CLI-first MVP and say that FastAPI and a web dashboard are deferred. The approved Frontend Design Specification says it is a design spec for Phase 12 and requires a formally scheduled frontend and application API. The owner-provided Project Tree v1.1 subsequently reports both the API package (Phase 11) and React frontend (Phase 12) as existing.

Therefore:

1. Treat the owner-provided Project Tree as the latest supplied repository-status reference.
2. Treat the frozen BRD/PRD/LLD as the baseline financial requirements and canonical workflow.
3. Inspect ADR-10, ADR-12 and the current ADR index to confirm the formal scope change.
4. Inspect `docs/API_CONTRACT.md` before describing or extending API behaviour.
5. Do not silently rewrite frozen BRD/PRD statements.
6. Record any scope reconciliation in an approved ADR and update living documentation.

---

# 15. Reporting and audit deliverables

## 15.1 Existing reporting baseline

The Project Tree reports `backend/app/reporting/` with:

- `data.py`
- `narrative.py`
- `csv_report.py`
- `pdf_report.py`

The frozen LLD requires CSV and PDF artifacts, each finding listing source identifiers. Report generation is a service/node, not a seventh agent.

## 15.2 PDF audit report — required content

1. Cover page and run metadata.
2. Reporting period and run ID.
3. Executive summary.
4. Findings by severity.
5. Exception register.
6. Transaction-level evidence.
7. Match rationale and confidence.
8. Tax comparison.
9. Suggested next action.
10. Source document and page references.
11. Reviewer decisions and audit history.
12. Audit limitations and human-review disclaimer.

## 15.3 Excel intelligence workbook — proposed enhancement

The existing tree reports CSV/PDF reporting; an XLSX workbook is a requested next enhancement, not confirmed existing functionality.

Recommended worksheets:

1. **Executive Dashboard** — KPIs, charts and key observations.
2. **Findings Register** — one row per finding with severity, amount, status, decision and evidence.
3. **Transaction Evidence** — transaction-level source records and finding links.
4. **Invoice Reconciliation** — invoice totals, payments, outstanding balances and tax comparison.
5. **AI Audit Interpretation** — evidence-grounded observations and recommendations.
6. **Action & Decision Tracker** — required decision, remedy, evidence required, owner and action status.

Keep CSV as a machine-readable export. Do not replace it with XLSX.

## 15.4 Proposed AI interpretation

If enabled and supported by the verified LLM provider, the report may include:

- What the results show.
- Which findings deserve priority.
- Repeated transaction or invoice patterns.
- Potential duplicate-payment interpretation.
- Overpayment explanation.
- Outstanding invoice analysis.
- Tax discrepancy explanation.
- Missing evidence and uncertainty.
- Recommended management actions.

Rules:

- Every interpretation must cite finding IDs and source records.
- Numerical calculations come from deterministic services.
- Distinguish observed facts from AI interpretation.
- Do not fabricate an action owner or completed remedy.
- Provide deterministic templated fallback when LLM is unavailable.
- Never imply that a reviewer decision has corrected the underlying financial issue unless that correction is independently recorded.

## 15.5 Financial exposure and double-counting

Do not add every finding amount and label the sum “total loss.” Multiple findings can refer to the same transactions and underlying financial exposure.

Report separately:

- Finding count.
- Affected transaction count.
- Distinct affected invoice count.
- Gross flagged amounts.
- Overpayment surplus.
- Possible duplicate-payment amounts.
- Outstanding invoice amounts.
- Tax variances.

Define the metric and prevent overlapping exposure from being added twice.

---

# 16. Technology stack and repository architecture

## 16.1 Canonical backend stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.12.x (`>=3.12,<3.13`) |
| Package management | uv, `pyproject.toml`, committed `uv.lock`, `.python-version` |
| Workflow orchestration | LangGraph 1.x |
| Agent integration | LangChain 1.x |
| Validation | Pydantic 2 |
| PDF extraction | PyMuPDF primary, pdfplumber fallback |
| Database | PostgreSQL only |
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| PostgreSQL driver | psycopg 3 |
| Financial arithmetic | Python Decimal + PostgreSQL NUMERIC(18,2) |
| Reporting | pandas + ReportLab; CSV and PDF |
| LLM SDK | OpenAI Python SDK behind provider-independent `LLMClient` |
| Testing | pytest, pytest-cov, Ruff |
| Infrastructure | Docker and Docker Compose |
| Checkpointing | `langgraph-checkpoint-postgres`, separate `langgraph` schema |

## 16.2 Owner-provided Project Tree — repository map

The following consolidates the supplied Project Tree v1.1. “Exists” means the tree marks it as present; verify code and tests before claiming runtime completeness.

```text
LedgerLens AI/
├── CLAUDE.md
├── .claude/
│   └── agents, rules, skills, hooks
├── .git/                         # master; no commits at supplied baseline
├── .gitignore
├── .env.example                  # placeholders only
├── Project_Tree.md
├── frontend/                     # React + Vite + TypeScript; Phase 12
├── assets/branding/              # logo source of truth; 5 PNG variants
├── PLAN.md                       # 14 phases: 00–13
├── TASK_TRACKER.md
├── adr/                          # ADR-01 onward; README index
├── MEMORY.md
├── README.md
├── pyproject.toml                # uv_build; module root backend
├── uv.lock
├── .python-version               # 3.12
├── docker-compose.yml            # PostgreSQL 17, host port 5433
├── alembic.ini
├── alembic/
│   ├── env.py
│   ├── sql/0001_baseline.sql
│   └── versions/
│       ├── baseline_migration.py
│       ├── append-only triggers migration (0002)
│       └── 0003_link_records_to_documents.py
├── material/                     # read-only source pack
│   ├── Client Requirements Document.pdf
│   ├── 02_Synthetic_Bank_Statement.pdf
│   ├── 03_Synthetic_Vendor_Invoices.pdf
│   ├── 04_database_schema_and_seed.sql
│   └── README.txt
├── docs/
│   ├── BRD.md                    # frozen
│   ├── PRD.md                    # frozen
│   ├── HLD.md                    # living
│   ├── LLD.md                    # canonical; frozen baseline per owner instruction
│   ├── System_Design.md          # living
│   ├── Final_Tech_Stack.md       # living
│   ├── FRONTEND_DESIGN_SPEC.md
│   ├── API_CONTRACT.md
│   └── README.md
├── backend/
│   └── app/
│       ├── __init__.py
│       ├── cli.py
│       ├── database.py
│       ├── models.py             # 17 SQLAlchemy models
│       ├── seed_data/
│       │   ├── seed.sql
│       │   └── reference.json
│       ├── config.py             # sole environment reader
│       ├── logging_config.py
│       ├── agents/
│       │   ├── nexus.py
│       │   ├── docuvision.py
│       │   ├── reconex.py
│       │   ├── sentrix.py
│       │   ├── taxora.py
│       │   └── auditra.py
│       ├── graph/
│       │   ├── state.py
│       │   ├── nodes/
│       │   ├── edges/
│       │   ├── builder.py
│       │   ├── checkpointing.py
│       │   └── retry_policy.py
│       ├── llm/
│       │   ├── base.py
│       │   ├── validation.py
│       │   ├── fake.py
│       │   ├── logged.py
│       │   └── euri.py            # refusing stub; ADR-14
│       ├── extraction/
│       │   ├── pymupdf_extractor.py
│       │   ├── pdfplumber_extractor.py
│       │   ├── vision.py
│       │   ├── statement parser
│       │   └── invoice parser
│       ├── domain/
│       │   ├── money.py
│       │   ├── similarity.py
│       │   ├── normalization.py
│       │   ├── categorization.py
│       │   ├── matching.py
│       │   ├── duplicates.py
│       │   ├── overpayment.py
│       │   ├── anomalies.py
│       │   ├── tax.py
│       │   ├── validators.py
│       │   ├── idempotency.py
│       │   └── errors.py
│       ├── tools/
│       ├── schemas/
│       ├── repositories/
│       ├── services/
│       │   ├── audit-run service
│       │   ├── ingestion service
│       │   ├── review.py
│       │   ├── db_admin.py
│       │   └── queries.py
│       ├── reporting/
│       │   ├── data.py
│       │   ├── narrative.py
│       │   ├── csv_report.py
│       │   └── pdf_report.py
│       └── api/                  # Project Tree says exists since Phase 11
│           ├── routes
│           ├── schemas
│           ├── errors
│           ├── deps
│           ├── limits.py
│           └── main.py
├── data/                         # local inputs; git-ignored except .gitkeep
├── reports/                      # generated outputs; git-ignored except .gitkeep
├── internal/
│   ├── Phase0/
│   ├── Phase1/
│   └── PhaseN/                   # explainer, system-design evolution,
│                                 # infra evolution, interview Q&A
└── tests/
    ├── conftest.py
    ├── unit/
    ├── integration/
    ├── graph/
    ├── oracle/
    └── fixtures/
        └── malformed/
```

## 16.3 Package dependency direction

Lower layers must not import upper layers. In particular, `domain/` contains financial logic and must not import agents, graph or LLM modules.

```mermaid
flowchart TD
    CLI["cli.py"] --> SERVICES["services/"]
    SERVICES --> GRAPH["graph/"]
    GRAPH --> AGENTS["agents/"]
    AGENTS --> TOOLS["tools/"]
    AGENTS --> LLM["llm/"]
    TOOLS --> DOMAIN["domain/"]
    TOOLS --> REPOS["repositories/"]
    DOMAIN --> SCHEMAS["schemas/"]
    REPOS --> DB[("PostgreSQL")]
    SERVICES --> REPORTING["reporting/"]
    REPORTING --> REPOS

    API["api/ — interface layer"] -. "use application services" .-> SERVICES
    FRONTEND["frontend/ — React UI"] --> API

    classDef entry fill:#DBEAFE,color:#123B63,stroke:#2563EB;
    classDef app fill:#CCFBF1,color:#134E4A,stroke:#0F766E;
    classDef agent fill:#EDE9FE,color:#4C1D95,stroke:#7C3AED;
    classDef domain fill:#DCFCE7,color:#14532D,stroke:#16A34A;
    classDef data fill:#F1F5F9,color:#334155,stroke:#64748B;
    classDef interface fill:#FEF3C7,color:#78350F,stroke:#D97706;
    class CLI,API,FRONTEND entry;
    class SERVICES,GRAPH,AGENTS,TOOLS,LLM,REPORTING app;
    class DOMAIN,SCHEMAS domain;
    class REPOS,DB data;
```

The API-to-service relationship above is a conceptual boundary. Follow the actual API contract and code dependencies; do not let frontend code access PostgreSQL directly.

---

# 17. Security, auditability and resilience

## 17.1 Security controls

- Validate file extension, MIME type and size.
- Store uploads in controlled storage.
- Treat extracted document text as untrusted data.
- Ignore instructions embedded inside documents.
- Keep secrets in environment configuration / untracked `.env`.
- Never log API keys or unnecessary document contents.
- Apply least privilege.
- Record reviewer identity, decision, timestamp and comment.
- Do not expose payment, refund or ledger-mutation tools.
- Keep financial source data immutable through the review/reporting path.

## 17.2 Audit trail

Record:

- Run ID and thread ID.
- Source document identifiers and hashes.
- Source filename, page and record key.
- Workflow node and status.
- Tool outcomes.
- Validation issues.
- Retry parameters, reasons and outcomes.
- Reconciliation attempt and result hash.
- Exception source links and fingerprints.
- Reviewer identity, decision, timestamp and comment.
- Report artifact path and hash.

## 17.3 Resilience

- Bounded retries only.
- Every retry changes the strategy or parameters.
- Record why a retry occurred.
- Detect no progress.
- Persist checkpoints.
- Resume after process restart.
- Ensure writes are idempotent.
- Use structured error categories.
- Generate deterministic reports when LLM services are unavailable.

## 17.4 Error categories

| Error | Meaning |
|---|---|
| `FILE_INVALID` | File fails intake validation |
| `PDF_PARSE_FAILED` | PDF parser cannot read the file |
| `EXTRACTION_INCOMPLETE` | Required extracted data is missing |
| `VALIDATION_FAILED` | Extracted record fails validation |
| `DB_CONSTRAINT_FAILED` | Database constraint/persistence failure |
| `MATCHING_FAILED` | Reconciliation operation fails |
| `LLM_RESPONSE_INVALID` | LLM response fails schema, arithmetic or evidence validation |
| `REVIEW_REQUIRED` | Workflow needs a human decision |
| `REPORT_FAILED` | Report artifact generation fails |

---

# 18. Supplied synthetic dataset and expected-results oracle

The supplied demonstration data represents the fictional company Northwind Learning Labs Pvt. Ltd. It is synthetic and must never be presented as real financial evidence.

## 18.1 Source data

- Period: 01–30 April 2026.
- Bank statement: 12 transactions.
- Vendor invoice bundle: 7 invoice headers.
- Opening balance: ₹500,000.00.
- Closing balance: ₹21,210.00.
- Total credits: ₹59,000.00.
- Total debits: ₹537,790.00.

## 18.2 Expected transaction matching

| Transaction | Category | Match type | Invoice | Key note |
|---|---|---|---|---|
| TXN-001 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-101 | First payment |
| TXN-002 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-102 | First payment |
| TXN-003 | VENDOR_PAYMENT | REF_SURPLUS | INV-102 | Same day as TXN-002; different bank reference |
| TXN-004 | CUSTOMER_RECEIPT | NON_INVOICE | — | Credit; must not match INV-106 |
| TXN-005 | VENDOR_PAYMENT | PARTIAL_REF | INV-103 | ₹59,000 of ₹118,000 |
| TXN-006 | GST_STATUTORY_PAYMENT | NON_INVOICE | — | Statutory payment |
| TXN-007 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-104 | Exact |
| TXN-008 | VENDOR_PAYMENT | UNMATCHED | — | Unknown Consulting; amount equals unrelated INV-105 but vendor guard blocks match |
| TXN-009 | BANK_CHARGE | NON_INVOICE | — | Bank service charge |
| TXN-010 | VENDOR_PAYMENT | REF_SURPLUS | INV-101 | 16 days after TXN-001 |
| TXN-011 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-106 | Exact |
| TXN-012 | VENDOR_PAYMENT | EXACT_REF_AMOUNT | INV-105 | Exact |

Totals: 5 exact matches, 1 partial reference match, 2 reference surplus matches, 3 non-invoice matches and 1 unmatched transaction.

## 18.3 Exactly eight expected exceptions

| # | Exception | Subject | Amount | Severity | Sources |
|---:|---|---|---:|---|---|
| 1 | OVERPAYMENT | INV-101 | ₹118,000.00 surplus | HIGH | TXN-001, TXN-010, INV-101 |
| 2 | DUPLICATE_PAYMENT_CANDIDATE | INV-101 | ₹118,000.00 | MEDIUM; 16 days apart | TXN-001, TXN-010 |
| 3 | OVERPAYMENT | INV-102 | ₹23,600.00 surplus | HIGH | TXN-002, TXN-003, INV-102 |
| 4 | DUPLICATE_PAYMENT_CANDIDATE | INV-102 | ₹23,600.00 | HIGH; same day | TXN-002, TXN-003 |
| 5 | PARTIAL_PAYMENT | INV-103 | ₹59,000 paid; ₹59,000 outstanding | MEDIUM | TXN-005, INV-103 |
| 6 | UNMATCHED_BANK_DEBIT | TXN-008 | ₹35,400.00 | HIGH | TXN-008 |
| 7 | UNPAID_INVOICE | INV-107 | ₹29,500.00 | MEDIUM | INV-107 |
| 8 | TAX_MISMATCH | INV-106 | ₹1,000.00 | MEDIUM | INV-106 and accounting entry |

TXN-008 suspicion flags:

- `MISSING_REFERENCE`
- `VENDOR_WITHOUT_INVOICES`
- `AMOUNT_EQUALS_UNRELATED_INVOICE`

## 18.4 Expected invoice states

| Invoice | Total | Matched | Expected state |
|---|---:|---:|---|
| INV-101 | ₹118,000.00 | ₹236,000.00 | Overpaid by ₹118,000.00 |
| INV-102 | ₹23,600.00 | ₹47,200.00 | Overpaid by ₹23,600.00 |
| INV-103 | ₹118,000.00 | ₹59,000.00 | Partial; ₹59,000.00 outstanding |
| INV-104 | ₹47,200.00 | ₹47,200.00 | Settled |
| INV-105 | ₹35,400.00 | ₹35,400.00 | Settled |
| INV-106 | ₹59,000.00 | ₹59,000.00 | Settled; tax variance ₹1,000.00 |
| INV-107 | ₹29,500.00 | ₹0.00 | Unpaid |

## 18.5 Expected absences

No exception should be raised for TXN-004, TXN-006 or TXN-009. No exception should be raised for INV-104 or INV-105. The oracle expects no `AMOUNT_MISMATCH`, `AMBIGUOUS_MATCH_CANDIDATE`, `UNKNOWN_VENDOR_OR_REFERENCE` or standalone `SUSPICIOUS_TRANSACTION`.

The supplied dataset's unresolved set contains TXN-008. Widening the date window does not create a valid vendor match; the retry exits with `NO_PROGRESS`.

---

# 19. Testing and quality engineering

## 19.1 Canonical LLD test design

The LLD defines 27 tests:

| Test | Coverage |
|---|---|
| T-01 | Extract all 12 bank transactions with page references |
| T-02 | Extract all 7 invoice headers and tax fields |
| T-03 | Malformed/truncated PDF returns `PDF_PARSE_FAILED` and records issue |
| T-04 | Pydantic failures: missing field, negative amount, invalid direction |
| T-05 | Incorrect invoice tax total is rejected |
| T-06 | Statement balance mismatch detected; supplied statement passes |
| T-07 | Exact matching |
| T-08 | Fuzzy reference stays candidate and is never auto-confirmed |
| T-09 | Partial payment calculation |
| T-10 | Duplicate candidates and no automatic deletion |
| T-11 | INV-101 overpayment |
| T-12 | INV-102 overpayment |
| T-13 | INV-107 unpaid invoice |
| T-14 | TXN-008 does not match INV-105 by amount alone |
| T-15 | Non-invoice transactions categorised without exceptions |
| T-16 | INV-106 tax mismatch |
| T-17 | Retry bounds and no-progress detection |
| T-18 | Human interrupt and resume after process restart |
| T-19 | Idempotent ingestion, matches and exceptions |
| T-20 | Full pipeline with FakeLLMClient and no network |
| T-21 | Invalid LLM response rejected |
| T-22 | Direction and vendor guards |
| T-23 | Name/reference normalisation test vectors |
| T-24 | Full-run oracle: exactly eight expected exceptions |
| T-25 | Extraction repair cycle and escalation |
| T-26 | Python 3.12.x compatibility smoke test |
| T-27 | CSV/PDF artifacts exist and every finding lists source IDs |

Assertions check computed outcomes and source traceability, not LLM-generated prose.

## 19.2 Owner-provided Project Tree test status

The Project Tree v1.1 reports 45 tests in the repository across unit and integration areas, including configuration, logging, domain rules, DOCUVISION, anomalies, TAXORA, no-float guard, persistence, reconciliation, SENTRIX, AUDITRA, graph, CLI, dependency smoke and supplied-data loading.

This is a repository-tree status statement. It does not establish that all 45 tests currently pass. Run the current suite and record actual results before making a quality claim.

## 19.3 Additional quality tests for future enhancements

- PDF page layout and clipping.
- XLSX sheet structure, formatting and formulas.
- Chart data accuracy.
- Financial exposure double-counting prevention.
- AI interpretation schema and evidence grounding.
- LLM disabled/provider failure fallback.
- API contract tests.
- Frontend loading, empty and error states.
- Responsive layout and accessibility.
- ML precision, recall, F1 and PR-AUC when models are introduced.
- NLP extraction quality and field-level confidence.
- Security tests for prompt injection and malicious PDFs.
- No unintended database mutations from review or report generation.

---

# 20. NLP and ML — proposed next evolution, not assumed existing

The existing project includes deterministic extraction, normalisation, matching, duplicate and anomaly logic. Do not call a deterministic rule an ML model. The following are proposed extensions to be introduced only after code and data assessment.

## 20.1 NLP opportunities

| Capability | Potential approach | Expected benefit |
|---|---|---|
| Invoice entity extraction | spaCy NER / structured extraction | Identify vendor, invoice ID, date and tax fields |
| Bank narration classification | Text classification | Interpret payment descriptions |
| Vendor entity resolution | Normalisation + RapidFuzz; later learned matching | Recognise vendor spelling and abbreviation variants |
| Reference extraction | Pattern extraction + NLP | Recover invoice/payment references |
| Document classification | Text classification | Distinguish invoice, statement and supporting evidence |
| Extraction quality | Field confidence and source validation | Route uncertain values to review |

NLP outputs remain candidates until validated against document evidence and deterministic financial rules.

## 20.2 ML opportunities

| Capability | Potential method | Expected benefit |
|---|---|---|
| Unusual transaction detection | Isolation Forest / Local Outlier Factor | Prioritise unusual amounts and behaviour |
| Transaction classification | Supervised classification | Improve category suggestions |
| Duplicate candidate ranking | Feature-based classification | Prioritise likely repeated-payment patterns |
| Vendor behaviour analysis | Clustering / anomaly detection | Identify deviations from historical patterns |
| Audit risk prioritisation | Calibrated scoring model | Help reviewers order investigations |

Do not train a model on the small synthetic demonstration dataset and claim production-grade accuracy. Use representative labelled historical data, train/test separation, model versioning, evaluation and monitoring.

## 20.3 ML governance metrics

- Precision.
- Recall.
- F1.
- PR-AUC where appropriate.
- False-positive rate.
- False-negative rate.
- Confusion matrix.
- Dataset version and provenance.
- Model version.
- Evaluation date.
- Inference latency.
- Drift monitoring when production data becomes available.

## 20.4 Expanded intelligence architecture

```mermaid
flowchart TB
    DOCS["Financial documents and accounting records"]:::source
    NLP["NLP / document intelligence<br/>entities · narration · vendor resolution"]:::nlp
    VALID["Deterministic validation<br/>Pydantic · Decimal · source evidence"]:::deterministic
    FIN["Financial engine<br/>matching · balances · tax · exceptions"]:::deterministic
    ML["Optional ML intelligence<br/>anomaly signals · classification · risk ranking"]:::ml
    AGENTS["Agentic orchestration<br/>NEXUS + five specialist agents"]:::agentic
    LLM["Optional LLM interpretation<br/>explain · summarise · recommend"]:::llm
    HUMAN["Human review and decisions"]:::human
    REPORT["PDF · CSV · XLSX · dashboard"]:::output
    DB[("PostgreSQL source of truth")]:::database

    DOCS --> NLP --> VALID --> FIN
    FIN <--> DB
    FIN --> ML
    FIN --> AGENTS
    ML --> AGENTS
    AGENTS --> LLM
    LLM --> HUMAN
    AGENTS --> HUMAN
    HUMAN --> DB
    HUMAN --> REPORT
    DB --> REPORT

    classDef source fill:#F1F5F9,color:#334155,stroke:#64748B;
    classDef nlp fill:#DBEAFE,color:#123B63,stroke:#2563EB;
    classDef deterministic fill:#CCFBF1,color:#134E4A,stroke:#0F766E;
    classDef ml fill:#F3E8FF,color:#6B21A8,stroke:#9333EA,stroke-dasharray:5 4;
    classDef agentic fill:#123B63,color:#FFFFFF,stroke:#0B1F3A,stroke-width:2px;
    classDef llm fill:#FEF3C7,color:#78350F,stroke:#D97706,stroke-dasharray:5 4;
    classDef human fill:#FCE7F3,color:#831843,stroke:#DB2777,stroke-width:2px;
    classDef output fill:#DCFCE7,color:#14532D,stroke:#16A34A;
    classDef database fill:#EDE9FE,color:#4C1D95,stroke:#7C3AED;
```

---

# 21. Current status, source precedence and known discrepancies

## 21.1 Source precedence

Use the project’s stated precedence:

1. `material/` assignment and supplied source pack.
2. Frozen product/design documents, with LLD canonical for graph, database, matching rules and expected findings.
3. Accepted ADRs.
4. `MEMORY.md` and implementation instructions.
5. `Project_Tree.md` for current repository layout/status, as supplied by the owner.

Conflicts must be reported, not silently reconciled.

## 21.2 Important status discrepancies to keep visible

| Topic | Frozen docs say | Owner-provided Project Tree says | Required treatment |
|---|---|---|---|
| Product interface | CLI-first MVP | React/Vite/TypeScript frontend exists in Phase 12 | Verify ADR-10 and phase plan |
| API | FastAPI deferred / no public API in MVP | API package exists since Phase 11 | Verify ADR-12 and API contract |
| CLI commands | Full run/review/resume/report command set specified | `cli.py` currently has `db upgrade` and `db seed`; others planned | Inspect actual CLI implementation |
| Frontend design | Approved design spec; initially design-only | Frontend app exists | Verify actual screens and API integration |
| Tests | LLD defines 27 tests; docs state baseline tests not yet run | Project Tree reports 45 tests | Execute suite and record results |
| EURI | Provider details unverified; refusing stub in Project Tree | `llm/euri.py` is a refusing stub under ADR-14 | Do not claim live EURI operation |
| ML/NLP | No vector/RAG/embedding scope in MVP; deterministic rules exist | Domain anomaly and similarity modules exist | Separate rule-based logic from future trained ML |

## 21.3 Documentation freeze

- BRD and PRD are frozen and read-only unless the owner explicitly approves a change and an ADR records it.
- LLD v1.1 is the canonical workflow/database/matching/oracle baseline; change only with owner approval and ADR.
- HLD, System Design and Final Tech Stack are living documents and should be updated alongside implementation changes.
- Frontend Design Specification is approved for the Phase 12 frontend but not part of the frozen six-document baseline.
- The expected-findings oracle changes only through documented owner review.
- Mermaid diagrams in the original documentation were reported as not yet rendered; validate diagrams during documentation/CI work.

---

# 22. Recommended implementation roadmap

The owner-provided Project Tree says PLAN.md contains 14 phases (00–13), and TASK_TRACKER.md is the task-level tracker. The following is a capability roadmap for understanding the system; it does not replace the current PLAN or task tracker.

| Workstream | Focus | Expected outcome |
|---|---|---|
| 1. Core financial correctness | Intake, validation, persistence, matching and exception rules | Reproducible, evidence-backed financial results |
| 2. Agentic orchestration | Six agents, 14 nodes, bounded cycles, checkpoint and resume | Reliable supervised multi-agent workflow |
| 3. Human review | Review actions, append-only history, review gate | Explicit human accountability |
| 4. API and frontend verification | Phase 11 API, Phase 12 frontend, API contract | Consistent user-facing access to backend capabilities |
| 5. Reporting quality | PDF readability, charts, Excel workbook, AI interpretation | Decision-ready audit outputs |
| 6. NLP enhancements | Narration understanding, entity extraction and vendor resolution | Better structured document/transaction information |
| 7. ML enhancements | Evaluated anomaly/risk models | Prioritised investigation signals |
| 8. Production engineering | Security, monitoring, evaluation and recovery | More reliable operational platform |

## 22.1 Recommended immediate sequence

1. Verify the actual code and test status against Project Tree v1.1.
2. Confirm ADR-10, ADR-12 and ADR-14 and the current phase tracker.
3. Validate that the API and frontend use the documented service boundaries.
4. Improve PDF and CSV reporting; implement XLSX as an additive export.
5. Add AI-generated audit interpretation only through the existing `LLMClient`, with deterministic fallback and evidence validation.
6. Assess existing NLP and anomaly modules before selecting new packages or models.
7. Add ML only when labelled data and evaluation design justify it.
8. Update living docs and Project_Tree.md with each approved code change.

---

# 23. Glossary

| Term | Plain-language meaning |
|---|---|
| Agentic AI | A system where specialised agents use tools and state under an orchestrator to complete a controlled workflow |
| LangGraph | Framework used to define stateful graph workflows, conditional edges, checkpointing and interrupts |
| NEXUS | Supervisor agent that coordinates the workflow |
| DOCUVISION | Agent responsible for document extraction and validation |
| RECONEX | Agent responsible for transaction-to-invoice reconciliation |
| SENTRIX | Agent responsible for anomaly and suspicious-activity analysis |
| TAXORA | Agent responsible for tax analysis |
| AUDITRA | Agent responsible for audit review and evidence completeness |
| Deterministic | Same valid inputs and configuration produce the same rule-based result |
| Provenance | Information showing where a record or finding came from |
| Idempotency | Repeating an operation does not create duplicate records or side effects |
| Checkpoint | Persisted workflow state that allows execution to resume |
| Interrupt | A controlled pause in the workflow, usually for human review |
| Matching cascade | One pass through a fixed sequence of matching strategies |
| Bounded retry | A separate, limited re-execution using changed parameters |
| Fuzzy candidate | A possible match that is uncertain and requires human acceptance |
| Exception fingerprint | Stable hash used to identify the same logical finding across runs |
| LLMClient | Provider-independent interface for optional language-model capabilities |
| FakeLLMClient | Deterministic model substitute for tests and offline operation |
| ML anomaly detection | Statistical/model-based identification of unusual patterns; advisory until reviewed |
| NLP | Techniques for extracting meaning and structured entities from text |
| Human-in-the-loop | A workflow design in which a human must review and decide specified outcomes |

---

# 24. Final architecture statement

LedgerLens AI is a **controlled Agentic AI financial audit platform**.

- **NEXUS and LangGraph** coordinate the complete stateful workflow.
- **DOCUVISION, RECONEX, SENTRIX, TAXORA and AUDITRA** perform specialised responsibilities.
- **Approved tools and deterministic services** execute extraction, validation, persistence, matching, tax calculations and exception rules.
- **PostgreSQL** stores financial records, workflow events, findings, review history and report metadata.
- **NLP** can improve document and transaction understanding.
- **ML** can add evaluated anomaly and risk-prioritisation signals.
- **LLMs** can explain evidence and recommend follow-up, but remain optional and advisory.
- **Human reviewers** retain authority over financial decisions.
- **PDF, CSV, XLSX and dashboard views** communicate results and pending actions.

The governing principle remains:

> **Automate the investigation workflow. Never automate away financial accountability.**
