# Phase 2: Infrastructure Evolution

Phase 2 added **no new containers, ports or networks**. It is pure Python rule code, so the wiring is unchanged from Phase 1.

```mermaid
flowchart LR
  Host -->|"127.0.0.1:5433"| PG[(ledgerlens-postgres)]
  Host -->|"127.0.0.1:8080"| FE[ledgerlens-frontend]
  BE["backend profile (opt-in)"] -->|"postgres:5432"| PG
```

What did change in how the work runs:

- The rule code (`backend/app/domain`) needs no database and no network, so its unit tests run anywhere.
- One integration test (`test_supplied_data_matches_seed.py`) uses `ledgerlens_test` on `127.0.0.1:5433` to prove the typed fixture equals the seeded rows.
- `tests/integration/conftest.py` now holds the shared fixtures: it drops and rebuilds the `public` and `langgraph` schemas of the `_test` database for each test module.
