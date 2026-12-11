"""Shared fixtures. Database tests use the PostgreSQL test database, never SQLite."""

from __future__ import annotations

import pytest
from sqlalchemy.engine import make_url

from app.config import get_settings


def psycopg_dsn(url: str) -> str:
    """Convert a SQLAlchemy URL (`postgresql+psycopg://`) to a plain libpq URL."""
    return url.replace("postgresql+psycopg://", "postgresql://", 1)


@pytest.fixture(scope="session")
def test_dsn() -> str:
    """libpq DSN of `ledgerlens_test`; skips the test if it is not configured."""
    get_settings.cache_clear()
    try:
        settings = get_settings()
    except Exception as exc:  # missing DATABASE_URL
        pytest.skip(f"settings not available: {type(exc).__name__}")
    if settings.test_database_url is None:
        pytest.skip("TEST_DATABASE_URL is not set")
    url = settings.test_database_url.get_secret_value()
    database_name = make_url(url).database or ""
    if not database_name.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must point at a database whose name ends in _test")
    return psycopg_dsn(url)


@pytest.fixture(autouse=True)
def _fresh_settings():
    """Settings are cached per process; clear around every test."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
