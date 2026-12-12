# ADR-16: EURI chat adapter (supersedes the "refuse everything" part of ADR-14)

Status: Accepted (owner instruction "use euri", 12 Dec 2026)

## Decision
`EuriLLMClient` calls the EURI gateway through the OpenAI SDK (`EURI_BASE_URL`, `EURI_API_KEY`)
for `explain` (euri-chat-smart), `classify` (euri-chat-fast) and `rank_candidates` (euri-reasoning).
It is active only when `LLM_ENABLED=true` and a key is set; otherwise it refuses and callers use
templated text. `extract_fields` (vision) still refuses: the vision input contract is unverified.

## Guardrails (unchanged)
- Output is parsed into typed Pydantic objects (`extra="forbid"`), then `llm.validation` checks ids,
  numbers and conclusions. Invalid output falls back to the deterministic text.
- Document text is sent as JSON data under a system prompt that says to ignore embedded instructions.
- No retries inside the adapter, no cost figures; token counts are kept only as the gateway reports them.
- Tests use an injected transport; no test needs a network or a key.

## Verification status
Chat compatibility against the live gateway is NOT yet confirmed: the controlled test call could not
run because no `EURI_API_KEY` was visible to the application. Until that call succeeds, treat
EURI chat as built but unverified in production; the deterministic fallback keeps reports correct.
