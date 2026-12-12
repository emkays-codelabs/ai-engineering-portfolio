# Phase 5: Infrastructure Evolution

Phase 5 added **no containers, ports or networks**. SENTRIX reads and writes PostgreSQL through the existing repositories.

```mermaid
flowchart LR
  App["Python (SENTRIX.analyze)"] -->|"127.0.0.1:5433"| PG[(ledgerlens-postgres)]
  PG --- E["audit_exceptions"]
  PG --- S["exception_sources"]
  PG --- H["exception_history (append-only trigger)"]
```

Wiring points:

- **One unique key does the idempotency.** `audit_exceptions.fingerprint` is unique, so `INSERT ... ON CONFLICT DO NOTHING` makes a rerun a no-op, in the same run or a later one.
- **The append-only trigger protects history.** `exception_history` rejects UPDATE and DELETE at the database level (migration 0002), so the "who did what" trail cannot be rewritten even by a bug.
- **Foreign keys limit what a finding can point at.** `related_transaction_id` and `related_invoice_id` reference real rows, which is why a duplicate finding sets the invoice id only when the reference is an actual invoice.
- **Tests** build the exceptions in the rolled-back savepoint of `bare_session` on `ledgerlens_test`, so each test starts from the same loaded data.
