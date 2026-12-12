# Phase 9: Infrastructure Evolution

No new container, port or dependency at runtime. No outbound network call is made by the code in this phase.

```mermaid
flowchart LR
  App["Python process"] -->|"127.0.0.1:5433"| PG[(ledgerlens-postgres)]
  App -. "NOT called: unverified" .-> EURI["api.euron.one/api/v1/euri"]
  ENV["EURI_API_KEY (env only)"] -. "never read in this phase" .-> App
```

Wiring: `LLM_ENABLED` (default false) is read only in `config.py`; `build_llm_client(settings)` returns `None` when it is false. When it is true the client is the logged, refusing EURI adapter, so behaviour is identical to disabled. `EURI_API_KEY` and `EURI_VISION_ENABLED` remain placeholders in `.env.example`. Tests use `FakeLLMClient` and need neither network nor key.
