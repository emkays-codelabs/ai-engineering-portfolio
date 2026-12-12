# Phase 7: System Design Evolution

New in this phase: `agents/auditra.py`, `services/review.py`, `reporting/{data,narrative,csv_report,pdf_report}.py`, `tools/audit_report.py`, and repository functions for review state.

```mermaid
flowchart LR
  EX[(audit_exceptions)] --> AU[AUDITRA.review]
  AU -->|rank + evidence check| Q[review queue]
  AU -->|OPEN to UNDER_REVIEW, system| EX
  H((Human reviewer)) -->|submit_decision| SV[services.review]
  SV -->|append only| RD[(review_decisions)]
  SV -->|apply decision| EX
  SV -->|MATCH_CANDIDATE| M[(reconciliation_matches review_status)]
  EX --> RP[generate_audit_report]
  RD --> RP
  RP --> CSV[audit_report.csv]
  RP --> PDF[audit_report.pdf]
  RP --> RA[(report_artifacts sha256)]
```

## Exception lifecycle as implemented
```mermaid
stateDiagram-v2
  [*] --> OPEN: SENTRIX/TAXORA upsert
  OPEN --> UNDER_REVIEW: AUDITRA queue (system)
  UNDER_REVIEW --> RESOLVED: APPROVE (human)
  UNDER_REVIEW --> DISMISSED: REJECT (human)
  UNDER_REVIEW --> OPEN: REQUEST_MORE_EVIDENCE (human)
```

## Decisions
- A decision is checked against the item type before anything is stored (CORRECT only for extraction failures).
- `apply_decision` is the only function that closes a finding, and it takes a stored decision row.
- Reports read from the run's history, so a later run does not empty an earlier run's report.
- ReportLab `invariant=1` plus text-only CSV cells make the output reproducible; `report_artifacts` is unique on (run, format, hash).
- The queue step is recorded as `STATUS_CHANGED` with `from_status` and `to_status` (the schema's event list is fixed).
