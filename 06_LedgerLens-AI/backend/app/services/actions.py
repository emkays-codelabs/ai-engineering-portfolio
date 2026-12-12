"""Finding actions: validated create and update. Never touches a finding's status (ADR-15)."""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.domain.errors import NotFound, RuleViolation
from app.models import FindingAction
from app.repositories import actions as repo

_FIELDS = ("action_description", "owner", "owner_role", "required_evidence", "due_date")


def _clean(value: str | None) -> str | None:
    value = (value or "").strip()
    return value or None  # blank means "not recorded", never an invented value


def _actor(actor: str) -> str:
    if not actor or not actor.strip():
        raise RuleViolation("the person recording the action must be named")
    return actor.strip()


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
    if not repo.exception_exists(session, exception_id):
        raise NotFound(f"finding {exception_id} not found")
    text = _clean(description)
    if text is None:
        raise RuleViolation("an action needs a description")
    return repo.create_action(
        session, exception_id=exception_id, description=text, actor=_actor(actor),
        owner=_clean(owner), owner_role=_clean(owner_role),
        required_evidence=_clean(required_evidence), due_date=due_date,
    )  # fmt: skip


def update_action(
    session: Session,
    action_id: int,
    *,
    actor: str,
    status: str | None = None,
    comment: str | None = None,
    **fields: str | date | None,
) -> FindingAction:
    action = repo.get_action(session, action_id)
    if action is None:
        raise NotFound(f"action {action_id} not found")
    who = _actor(actor)
    if status is not None and status not in repo.STATUSES:
        raise RuleViolation(f"status must be one of {', '.join(repo.STATUSES)}")
    unknown = set(fields) - set(_FIELDS)
    if unknown:
        raise RuleViolation(f"cannot change {', '.join(sorted(unknown))}")
    changes: dict[str, str | date | None] = {}
    for name, value in fields.items():
        new = value if isinstance(value, date) or value is None else _clean(str(value))
        if name == "action_description" and new is None:
            raise RuleViolation("an action needs a description")
        if new != getattr(action, name):
            changes[name] = new
    return repo.update_action(
        session, action, actor=who, comment=_clean(comment), status=status, changes=changes
    )
