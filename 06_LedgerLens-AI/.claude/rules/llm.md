---
paths:
  - "backend/app/llm/**"
---

# LLM layer (CLAUDE.md section 6)

- Provider code stays behind `LLMClient` (`extract_fields`, `classify`, `rank_candidates`, `explain`).
  `FakeLLMClient` is deterministic and needs no network or key.
- EURI is optional. Confirmed only: OpenAI SDK, base URL `https://api.euron.one/api/v1/euri`, `EURI_API_KEY`,
  `images.generate`. Chat, vision input, PDF input, JSON mode, model ids, limits and pricing are UNVERIFIED
  (`docs/Final_Tech_Stack.md` section 5). `EuriLLMClient` exists only as a refusing stub (every method raises `CapabilityNotVerified`, no network call; ADR-14). Replace the refusals only after the six checklist items are verified and a new ADR supersedes ADR-14. Only `explain` output reaches a persisted record today; `extract_fields`, `classify` and `rank_candidates` have validators but no production caller yet.
- Every response passes Pydantic validation, `Decimal` arithmetic checks and source-evidence validation before it
  influences anything; failure raises `LLM_RESPONSE_INVALID`. Model output is untrusted.
- No image-generation or embedding models in the audit workflow. No RAG, vector search or embeddings in the MVP.
- Never hardcode or log an API key; use environment variables and `.env.example` placeholders.
