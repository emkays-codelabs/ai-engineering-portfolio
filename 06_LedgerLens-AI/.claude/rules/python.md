---
paths:
  - "**/*.py"
---

# Python conventions

- Python 3.12.x (`requires-python = ">=3.12,<3.13"`, environment `.venv`). Dependency compatibility is **unverified**
  until the smoke test runs; do not claim it, and do not change the runtime silently. Ruff with line length 100 (`[tool.ruff]` in `pyproject.toml`, once it exists).
- Run everything through `uv run` and call tools as `uv run python -m pytest` and `uv run python -m ruff check .`
  (the plain script trampoline fails on some Windows paths). Add dependencies only with `uv add`.
- The code package is `backend/app/` (`module-root = "backend"` in `pyproject.toml`). Layers (`Project_Tree.md`): `cli` -> `services` -> `graph` -> `agents` -> `tools` ->
  `domain` / `repositories`. `domain/` imports no agents, graph or LLM code. SQL lives only in `repositories/`.
  Only `backend/app/config.py` reads the environment.
- Type hints everywhere; Pydantic 2 models at every boundary; structured logging; no module-level hidden state.
- Money is `Decimal` (never `float`), constructed from strings, and is `NUMERIC(18,2)` in PostgreSQL.
- Every LLM call goes through `LLMClient`; every tool is one of the eight in `docs/LLD.md` section 12.
  No payment, refund or ledger-mutation tool exists.
- New behaviour passes offline with `FakeLLMClient` (`LLM_ENABLED=false`).
