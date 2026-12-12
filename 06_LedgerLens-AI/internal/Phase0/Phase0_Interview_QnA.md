# Phase 0 Interview Q&A: Foundation

**Q1. Why uv?** One tool for the virtual environment, locked dependencies (`uv.lock`) and running commands (`uv run python -m pytest`).

**Q2. Why pin Python to 3.12?** `requires-python = ">=3.12,<3.13"`. It is a target, not a compatibility claim; an ad hoc smoke test on 3.12.12 passed for imports, `Decimal`, Alembic and the PostgreSQL checkpointer.

**Q3. Why one `config.py` for the environment?** A single place to read settings, no hidden lookups, and secrets stay in `.env`.

**Q4. Why a separate `_test` database?** Tests drop and rebuild schemas. A name guard refuses to run on anything else.

**Q5. What did Phase 0 not claim?** EURI chat, vision and PDF capabilities were left unverified, and no integration is built on them.
