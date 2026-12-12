"""Finding actions (ADR-15). Every change appends an event; the event table is append-only."""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditException, FindingAction, FindingActionEvent

STATUSES = (
    "NOT_STARTED", "IN_PROGRESS", "WAITING_FOR_EVIDENCE", "AWAITING_APPROVAL",
    "BLOCKED", "COMPLETED", "CANCELLED", "NOT_APPLICABLE",
)  # fmt: skip


def _event(session: Session, action: FindingAction, **fields: str | None) -> None:
    session.add(FindingActionEvent(action_id=action.action_id, **fields))


def create_action(
    session: Session,
    *,
    exception_id: int,
    description: str,
    actor: str,
    owner: str | None = None,
    owner_role: str | None = None,
    required_evidence: str | None = None,
    due_date: date | None = None,
) -> FindingAction:
    action = FindingAction(
        exception_id=exception_id, action_description=description, owner=owner,
        owner_role=owner_role, required_evidence=required_evidence, due_date=due_date,
        status="NOT_STARTED", created_by=actor, updated_by=actor,
    )  # fmt: skip
    session.add(action)
    session.flush()
    _event(session, action, event_type="CREATED", to_status="NOT_STARTED", actor=actor)
    return action


def get_action(session: Session, action_id: int) -> FindingAction | None:
    return session.get(FindingAction, action_id)


def exception_exists(session: Session, exception_id: int) -> bool:
    return session.get(AuditException, exception_id) is not None


def update_action(
    session: Session,
    action: FindingAction,
    *,
    actor: str,
    comment: str | None = None,
    status: str | None = None,
    changes: dict[str, str | date | None] | None = None,
) -> FindingAction:
    """Apply a status change and/or field changes, each with its own event."""
    if status is not None and status != action.status:
        before = action.status
        action.status = status
        _event(session, action, event_type="STATUS_CHANGED", from_status=before,
               to_status=status, actor=actor, comment=comment)  # fmt: skip
    if changes:
        for name, value in changes.items():
            setattr(action, name, value)
        _event(session, action, event_type="UPDATED", actor=actor,
               comment=comment or ", ".join(sorted(changes)))  # fmt: skip
    action.updated_by = actor
    action.updated_at = func.now()
    session.flush()
    return action


def list_actions_for_run(session: Session, exception_ids: list[int]) -> list[FindingAction]:
    if not exception_ids:
        return []
    stmt = select(FindingAction).where(FindingAction.exception_id.in_(exception_ids))
    return list(session.execute(stmt.order_by(FindingAction.action_id)).scalars())


def list_events(session: Session, action_id: int) -> list[FindingActionEvent]:
    stmt = select(FindingActionEvent).where(FindingActionEvent.action_id == action_id)
    return list(session.execute(stmt.order_by(FindingActionEvent.event_id)).scalars())
