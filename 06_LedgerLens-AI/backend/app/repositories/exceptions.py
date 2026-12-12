"""Audit exceptions keyed by fingerprint. The system opens and updates; only a human resolves."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import AuditException, ExceptionHistory, ExceptionSource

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
