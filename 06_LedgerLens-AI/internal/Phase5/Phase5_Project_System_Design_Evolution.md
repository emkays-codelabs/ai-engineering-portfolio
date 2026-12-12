# Phase 5: System Design Evolution (SENTRIX, Anomaly Analysis)

## Starting point: matches and invoice positions exist, but no findings

```mermaid
flowchart LR
  RX[RECONEX decisions + positions] --> Q["?"]
```

## Step 1: a typed finding

```mermaid
classDiagram
  class ExceptionFinding {
    exception_type
    severity
    amount (Decimal)
    explanation
    sources: SourceLink[]
    related_transaction_id
    related_invoice_id
    evidence (ids, decimal strings)
  }
  class SourceLink {
    source_type: BANK_TRANSACTION | INVOICE | ACCOUNTING_ENTRY
    source_id
    role: ORIGINAL | SURPLUS | EVIDENCE
  }
  ExceptionFinding --> SourceLink
```

## Step 2: pure rules

```mermaid
flowchart TB
  Pos[InvoicePosition] --> OV[OVERPAYMENT HIGH]
  Pos --> PA[PARTIAL_PAYMENT MEDIUM]
  Pos --> UP[UNPAID_INVOICE MEDIUM]
  Dup[DuplicateCandidate] --> DP["DUPLICATE_PAYMENT_CANDIDATE HIGH / MEDIUM / LOW"]
  Dec[MatchDecision UNMATCHED] --> UM[UNMATCHED_BANK_DEBIT HIGH]
  Dec2[MatchDecision FUZZY] --> AM["AMOUNT_MISMATCH or AMBIGUOUS_MATCH_CANDIDATE MEDIUM"]
  Dec3[NON_INVOICE with category OTHER] --> UV[UNKNOWN_VENDOR_OR_REFERENCE HIGH]
  Flags[suspicion flags] --> SU["SUSPICIOUS_TRANSACTION only if no other exception covers it"]
```

## Step 3: persist with a stable fingerprint

```mermaid
flowchart LR
  F[ExceptionFinding] --> FP["sha256(type | sorted source ids | period)"]
  FP --> UP["exception_repo.upsert_exception"]
  UP -->|new| Ins[audit_exceptions + exception_sources + DETECTED]
  UP -->|same run| Noop[no-op]
  UP -->|later run, open| Upd[EVIDENCE_UPDATED]
  UP -->|later run, resolved| Rec[RECURRENCE_FLAGGED, status kept]
```

## End of phase

```mermaid
flowchart TB
  PG[(PostgreSQL)] --> RX[reconcile: latest attempt]
  RX --> SX["SENTRIX.analyze"]
  SX --> PG
  SX --> Seven["7 exceptions on the supplied data"]
  Seven -. Phase 06 adds TAX_MISMATCH .-> Eight["8 expected exceptions"]
```
