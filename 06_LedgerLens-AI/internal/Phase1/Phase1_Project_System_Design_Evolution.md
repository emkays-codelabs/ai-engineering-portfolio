# Phase 1: System Design Evolution (Database and Persistence)

## Starting point: an empty database

```mermaid
flowchart LR
  App[Python app] --> PG[(PostgreSQL, empty)]
```

## Step 1: the schema through migrations

Alembic revision 0001 executes `alembic/sql/0001_baseline.sql` (17 tables, 12 indexes, the LLD Appendix A DDL).

```mermaid
flowchart LR
  Alembic[Alembic upgrade] --> SQL[0001_baseline.sql]
  SQL --> PG[(public schema: 17 tables)]
```

## Step 2: models and repositories (the only SQL)

```mermaid
flowchart TB
  CLI["ledgerlens db upgrade / seed"] --> DBAdmin[services/db_admin]
  DBAdmin --> Repos["repositories: documents, invoices, transactions, matches, exceptions, runs, reviews, events, seed"]
  Repos --> Models[SQLAlchemy models]
  Models --> PG[(PostgreSQL)]
```

## Step 3: idempotency and append-only history

```mermaid
flowchart LR
  Row[Incoming record] --> Key{"source_record_key exists?"}
  Key -- no --> Insert[Insert]
  Key -- same content --> Noop[No-op]
  Key -- different content --> Conflict[Reported conflict, never overwritten]
  Exc[Exception finding] --> FP["fingerprint = sha256(type, sorted source ids, period)"]
  FP --> Hist[exception_history: append-only trigger]
  Dec[review_decisions] --> Hist2[append-only trigger]
```

## Step 4: checkpoint area, separate from business data

```mermaid
flowchart LR
  PG[(PostgreSQL)] --- Pub[public: business tables]
  PG --- LG["langgraph schema: 4 checkpoint tables"]
```

## End of phase

```mermaid
flowchart TB
  Seed["seed.sql: 8 vendors, 7 invoices, 12 transactions, 7 entries"] --> Repos
  Repos --> Pub[(public: 17 tables + alembic_version)]
  Repos -.-> LG[(langgraph: checkpoints)]
  Tests["45 tests incl. 27 on ledgerlens_test"] --> Repos
```
