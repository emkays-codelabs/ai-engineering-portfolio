# Phase 13: system design evolution

No new component; Phase 13 adds proof around the existing ones.

```mermaid
flowchart TB
  subgraph Tests["Test layers"]
    U["unit and integration (pytest, PostgreSQL)"]
    H["real HTTP journey (uvicorn subprocess)"]
    B["browser journey (Playwright, Chromium)"]
    S["security checklist (test_security.py)"]
    C["contract: client vs OpenAPI snapshot"]
  end
  B --> WEB["vite preview of a fresh build"]
  WEB --> API["uvicorn on the test database"]
  H --> API
  API --> PG[(ledgerlens_test)]
  C -. "snapshot test" .- API
```

```mermaid
sequenceDiagram
  participant T as pytest
  participant A as API process
  participant W as web build
  participant P as Playwright
  T->>A: start on a free port, test DB, reference file
  T->>W: vite build with VITE_API_URL, vite preview
  T->>P: npx playwright test (E2E_BASE_URL)
  P->>W: reviewer journey
  W->>A: HTTP calls
  T->>A: terminate (only the processes it started)
```

Decision: the browser test lives behind pytest so it shares the PostgreSQL test database fixtures and cleans up after itself; it is skipped when Node or the frontend dependencies are missing.


## Closing round (12 Dec 2026)

- **Scope.** Every loaded record now carries the id of its source document, and reconciliation, SENTRIX, TAXORA and all reads filter by the documents attached to the run. A migration backfills older rows by unique file name.
- **Resume.** The in-process guard became an atomic database claim. A paused run survives a transient fault; a startup sweep fails runs left CREATED or RUNNING by a dead process.
- **Review.** The extraction gate shows up in the review queue with its validation issues, and the web app can submit a corrected record set or abort.
- **API edge.** Only two domain errors map to 404 and 409; an oversized body is refused while it streams; narratives from the model are cached per client.
