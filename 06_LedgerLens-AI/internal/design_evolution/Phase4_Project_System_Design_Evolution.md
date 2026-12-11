# Phase 4: System Design Evolution (RECONEX, Reconciliation)

## Starting point: extracted records exist only in memory

```mermaid
flowchart LR
  DV[DOCUVISION result] --> M["records in memory"]
```

## Step 1: load into PostgreSQL with provenance

```mermaid
flowchart LR
  DV[ExtractionResult] --> L["tools/database_loader.load_records_to_db"]
  L --> V[vendors: sellers + vendor master]
  L --> INV[invoices]
  L --> ST[bank_statements]
  L --> TX[bank_transactions]
  L --> ACC[accounting_entries]
  L --> CAT["categorize_pending → txn_category"]
```

Idempotent: keys such as `INV:INV-101` and `BANK:TXN-001:N101` make a rerun insert nothing; a stored row with different content is reported as a conflict.

## Step 2: one cascade pass = one recorded attempt

```mermaid
flowchart LR
  DB[(PostgreSQL)] --> Map[record_mapping: ORM → typed records]
  Map --> C["domain.run_cascade(params)"]
  C --> U["unresolved_set + result_hash"]
  U --> D["decide_retry"]
  C --> W["reconciliation_runs (attempt) + reconciliation_matches"]
  D --> W
```

## Step 3: the bounded retry (cycle 2)

```mermaid
flowchart TD
  A0["attempt 0: window 5"] --> E{"U empty?"}
  E -->|yes| R[RESOLVED]
  E -->|no| B{"attempt >= max_retries?"}
  B -->|yes| X[EXHAUSTED]
  B -->|no| A1["attempt 1: window 10"]
  A1 --> H{"hash == previous?"}
  H -->|yes| NP[NO_PROGRESS]
  H -->|no| A2["attempt 2: window 15, similarity 0.80"]
```

On the supplied data: attempt 0 outcome `UNRESOLVED` (U = {TXN-008}), attempt 1 `NO_PROGRESS` with an identical hash.

## Step 4: positions from the latest attempt only

```mermaid
flowchart LR
  M["latest_matches(run_id)"] --> P["overpayment.invoice_positions"]
  P --> S["paid / surplus / outstanding / state"]
```

## End of phase

```mermaid
flowchart TB
  PDFs --> DV[DOCUVISION] --> L[loader] --> PG[(PostgreSQL)]
  PG --> RX["RECONEX.reconcile"]
  RX --> PG
  RX --> Out["decisions + positions (no exceptions written yet)"]
  Out -. Phase 05-07 .-> Findings[SENTRIX / TAXORA / AUDITRA]
```
