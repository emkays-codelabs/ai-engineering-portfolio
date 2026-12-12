# ADR-14: EURI capabilities stay unverified; the adapter refuses and the system uses templates

**Status:** Accepted (Phase 09, 12 December 2026) | **Supersedes:** nothing (applies CLAUDE.md section 6 and `Final_Tech_Stack.md` section 5)

## Context
The only confirmed EURI facts are: OpenAI Python SDK, base URL `https://api.euron.one/api/v1/euri`, `EURI_API_KEY`, and `images.generate` with `euri-image-fast`. Chat completion, vision input format, PDF input, JSON mode, model ids, limits and pricing were not verified by official documentation or a controlled test in this work. A controlled test needs a real key, which the project does not read or store in source control.

## Decision
1. The project-owned `LLMClient` (`extract_fields`, `classify`, `rank_candidates`, `explain`) exists, with a deterministic `FakeLLMClient` (no network, no key) including deliberately invalid outputs.
2. `EuriLLMClient` is present but every method raises `CapabilityNotVerified`; it makes no network call. `extraction/vision.py` does the same. When `LLM_ENABLED=true` callers see the refusal and use templated text.
3. Every model response must pass `llm/validation.py` (schema, `Decimal` arithmetic, evidence search) before use; failure is `LLM_RESPONSE_INVALID`. Narrative text may cite only ids and numbers already in the stored finding. A model never confirms a match, resolves a finding or sets an amount.
4. Calls are logged by method, outcome and latency only (no prompts, page text, output or keys).
5. To integrate EURI later: verify the six checklist items, record the evidence in a new ADR that supersedes this one, then replace the refusals in `llm/euri.py`; the guardrails and tests already exist.

## Consequences
- The full workflow runs with no network and no credentials (T-20); a model can only reword findings, never change them (T-21).
- No EURI capability is claimed beyond the confirmed ones.

## Related
ADR-01, ADR-07; `backend/app/llm/`, `docs/Final_Tech_Stack.md` section 5.
