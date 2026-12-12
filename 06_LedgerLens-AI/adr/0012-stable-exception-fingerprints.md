# ADR-12: Exception fingerprints name the subject; open findings refresh, closed findings freeze

**Status:** Accepted (builds on ADR-05 and ADR-06; recorded 12 December 2026 after the Phase 05 review) | **Date:** 12 December 2026 | **Supersedes:** nothing (refines `LLD.md` section 6 "Fingerprint")

## Context
`LLD.md` defines the fingerprint as `sha256(exception_type | sorted source ids | period_start | period_end)`. For an overpayment the source ids include every paying transaction. When a third payment arrives, the id set changes, so a new fingerprint opens a second row for the same logical finding and leaves the old one stale. A reviewer who resolved the first row would see a fresh OPEN one, which is a reopen in effect. The same happens for partial payments and for ambiguous candidates when the candidate set changes.

## Decision
1. A finding carries `subject_ids`, the ids that identify the LOGICAL finding. The fingerprint uses `subject_ids` when present, otherwise every source id.
   - Invoice-centred findings (OVERPAYMENT, PARTIAL_PAYMENT, UNPAID_INVOICE): the invoice id.
   - Transaction-centred findings that can gain candidates (AMBIGUOUS_MATCH_CANDIDATE): the transaction id.
   - All others (duplicate pair, unmatched debit, unknown vendor, tax mismatch, suspicious): the source ids, as before.
2. All source records still appear in `exception_sources`; only the fingerprint is narrower.
3. A later run refreshes severity, amount, explanation and evidence of an OPEN or UNDER_REVIEW finding. A RESOLVED or DISMISSED finding is frozen: it only gains a `RECURRENCE_FLAGGED` history row.
4. Transaction categories are derived data and are re-derived on every load and match against the current vendor master; source fields are never touched.

## Consequences
- One logical finding keeps one row across runs and as evidence grows (tests: `test_overpayment_fingerprint_is_stable_when_another_payment_arrives`, `test_a_later_run_refreshes_an_open_finding_but_not_a_resolved_one`).
- A finding that disappears from the latest attempt is not retired automatically; that stays a human or later-phase action (item not closed, Phase 05).
- `LLD.md` section 6 states the current rule; the oracle (section 14.2) is unchanged.

## Related
ADR-01, ADR-05, ADR-06; `backend/app/domain/anomalies.py`, `backend/app/agents/sentrix.py`, `backend/app/repositories/exceptions.py`.
