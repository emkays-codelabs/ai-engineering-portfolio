"""Alembic environment (online mode only; no `--sql` offline mode, no autogenerate metadata).

The URL comes from `alembic_config()`; plain `alembic` falls back to Settings.
"""

from alembic import context
from sqlalchemy import create_engine, pool

config = context.config


def _url() -> str:
    url = config.get_main_option("sqlalchemy.url")
    if url:
        return url
    from app.config import get_settings  # only reached when run as plain `alembic`

    return get_settings().database_url.get_secret_value()


def run_migrations_online() -> None:
    engine = create_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_online()
