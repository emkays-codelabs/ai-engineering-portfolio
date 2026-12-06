# ADR-01: Deterministic financial computation is separated from LLM reasoning

**Status:** Accepted (owner approval, 06 December 2026) | **Date:** 06 December 2026

## Context
LedgerLens AI reconciles money. Model output can be wrong or manipulated by document text, and the assignment requires auditable, explainable findings.

## Decision
All arithmetic, matching, tax comparison and exception rules run in deterministic Python and SQL. An LLM may interpret ambiguous evidence and write explanations only. It never calculates, confirms a match, resolves an exception, approves a ledger change or chooses the next graph node. Every model output passes Pydantic, `Decimal` and source-evidence validation first.

## Consequences
- The whole pipeline completes with `LLM_ENABLED=false`; narratives fall back to templates.
- Financial logic lives in `backend/app/domain/`, not in prompts, and is unit-testable.
- LLM features are optional extras, never on the correctness path.

**Related:** `CLAUDE.md` sections 4 and 6; `docs/LLD.md` section 11; `docs/Final_Tech_Stack.md` section 5.4.
