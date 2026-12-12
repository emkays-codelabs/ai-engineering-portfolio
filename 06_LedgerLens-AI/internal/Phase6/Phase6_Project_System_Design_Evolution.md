# Phase 6: System Design Evolution (TAXORA, Tax Intelligence)

## Starting point: `domain/tax.py` exists as a pure function

```mermaid
flowchart LR
  Inv[Invoice] --> TD["tax_difference(invoice, entry, tolerance)"]
  Acc[AccountingEntry] --> TD
  TD --> Diff[TaxDifference]
```

## Step 1: a tool and the component checks

```mermaid
flowchart LR
  T["tools/tax_calculation"] --> C1[calculate_tax_difference]
  T --> C2["calculate_all (skips entries without a known invoice)"]
  T --> C3["check_tax_components: total check (ERROR), CGST != SGST (WARNING)"]
```

## Step 2: a finding with sources

```mermaid
flowchart LR
  Diff[TaxDifference is_mismatch] --> TF["tax_findings: TAX_MISMATCH MEDIUM"]
  TF --> S["sources: INVOICE + ACCOUNTING_ENTRY (record key)"]
```

`is_mismatch` is true when the tax variance or the total variance exceeds `TAX_TOLERANCE_INR` (0.01).

## Step 3: the agent persists through the shared path

```mermaid
flowchart TB
  PG[(PostgreSQL)] --> TX["TAXORA.analyze"]
  TX --> PF["sentrix.persist_findings (fingerprint upsert)"]
  PF --> PG
```

## End of phase: the eight expected exceptions

```mermaid
flowchart LR
  SX["SENTRIX: 7"] --> All["8 exceptions on the supplied data"]
  TX["TAXORA: 1 TAX_MISMATCH INV-106 = 1,000.00"] --> All
```
