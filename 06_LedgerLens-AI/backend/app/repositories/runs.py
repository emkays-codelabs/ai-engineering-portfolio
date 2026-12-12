"""Audit runs."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditRun

_TERMINAL = {"COMPLETED", "COMPLETED_WITH_OPEN_ITEMS", "FAILED"}


def create_run(
    session: Session,
    *,
    period_start: date,
    period_end: date,
    input_fingerprint: str,
    config_hash: str,
) -> AuditRun:
    run_id = uuid.uuid4()
    run = AuditRun(
        run_id=run_id,
        thread_id=str(run_id),  # LangGraph thread id = run id
        period_start=period_start,
        period_end=period_end,
        input_fingerprint=input_fingerprint,
        config_hash=config_hash,
    )
    session.add(run)
    session.flush()
    return run


def list_runs(session: Session, limit: int = 100) -> list[AuditRun]:
    stmt = select(AuditRun).order_by(AuditRun.created_at.desc()).limit(limit)
    return list(session.execute(stmt).scalars())


def get_run(session: Session, run_id: uuid.UUID) -> AuditRun | None:
    return session.get(AuditRun, run_id)


def find_completed_run(session: Session, input_fingerprint: str) -> AuditRun | None:
    """Return the existing finished run for the same inputs (unless the caller forces a new one)."""
    stmt = (
        select(AuditRun)
        .where(
            AuditRun.input_fingerprint == input_fingerprint,
            AuditRun.status.in_(["COMPLETED", "COMPLETED_WITH_OPEN_ITEMS"]),
        )
        .order_by(AuditRun.created_at.desc())
        .limit(1)
    )
    return session.execute(stmt).scalar_one_or_none()


def set_status(session: Session, run_id: uuid.UUID, status: str) -> AuditRun:
    run = session.get(AuditRun, run_id)
    if run is None:
        raise LookupError(f"audit run {run_id} not found")
    if run.status in _TERMINAL and status != run.status:
        raise ValueError(f"run {run_id} is {run.status}; a finished run cannot change status")
    run.status = status
    run.completed_at = func.now() if status in _TERMINAL else None
    session.flush()
    return run
