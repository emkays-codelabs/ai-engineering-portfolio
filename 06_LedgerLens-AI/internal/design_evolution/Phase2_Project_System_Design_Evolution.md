# Phase 2: System Design Evolution (Schemas and Financial Domain)

## Starting point: data is stored, but nothing understands it

```mermaid
flowchart LR
  PG[(PostgreSQL)] --> ?[No rules yet]
```

## Step 1: typed records at every boundary

```mermaid
flowchart LR
  Raw[Raw input] --> Schemas["schemas: BankTransaction, Invoice, StatementHeader, AccountingEntry"]
  Schemas -->|"Money = Decimal, 2 places, no float"| Valid[Validated record]
  Schemas -->|invalid| Reject[ValidationError]
```

## Step 2: pure rule modules (no I/O)

```mermaid
flowchart TB
  Norm[normalization + similarity] --> Cat[categorization]
  Cat --> Casc[matching cascade]
  Casc --> Pos[overpayment: invoice position]
  Casc --> Dup[duplicates]
  Val[validators] --> Out
  Tax[tax] --> Out
  Pos --> Out[Typed findings]
  Dup --> Out
```

## Step 3: the cascade (one pass) versus the retry (changed parameters)

```mermaid
flowchart TD
  T[Transaction] --> C{Category}
  C -->|receipt, GST, bank charge| N[NON_INVOICE]
  C -->|other debit| NU[NON_INVOICE + UNKNOWN_VENDOR]
  C -->|vendor payment| R{Reference matches an invoice?}
  R -->|yes, vendor ok| E["EXACT / PARTIAL / REF_SURPLUS"]
  R -->|yes, wrong vendor or amount too big| F1[FUZZY_CANDIDATE, pending]
  R -->|one edit away, e.g. INV101| F2[FUZZY_CANDIDATE, pending]
  R -->|no| W{"Vendor + amount + date window"}
  W -->|inside base window| V[VENDOR_AMOUNT_WINDOW, pending]
  W -->|only in widened window| F3[FUZZY_CANDIDATE, pending]
  W -->|no| S{"single similar vendor?"}
  S -->|yes| F4[FUZZY_CANDIDATE]
  S -->|no| U[UNMATCHED]
```

```mermaid
flowchart LR
  A0["attempt 0: window 5"] --> H0[result_hash]
  H0 --> D{"U empty? bound reached? hash same?"}
  D -->|"continue"| A1["attempt 1: window 10"]
  A1 --> D2{same hash?}
  D2 -->|yes| NP[NO_PROGRESS]
```

## End of phase

```mermaid
flowchart TB
  Fix["tests/fixtures/supplied_data.py (equals seeded DB)"] --> Rules[Domain rules]
  Rules --> Oracle["118,000 / 23,600 / 59,000 / 29,500 / 1,000 / TXN-008 unmatched"]
  Guard["AST guard: no float outside similarity.py"] --> Rules
```
