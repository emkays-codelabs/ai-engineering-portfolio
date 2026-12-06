# ADR-05: The matching cascade and the bounded retry are separate mechanisms

**Status:** Accepted (owner approval, 06 December 2026) | **Date:** 06 December 2026

## Context
The assignment's matching steps (exact, partial, vendor+amount+window, fuzzy, unmatched) are a single ordered pass. Repeating an identical operation is not a meaningful retry.

## Decision
The cascade is one deterministic pass inside `reconciliation_node`. The bounded retry is a separate loop (`retry_decision_node` -> `investigation_node` -> `reconciliation_node`) that re-runs reconciliation with changed parameters, bounded by `MAX_RECONCILIATION_RETRIES` and no-progress detection through `result_hash`. A retry never auto-confirms a match. Human review is a routing outcome, not a retry. Downstream rules read only the latest attempt.

## Consequences
- On the supplied data the retry runs once and exits `NO_PROGRESS`.
- Each attempt is stored in `reconciliation_runs`, so the loop is auditable.
- Numeric defaults (windows, thresholds) are uncalibrated.

**Related:** `docs/LLD.md` section 5.
