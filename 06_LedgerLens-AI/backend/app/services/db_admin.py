"""Database administration for the CLI and later the API: migrate, checkpoints, seed."""

from __future__ import annotations

from app.database import create_db_engine, session_scope, to_libpq_dsn, upgrade
from app.graph.checkpointing import setup_checkpoint_schema
from app.repositories.seed import load_seed


def upgrade_database(url: str) -> None:
    """Apply Alembic migrations, then create the checkpoint tables (both idempotent)."""
    upgrade(url)
    setup_checkpoint_schema(to_libpq_dsn(url))


def seed_database(url: str) -> dict[str, int]:
    engine = create_db_engine(url)
    try:
        with session_scope(engine) as session:
            return load_seed(session)
    finally:
        engine.dispose()
