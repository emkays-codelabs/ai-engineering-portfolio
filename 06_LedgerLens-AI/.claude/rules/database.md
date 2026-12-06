---
paths:
  - "alembic/**"
  - "backend/app/repositories/**"
---

# PostgreSQL and migrations

- PostgreSQL only; no SQLite, `AUTOINCREMENT` or `PRAGMA`. Identity columns or sequences for generated keys.
- Alembic for every schema change; never edit an applied migration. The baseline mirrors `docs/LLD.md` Appendix A.
- Foreign keys, unique constraints and indexes are deliberate. Money columns are `NUMERIC(18,2)`.
- LangGraph checkpoint tables live in the separate `langgraph` schema and are library-managed.
- Seed values are preserved exactly (`docs/LLD.md` Appendix B). If source data looks inconsistent, report it.
- Multi-step writes use one transaction. Repositories are the only place SQL appears.
- Use a least-privilege role where practical. Never log credentials or document contents.
