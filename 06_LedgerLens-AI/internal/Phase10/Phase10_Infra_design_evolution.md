# Phase 10: Infrastructure Evolution

No new container or port. Tests use the existing `ledgerlens_test` database on `127.0.0.1:5433`; a subprocess test starts a second Python process that connects to the same database to prove resume after a restart.

```mermaid
flowchart LR
  T["pytest process"] -->|"127.0.0.1:5433"| PGT[(ledgerlens_test)]
  P1["subprocess 1: start run"] -->|"public + langgraph schemas"| PGT
  P2["subprocess 2: resume run"] --> PGT
  DEV[(ledgerlens dev DB)] -. "not written by the demonstration" .- T
```

Wiring notes: each test truncates the business tables (never the `alembic_version` table) and creates the checkpoint schema if missing. Reports go to a per-test temporary folder. `.coverage` is produced locally and is git-ignored.
