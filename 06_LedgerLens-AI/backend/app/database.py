"""Engine, session and Alembic helpers. All database access starts here.

URLs are passed in explicitly (from `config.Settings`); this module reads no environment.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

REPO_ROOT = Path(__file__).resolve().parents[2]


def create_db_engine(url: str) -> Engine:
    """Create a SQLAlchemy engine (psycopg 3). `pool_pre_ping` survives a restarted container."""
    return create_engine(url, pool_pre_ping=True)


@contextmanager
def session_scope(engine: Engine) -> Iterator[Session]:
    """One transaction: commit on success, roll back on any error (CLAUDE.md section 5)."""
    session = sessionmaker(engine, expire_on_commit=False)()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def alembic_config(url: str) -> Config:
    """Alembic config for `url`, independent of the current working directory."""
    cfg = Config(str(REPO_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def upgrade(url: str, revision: str = "head") -> None:
    command.upgrade(alembic_config(url), revision)


def downgrade(url: str, revision: str = "base") -> None:
    command.downgrade(alembic_config(url), revision)


def to_libpq_dsn(url: str) -> str:
    """Convert a SQLAlchemy URL (`postgresql+psycopg://`) to a plain libpq URL."""
    return url.replace("postgresql+psycopg://", "postgresql://", 1)
