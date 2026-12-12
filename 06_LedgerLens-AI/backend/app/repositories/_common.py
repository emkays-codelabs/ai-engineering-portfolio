"""Shared idempotent-insert helper for source records keyed by `source_record_key`."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class InsertResult:
    inserted: int
    conflicts: list[str] = field(default_factory=list)  # keys whose stored content differs


def _differs(existing: Any, row: Mapping[str, Any], key: str) -> bool:
    """True when any supplied column differs from the stored row (a NULL stored hash is ignored)."""
    for name, value in row.items():
        if name == key:
            continue
        current = getattr(existing, name)
        if name in ("record_hash", "source_document_id") and current is None:
            continue  # a missing hash or document link is filled later, never a content change
        if isinstance(current, str):
            current = current.rstrip()  # CHAR(n) columns are space padded
        if current != value:
            return True
    return False


def find_conflicts(
    session: Session, model: Any, rows: Sequence[Mapping[str, Any]], key: str
) -> set[str]:
    """Keys of rows that collide with a stored row but are not the same record.

    A collision on any unique column (the key, the primary key, `bank_reference`, ...) is a
    conflict when the stored row has a different key or different content. This is checked on the
    content itself, so rows loaded without a `record_hash` (the seed) are still protected.
    """
    unique_cols = [c.name for c in model.__table__.columns if c.unique or c.primary_key]
    conflicts: set[str] = set()
    for col in unique_cols:
        values = [r[col] for r in rows if r.get(col) is not None]
        if not values:
            continue
        stored = session.execute(select(model).where(getattr(model, col).in_(values))).scalars()
        for existing in stored:
            for row in rows:
                if row.get(col) == getattr(existing, col) and (
                    getattr(existing, key) != row[key] or _differs(existing, row, key)
                ):
                    conflicts.add(row[key])
    return conflicts


def insert_idempotent(
    session: Session,
    model: Any,
    rows: Sequence[Mapping[str, Any]],
    key: str = "source_record_key",
    required: Sequence[str] = (),
) -> InsertResult:
    """Insert new rows; never overwrite. Colliding rows with different content are reported.

    `required` lists provenance columns (source file, page, key) that must be present: a record
    without evidence is rejected instead of inheriting a column default.
    """
    if not rows:
        return InsertResult(0)
    for row in rows:
        missing = [c for c in required if row.get(c) in (None, "")]
        if missing:
            raise ValueError(f"{model.__tablename__} row {row.get(key)!r} lacks {missing}")
    conflicts = find_conflicts(session, model, rows, key)
    fresh = [dict(r) for r in rows if r[key] not in conflicts]
    inserted = 0
    if fresh:
        # rowcount is -1 for multi-row inserts on psycopg; RETURNING gives the exact count.
        stmt = pg_insert(model).values(fresh).on_conflict_do_nothing()
        inserted = len(session.execute(stmt.returning(getattr(model, key))).all())
    return InsertResult(inserted, sorted(conflicts))
