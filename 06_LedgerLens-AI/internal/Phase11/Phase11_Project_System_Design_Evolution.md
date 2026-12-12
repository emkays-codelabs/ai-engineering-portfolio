# Phase 11: system design evolution

The API is a thin layer over the services built in Phases 02-10. Business rules stay where they were.

```mermaid
flowchart TB
  UI["Phase 12 frontend / curl"] -->|"HTTP, JSON, money as strings"| R["api/routes.py"]
  R --> E["api/errors.py: one error shape"]
  R --> S["services: audit_run, review, queries, reporting"]
  S --> G["NEXUS graph (14 nodes)"]
  S --> REPO["repositories (only SQL)"]
  G --> REPO
  REPO --> PG[(PostgreSQL)]
  G --> CP[("langgraph schema: checkpoints")]
  R -. "BackgroundTasks" .-> X["execute_run / resume_run"]
  X --> G
```

```mermaid
sequenceDiagram
  participant C as Client
  participant A as API
  participant G as Graph
  C->>A: POST /runs (2 PDFs, period)
  A->>A: validate type, size, signature, readable
  A->>A: prepare_run (insert run, or reuse)
  A-->>C: 202 run_id
  A->>G: background: execute_run
  G-->>A: interrupt at human_review
  C->>A: POST /review-decisions (reviewer, decision)
  C->>A: POST /resume
  A->>G: background: resume_run
  G-->>A: COMPLETED
  C->>A: GET /reports, download
```

Design choices: `prepare_run` (synchronous, returns the run id) is split from `execute_run` (background) so the client gets an id at once. Upload validation reuses the extraction layer's checks. Download paths are resolved and must lie inside the reports folder.
