"""Audit runs."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy import func, select, update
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


def claim_for_resume(session: Session, run_id: uuid.UUID) -> bool:
    """Atomically move WAITING_FOR_REVIEW to RUNNING. True for exactly one caller.

    The row update is the lock: a second API process (or a double click) sees zero rows changed.
    """
    result = session.execute(
        update(AuditRun)
        .where(AuditRun.run_id == run_id, AuditRun.status == "WAITING_FOR_REVIEW")
        .values(status="RUNNING")
    )
    return result.rowcount == 1


def release_resume_claim(session: Session, run_id: uuid.UUID) -> bool:
    """Put a claimed run back to WAITING_FOR_REVIEW after a transient fault (only if RUNNING)."""
    result = session.execute(
        update(AuditRun)
        .where(AuditRun.run_id == run_id, AuditRun.status == "RUNNING")
        .values(status="WAITING_FOR_REVIEW")
    )
    return result.rowcount == 1


def fail_unfinished_runs(session: Session) -> int:
    """Mark runs left CREATED or RUNNING as FAILED. Call only at startup of the single API
    process: no workflow of this process can be executing then (ADR-10). A run waiting for
    review is untouched; its checkpoint is durable."""
    result = session.execute(
        update(AuditRun)
        .where(AuditRun.status.in_(["CREATED", "RUNNING"]))
        .values(status="FAILED", completed_at=func.now())
    )
    return result.rowcount
