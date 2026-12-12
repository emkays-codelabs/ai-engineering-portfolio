"""Audit exceptions keyed by fingerprint. The system opens and updates; only a human resolves."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.domain.errors import NotFound, RuleViolation
from app.models import AuditException, ExceptionHistory, ExceptionSource, ReviewDecision

_CLOSED = {"RESOLVED", "DISMISSED"}


def upsert_exception(
    session: Session,
    *,
    fingerprint: str,
    exception_type: str,
    severity: str,
    explanation: str,
    run_id: uuid.UUID,
    sources: Sequence[tuple[str, str, str]],  # (source_type, source_id, role)
    amount: Decimal | None = None,
    related_transaction_id: str | None = None,
    related_invoice_id: str | None = None,
    evidence: dict[str, Any] | None = None,
) -> tuple[AuditException, bool]:
    """Insert a finding or refresh an existing one; returns `(exception, created)`.

    A repeat updates `last_seen_run_id` and `evidence` only. Status is never changed here: a
    resolved finding is not reopened, a RECURRENCE_FLAGGED history row is appended instead.
    """
    created_id = session.execute(
        pg_insert(AuditException)
        .values(
            fingerprint=fingerprint,
            exception_type=exception_type,
            severity=severity,
            explanation=explanation,
            amount=amount,
            related_transaction_id=related_transaction_id,
            related_invoice_id=related_invoice_id,
            evidence=evidence or {},
            first_seen_run_id=run_id,
            last_seen_run_id=run_id,
        )
        .on_conflict_do_nothing(index_elements=["fingerprint"])
        .returning(AuditException.exception_id)
    ).scalar_one_or_none()

    if created_id is not None:
        for source_type, source_id, role in sources:
            session.execute(
                pg_insert(ExceptionSource)
                .values(
                    exception_id=created_id, source_type=source_type, source_id=source_id, role=role
                )
                .on_conflict_do_nothing()
            )
        session.add(
            ExceptionHistory(
                exception_id=created_id, event_type="DETECTED", actor="system", run_id=run_id
            )
        )
        session.flush()
        return session.get(AuditException, created_id), True  # type: ignore[return-value]

    existing = session.execute(
        select(AuditException).where(AuditException.fingerprint == fingerprint)
    ).scalar_one()
    if existing.last_seen_run_id == run_id:
        return existing, False  # replay inside the same run: nothing to record twice
    existing.last_seen_run_id = run_id
    if existing.status not in _CLOSED:
        # Only open findings are refreshed: a human decision and the facts behind it are never
        # rewritten. A changed severity or amount (a new reversal, a third payment) shows here.
        existing.severity = severity
        existing.amount = amount
        existing.explanation = explanation
        if evidence:
            existing.evidence = evidence
    existing.updated_at = func.now()
    event = "RECURRENCE_FLAGGED" if existing.status in _CLOSED else "EVIDENCE_UPDATED"
    session.add(
        ExceptionHistory(
            exception_id=existing.exception_id, event_type=event, actor="system", run_id=run_id
        )
    )
    session.flush()
    return existing, False


def get_exception(
    session: Session, exception_id: int, *, lock: bool = False
) -> AuditException | None:
    """Fetch a finding; `lock=True` takes a row lock so two reviewers cannot both decide it."""
    stmt = select(AuditException).where(AuditException.exception_id == exception_id)
    if lock:
        stmt = stmt.with_for_update()
    return session.execute(stmt).scalar_one_or_none()


def get_by_fingerprint(session: Session, fingerprint: str) -> AuditException | None:
    return session.execute(
        select(AuditException).where(AuditException.fingerprint == fingerprint)
    ).scalar_one_or_none()


def list_exceptions(session: Session) -> list[AuditException]:
    return list(
        session.execute(select(AuditException).order_by(AuditException.exception_id)).scalars()
    )


def list_sources(session: Session, exception_id: int) -> list[ExceptionSource]:
    stmt = select(ExceptionSource).where(ExceptionSource.exception_id == exception_id)
    return list(
        session.execute(
            stmt.order_by(ExceptionSource.source_type, ExceptionSource.source_id)
        ).scalars()
    )


def list_exceptions_for_run(session: Session, run_id: uuid.UUID) -> list[AuditException]:
    """Findings a run detected or re-confirmed (from history, so a later run does not hide them)."""
    seen = select(ExceptionHistory.exception_id).where(
        ExceptionHistory.run_id == run_id,
        ExceptionHistory.event_type.in_(["DETECTED", "EVIDENCE_UPDATED", "RECURRENCE_FLAGGED"]),
    )
    stmt = select(AuditException).where(AuditException.exception_id.in_(seen))
    return list(session.execute(stmt.order_by(AuditException.exception_id)).scalars())


def _transition(
    session: Session,
    exc: AuditException,
    to_status: str,
    *,
    event: str,
    actor: str,
    run_id: uuid.UUID,
    comment: str | None = None,
) -> None:
    session.add(
        ExceptionHistory(
            exception_id=exc.exception_id,
            event_type=event,
            from_status=exc.status,
            to_status=to_status,
            actor=actor,
            comment=comment,
            run_id=run_id,
        )
    )
    exc.status = to_status
    exc.updated_at = func.now()
    session.flush()


def queue_for_review(session: Session, exception_id: int, run_id: uuid.UUID) -> bool:
    """System action OPEN -> UNDER_REVIEW. Returns False when the finding is not OPEN."""
    exc = get_exception(session, exception_id, lock=True)
    if exc is None:
        raise NotFound(f"exception {exception_id} not found")
    if exc.status != "OPEN":
        return False
    _transition(session, exc, "UNDER_REVIEW", event="STATUS_CHANGED", actor="system", run_id=run_id)
    return True


# Only a recorded human decision moves a finding out of review (docs/LLD.md section 6).
_DECISION_TARGET = {"APPROVE": "RESOLVED", "REJECT": "DISMISSED", "REQUEST_MORE_EVIDENCE": "OPEN"}


def apply_decision(session: Session, decision: ReviewDecision) -> AuditException | None:
    """Move the finding that a stored decision names; the decision row is the only authority."""
    if decision.exception_id is None or decision.decision not in _DECISION_TARGET:
        return None
    exc = get_exception(session, decision.exception_id, lock=True)
    if exc is None:
        raise NotFound(f"exception {decision.exception_id} not found")
    if exc.status != "UNDER_REVIEW":
        raise RuleViolation(
            f"exception {exc.exception_id} is {exc.status}; only UNDER_REVIEW can be decided"
        )
    _transition(
        session,
        exc,
        _DECISION_TARGET[decision.decision],
        event="STATUS_CHANGED",
        actor=decision.reviewer,
        run_id=decision.run_id,
        comment=decision.comment,
    )
    return exc
