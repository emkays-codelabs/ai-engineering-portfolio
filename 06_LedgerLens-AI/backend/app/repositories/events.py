"""Workflow events: structured, append-only run history (no secrets, no document bodies)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import WorkflowEvent

STATUSES = {"STARTED", "SUCCEEDED", "FAILED", "RETRY_SCHEDULED", "INTERRUPTED", "RESUMED"}


def record_event(
    session: Session,
    *,
    run_id: uuid.UUID,
    node: str,
    status: str,
    detail: dict[str, Any] | None = None,
) -> WorkflowEvent:
    if status not in STATUSES:
        raise ValueError(f"invalid workflow event status {status!r}")
    event = WorkflowEvent(run_id=run_id, node=node, status=status, detail=detail or {})
    session.add(event)
    session.flush()
    return event


def list_events(session: Session, run_id: uuid.UUID) -> list[WorkflowEvent]:
    stmt = select(WorkflowEvent).where(WorkflowEvent.run_id == run_id)
    return list(session.execute(stmt.order_by(WorkflowEvent.event_id)).scalars())
