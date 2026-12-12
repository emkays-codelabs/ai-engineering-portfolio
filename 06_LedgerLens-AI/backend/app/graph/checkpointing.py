"""Lifecycle of the LangGraph checkpoint tables, kept in their own `langgraph` schema.

Checkpoint tables are library-managed and logically separate from business tables (CLAUDE.md
section 3). Setup is explicit and idempotent; dropping is destructive and never automatic.
The SQL itself lives in `repositories/checkpoint_admin.py`.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row

from app.repositories import checkpoint_admin

SCHEMA = checkpoint_admin.SCHEMA


def setup_checkpoint_schema(dsn: str) -> None:
    """Create the schema and the checkpoint tables (safe to repeat)."""
    checkpoint_admin.create_schema(dsn)
    with psycopg.connect(
        dsn, autocommit=True, row_factory=dict_row, options=f"-c search_path={SCHEMA}"
    ) as conn:
        PostgresSaver(conn).setup()


def checkpoint_tables(dsn: str) -> list[str]:
    return checkpoint_admin.list_tables(dsn)


def drop_checkpoint_schema(dsn: str, *, confirm: bool = False) -> None:
    """Destroy every checkpoint: all in-flight runs lose their resume point.

    Requires `confirm=True` so it can never be triggered by accident.
    """
    if not confirm:
        raise ValueError(
            "dropping the checkpoint schema deletes every resume point; pass confirm=True"
        )
    checkpoint_admin.drop_schema(dsn)


@contextmanager
def open_checkpointer(dsn: str) -> Iterator[PostgresSaver]:
    """A PostgreSQL checkpointer on its own connection, scoped to the `langgraph` schema."""
    with psycopg.connect(
        dsn, autocommit=True, row_factory=dict_row, options=f"-c search_path={SCHEMA}"
    ) as conn:
        yield PostgresSaver(conn)
