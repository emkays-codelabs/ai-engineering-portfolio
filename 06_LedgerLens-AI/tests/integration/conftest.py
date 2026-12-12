"""Shared PostgreSQL fixtures: a freshly migrated `*_test` database per test module."""

from __future__ import annotations

import psycopg
import pytest
from sqlalchemy.orm import Session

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


@pytest.fixture
def session(engine, seeded):
    """A session whose work is rolled back, so tests do not leak rows into each other."""
    with engine.connect() as conn:
        outer = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        yield s
        s.close()
        outer.rollback()


@pytest.fixture
def bare_session(engine):
    """Like `session` but without the seed: for tests that load their own records."""
    with engine.connect() as conn:
        outer = conn.begin()
        s = Session(bind=conn, join_transaction_mode="create_savepoint")
        yield s
        s.close()
        outer.rollback()


@pytest.fixture
def dsn(test_dsn):
    return test_dsn


@pytest.fixture
def fresh(engine, dsn, tmp_path):
    """Empty business tables for the test; returns a context factory (reference data defaults to
    the supplied seed values)."""
    from graph_support import make_context, reset_db

    from app.graph.checkpointing import setup_checkpoint_schema

    reset_db(engine)
    setup_checkpoint_schema(dsn)
    return lambda **kw: make_context(engine, tmp_path / "reports", **kw)
