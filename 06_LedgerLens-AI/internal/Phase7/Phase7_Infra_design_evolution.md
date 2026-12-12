# Phase 7: Infrastructure Evolution

No new containers or ports. The only new runtime output is files under `reports/<run_id>/` on the host (git-ignored), registered in `report_artifacts`.

```mermaid
flowchart LR
  App["Python (AUDITRA, review service, report tool)"] -->|"127.0.0.1:5433"| PG[(ledgerlens-postgres)]
  App -->|writes| FS["reports/RUN_ID/audit_report.csv, .pdf"]
  PG --- T1[audit_exceptions, exception_history]
  PG --- T2[review_decisions - append-only trigger]
  PG --- T3[report_artifacts]
```

Wiring: `REPORTS_DIR` (default `reports`) is read only in `config.py`. In the opt-in `backend` Compose profile the folder is a bind mount so reports survive the container. The append-only trigger from migration 0002 protects `review_decisions` and `exception_history`; no new migration was needed.
