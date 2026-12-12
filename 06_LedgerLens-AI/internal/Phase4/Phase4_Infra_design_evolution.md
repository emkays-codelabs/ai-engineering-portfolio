# Phase 4: Infrastructure Evolution

Phase 4 added **no containers, ports or networks**. It is the first phase where Python code writes to the Compose PostgreSQL service during normal operation.

```mermaid
flowchart LR
  subgraph host
    App["Python (uv run / tests)"]
  end
  App -->|"postgresql+psycopg://127.0.0.1:5433"| PG[(ledgerlens-postgres)]
  PG --- Pub["public: invoices, bank_transactions, reconciliation_runs, reconciliation_matches"]
```

What matters for the wiring:

- **One transaction per load or attempt.** `session_scope` commits or rolls back. A failed attempt leaves no half-written matches.
- **Unique indexes do the de-duplication work.** `uq_match_logical` is `(reconciliation_run_id, transaction_id, COALESCE(invoice_id, ''))`. Writing the matches with `ON CONFLICT` requires the expression in the statement to be a literal `''`, not a bound parameter. Phase 4 tests exposed that and fixed it.
- **Test database wiring.** `tests/integration/conftest.py` rebuilds the `public` and `langgraph` schemas of `ledgerlens_test` for each test module, then each test runs inside a rolled-back savepoint (`bare_session` or `session`).
- **Inside the Compose `backend` profile** the same code would reach the database at `postgres:5432`; only the connection URL differs.
