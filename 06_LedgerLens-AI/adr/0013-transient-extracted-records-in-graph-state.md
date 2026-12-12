# ADR-13: Not-yet-loaded extraction output is kept in graph state

**Status:** Accepted (Phase 08, 12 December 2026) | **Supersedes:** nothing (refines `LLD.md` section 3 "Graph state")

## Context
`LLD.md` section 3 says state holds identifiers, counters, hashes and statuses, and that PostgreSQL holds the records. Between `extraction_node` and `database_load_node` the extracted records exist only in memory. A run that routes to `human_review_node` for an extraction failure must resume in a new process, possibly with human-corrected records, without re-reading the files in a way that discards the correction.

## Decision
1. The graph state carries `extracted`: the validated-in-progress statement header, transactions and invoices as JSON (money as decimal strings), plus parser issues. It exists only until `database_load_node` succeeds; PostgreSQL is the source of financial truth from then on.
2. A human correction replaces `extracted` (after the same Pydantic validation, `services/review._check_corrections`). It still passes `validation_node` (totals, balance) before anything is loaded. Nothing enters the database unvalidated.
3. The state also carries `files` (paths), `decisions_consumed`, `issue_signature` and `progress`, which `LLD.md` section 3 now lists.
4. Checkpoint rows therefore contain document data. They live in the `langgraph` schema of the same local database, with the same access as the business tables. Encrypting the database is out of MVP scope; logs never print this state.

## Consequences
- Resume after a restart needs no re-extraction and cannot overwrite a correction.
- Checkpoint size grows with the document (small for the MVP).
- Clearing `extracted` after load is a possible later hardening (item not closed).

## Related
ADR-06 (checkpointing), `backend/app/graph/state.py`, `backend/app/graph/nodes.py`.
