# Phase 6: Infrastructure Evolution

No new containers, ports or networks. TAXORA reads `invoices` and `accounting_entries` and writes `audit_exceptions` through the same repositories.

```mermaid
flowchart LR
  App["Python (TAXORA.analyze)"] -->|"127.0.0.1:5433"| PG[(ledgerlens-postgres)]
  PG --- AE[accounting_entries]
  PG --- INV[invoices]
  PG --- EX[audit_exceptions + exception_sources]
```

Wiring points: the accounting entry is identified in `exception_sources` by its stable record key (`ACC:INV-106:2026-04-20`), the same key that keeps the seed idempotent. The finding goes through the same fingerprint upsert as SENTRIX, so a rerun cannot create a second row.
