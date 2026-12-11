"""Shared PostgreSQL fixtures: a freshly migrated `*_test` database per test module."""

from __future__ import annotations

import psycopg
import pytest

from app import database
from app.graph import checkpointing
from app.repositories import seed


@pytest.fixture(scope="module")
def url(test_dsn: str) -> str:
    return test_dsn.replace("postgresql://", "postgresql+psycopg://", 1)


@pytest.fixture(scope="module")
def engine(url: str, test_dsn: str):
    """Fresh, migrated test database. Guarded by the `_test` name check in `test_dsn`."""
    with psycopg.connect(test_dsn, autocommit=True) as conn:
        conn.execute("DROP SCHEMA IF EXISTS public CASCADE")
        conn.execute("CREATE SCHEMA public")
        conn.execute(f"DROP SCHEMA IF EXISTS {checkpointing.SCHEMA} CASCADE")
    database.upgrade(url)
    eng = database.create_db_engine(url)
    yield eng
    eng.dispose()


@pytest.fixture
def seeded(engine):
    """The supplied seed, committed once (idempotent). Tests never seed inside a rollback."""
    with database.session_scope(engine) as s:
        return seed.load_seed(s)
