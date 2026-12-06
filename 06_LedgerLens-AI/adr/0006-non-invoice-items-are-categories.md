# ADR-06: Non-invoice bank items are categories, not exceptions

**Status:** Accepted (owner approval, 06 December 2026) | **Date:** 06 December 2026

## Context
Customer receipts (TXN-004), GST payments (TXN-006) and bank charges (TXN-009) are legitimate and must not appear as unresolved invoice exceptions.

## Decision
Transactions carry a `txn_category` (`VENDOR_PAYMENT`, `CUSTOMER_RECEIPT`, `GST_STATUTORY_PAYMENT`, `BANK_CHARGE`, `OTHER`). Non-vendor items get a `NON_INVOICE` match row with no invoice and skip the cascade. No invoice is ever manufactured. Direction is never interchangeable: a credit never matches an invoice payment.

## Consequences
- The oracle expects no exception for TXN-004, TXN-006 or TXN-009.
- A debit in category `OTHER` raises `UNKNOWN_VENDOR_OR_REFERENCE`.

**Related:** `docs/LLD.md` sections 5.2 and 14.
