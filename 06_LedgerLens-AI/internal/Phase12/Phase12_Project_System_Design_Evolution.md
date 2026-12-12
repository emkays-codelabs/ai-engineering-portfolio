# Phase 12: system design evolution

```mermaid
flowchart LR
  subgraph Browser
    L["Landing (static)"]
    A["App screens"] --> D["LiveData provider"]
    D --> C["api/client.ts (only caller)"]
    D --> M["api/map.ts (rename only)"]
  end
  C -->|"HTTP JSON, money strings"| API["FastAPI /api/v1"]
  API --> S["services"] --> PG[(PostgreSQL)]
  O["tests/openapi.json"] -. "contract test" .- C
  API -. "snapshot test" .- O
```

```mermaid
sequenceDiagram
  participant R as Reviewer
  participant UI as Human Review screen
  participant API as API
  R->>UI: types name, picks Approve
  UI->>API: POST /runs/{id}/review-decisions
  API-->>UI: 201 (or 409/422 with error body)
  UI->>API: reload findings, review items, decisions
  R->>UI: Continue run
  UI->>API: POST /runs/{id}/resume
```

Decisions: one data provider fetches the selected run's data in parallel and polls every 2 s only while the run is `RUNNING`. Status names are mapped for display (`RESOLVED` shown as approved, `DISMISSED` as rejected); amounts are never touched. The Modal's focus handling was fixed so typing keeps focus.
