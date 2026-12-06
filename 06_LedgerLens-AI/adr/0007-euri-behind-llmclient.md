# ADR-07: The EURI provider sits behind LLMClient; unverified capabilities are not integrated

**Status:** Accepted (owner approval, 06 December 2026) | **Date:** 06 December 2026

## Context
EURI (Euron's API gateway) is the intended provider. Only the OpenAI SDK usage, base URL `https://api.euron.one/api/v1/euri`, `EURI_API_KEY` and `images.generate` are confirmed, and only from a user-supplied example. Chat, vision input, PDF input, JSON mode, model ids, limits and pricing are unverified.

## Decision
Provider code stays behind a project-owned `LLMClient` interface with a deterministic `FakeLLMClient` for all tests. `EuriLLMClient` is written only after the six verification items in `docs/Final_Tech_Stack.md` section 5.5 are checked against an authoritative source. EURI Vision is used only for scanned pages, and is off by default. Embedding and image-generation models are not used.

## Consequences
- Tests need no network or API key.
- Writing `EuriLLMClient` is blocked until the EURI verification checklist is done.
- If a capability stays unverified, it stays disabled.

**Related:** `CLAUDE.md` section 6; `docs/Final_Tech_Stack.md` section 5.
