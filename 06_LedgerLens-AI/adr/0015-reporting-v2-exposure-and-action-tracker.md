# ADR-15: Reporting v2 — exposure model, XLSX, AI interpretation and a finding-action tracker

**Status:** Accepted (12 December 2026, owner: "finalise docs, plan and task tracker and proceed") | **Supersedes:** nothing. Extends ADR-10 and ADR-14; applies ADR-01, ADR-03 and ADR-04.

## Context
The PDF report is a plain list, there is no XLSX, finding amounts cannot be added safely (one underlying overpayment appears as both `OVERPAYMENT` and `DUPLICATE_PAYMENT_CANDIDATE`), and nothing records who must do what about a finding. The baseline BRD/PRD/LLD describe a CLI-first MVP; ADR-10 already authorises the API and web app, so this ADR adds capabilities inside that scope, not a new scope. BRD and PRD stay frozen.

## Decision
1. **Exposure is computed from underlying records, never by summing `audit_exceptions.amount`.** A pure module `domain/exposure.py` returns separate categories (overpayment surplus, duplicate-candidate amount, outstanding invoice balance, unmatched bank debit, tax variance) with the transaction and invoice ids behind each figure, an explicit overlap list, and both the gross finding sum and the de-duplicated figures. Heterogeneous categories are never added into one total. Formulas are in `docs/plans/PART_A_DESIGN.md`.
2. **Reports** (PDF, XLSX, existing CSV) render one `ReportData` contract. CSV columns stay unchanged. XLSX uses `openpyxl` (one new dependency). Generating a report never changes a run or finding status.
3. **AI interpretation** is an optional, schema-validated `LLMClient` capability; every finding id, transaction id and number it cites must exist in `ReportData`. Off, failing or invalid means a deterministic interpretation. Facts and AI text are labelled separately. EURI stays unverified (ADR-14).
4. **Finding actions.** Migration 0004 adds `finding_actions` plus an append-only `finding_action_events`. Action status is independent of exception status: completing an action never resolves a finding, and resolving a finding never completes an action. Owners, due dates and required evidence are entered by a reviewer; the system never invents them, and reports print "Not assigned" or "Not recorded". Recommendations stay in code and reports; they are not stored as actions.
5. **EURI is the only LLM provider** (owner instruction, 12 Dec 2026). All optional model text goes through `LLMClient`; no other provider or SDK is added. Planned allocation: `euri-chat-smart` for report interpretation, `euri-chat-fast` for light classification, `euri-reasoning` for investigation help, `euri-vision` only when enabled and verified. Real calls stay blocked until the endpoint, authentication, model ids, payloads and structured-output support are verified (ADR-14); `LLM_ENABLED=false` stays the default and the deterministic report is complete without a model. Token usage is recorded only where the gateway returns it; no cost is estimated. EURI's `gemini-embedding-2` embedding model is **not used**: embeddings, RAG and vector search remain out of scope (CLAUDE.md section 11).
6. Six agents and 14 nodes are unchanged; no new agent; reporting stays a service.

## Consequences
- One new dependency (`openpyxl`), one migration (0004), one artifact type (`XLSX`), new API routes for actions and the XLSX download, and a small action form in the UI.
- Reports can show gross versus de-duplicated figures, so a reader cannot mistake a sum of findings for a loss.
- Part B (metrics) and Part C (NLP/ML) need their own ADRs and approvals.

## Related
ADR-01, ADR-03, ADR-04, ADR-10, ADR-12, ADR-14; `docs/plans/PART_A_DESIGN.md`; `docs/LLD.md` sections 6 and 14.
