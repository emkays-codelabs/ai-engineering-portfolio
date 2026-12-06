# ADR-04: PostgreSQL is the only application database; NUMERIC(18,2) and Decimal

**Status:** Accepted (owner approval, 06 December 2026) | **Date:** 06 December 2026

## Context
The supplied seed is SQLite-compatible and uses REAL money columns. The project rules require PostgreSQL and decimal-safe money.

## Decision
PostgreSQL is the only application database (SQLAlchemy 2, Alembic, psycopg 3). Money is `NUMERIC(18,2)` in the database and `Decimal` in Python; no binary floating point. The seed is ported with source values preserved. The test suite uses a real PostgreSQL test database, never SQLite.

## Consequences
- 17 tables, deliberate constraints, and idempotency keys and fingerprints (`docs/LLD.md` section 10).
- Local development needs Docker Compose PostgreSQL (host port 5433). The image tag `postgres:17` is provisional.
- The schema and seed were executed once on `postgres:17`; the Alembic baseline migration is not yet written.

**Related:** `CLAUDE.md` sections 3 and 5; `docs/LLD.md` Appendices A and B.
