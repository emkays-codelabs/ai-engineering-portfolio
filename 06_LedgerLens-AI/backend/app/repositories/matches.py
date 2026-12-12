"""Reconciliation attempts and matches. Downstream rules read only the latest attempt (LLD 5.4)."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import case, func, literal_column, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.domain.errors import NotFound, RuleViolation
from app.models import ReconciliationMatch, ReconciliationRun


def upsert_attempt(
    session: Session,
    *,
    run_id: uuid.UUID,
    attempt_no: int,
    strategy: str,
    parameters: dict[str, Any],
    result_hash: str,
    unresolved_count: int,
    outcome: str,
) -> int:
    """Create attempt `attempt_no` of a run, or confirm an identical replay; return its id.

    The cascade is deterministic, so a replay produces the same `result_hash` and parameters.
    A different result under the same attempt number is a defect and is rejected, never merged.
    Only the outcome may be refined (for example UNRESOLVED -> NO_PROGRESS).
    """
    existing = session.execute(
        select(ReconciliationRun).where(
            ReconciliationRun.run_id == run_id, ReconciliationRun.attempt_no == attempt_no
        )
    ).scalar_one_or_none()
    if existing is None:
        row = ReconciliationRun(
            run_id=run_id,
            attempt_no=attempt_no,
            strategy=strategy,
            parameters=parameters,
            result_hash=result_hash,
            unresolved_count=unresolved_count,
            outcome=outcome,
        )
        session.add(row)
        session.flush()
        return row.reconciliation_run_id
    if existing.result_hash.rstrip() != result_hash or existing.parameters != parameters:
        raise ValueError(f"attempt {attempt_no} was already recorded with a different result")
    existing.outcome = outcome
    existing.unresolved_count = unresolved_count
    session.flush()
    return existing.reconciliation_run_id


def upsert_match(
    session: Session,
    *,
    reconciliation_run_id: int,
    transaction_id: str,
    invoice_id: str | None,
    matched_amount: Decimal,
    match_type: str,
    confidence: Decimal,
    rationale: str,
    review_status: str = "NOT_REQUIRED",
) -> None:
    """One match per (attempt, transaction, invoice); a replay updates instead of duplicating."""
    values = {
        "reconciliation_run_id": reconciliation_run_id,
        "transaction_id": transaction_id,
        "invoice_id": invoice_id,
        "matched_amount": matched_amount,
        "match_type": match_type,
        "confidence": confidence,
        "rationale": rationale,
        "review_status": review_status,
    }
    stmt = pg_insert(ReconciliationMatch).values(**values)
    reviewed = ReconciliationMatch.review_status.in_(["ACCEPTED", "REJECTED"])
    stmt = stmt.on_conflict_do_update(
        index_elements=[
            ReconciliationMatch.reconciliation_run_id,
            ReconciliationMatch.transaction_id,
            func.coalesce(ReconciliationMatch.invoice_id, literal_column("''")),
        ],
        set_={
            **{
                k: case(
                    (reviewed, getattr(ReconciliationMatch, k)),
                    else_=v,
                )
                for k, v in values.items()
                if k
                not in ("reconciliation_run_id", "transaction_id", "invoice_id", "review_status")
            },
            # A reviewer's ACCEPTED/REJECTED decision survives any replay, and so does the
            # content the reviewer judged (type, amount, confidence, rationale).
            "review_status": case(
                (reviewed, ReconciliationMatch.review_status),
                else_=review_status,
            ),
        },
    )
    session.execute(stmt)


def latest_attempt_no(session: Session, run_id: uuid.UUID) -> int | None:
    return session.execute(
        select(func.max(ReconciliationRun.attempt_no)).where(ReconciliationRun.run_id == run_id)
    ).scalar_one()


def latest_matches(session: Session, run_id: uuid.UUID) -> list[ReconciliationMatch]:
    """Matches of the highest attempt only; earlier attempts are history and never summed."""
    latest = (
        select(ReconciliationRun.reconciliation_run_id)
        .where(ReconciliationRun.run_id == run_id)
        .order_by(ReconciliationRun.attempt_no.desc())
        .limit(1)
        .scalar_subquery()
    )
    stmt = (
        select(ReconciliationMatch)
        .where(ReconciliationMatch.reconciliation_run_id == latest)
        .order_by(ReconciliationMatch.transaction_id, ReconciliationMatch.match_id)
    )
    return list(session.execute(stmt).scalars())


def set_review_status(session: Session, match_id: int, status: str) -> ReconciliationMatch:
    """Record a human accept or reject of a PENDING match. A decided match is never rewritten."""
    if status not in {"ACCEPTED", "REJECTED"}:
        raise ValueError(f"invalid review status {status!r}")
    match = session.get(ReconciliationMatch, match_id)
    if match is None:
        raise NotFound(f"match {match_id} not found")
    if match.review_status != "PENDING":
        raise RuleViolation(
            f"match {match_id} is {match.review_status}; only PENDING can be decided"
        )
    match.review_status = status
    session.flush()
    return match


def get_latest_match(
    session: Session, run_id: uuid.UUID, match_id: int
) -> ReconciliationMatch | None:
    """The match, only if it belongs to the run's latest attempt."""
    return next((m for m in latest_matches(session, run_id) if m.match_id == match_id), None)


def pending_matches(session: Session, run_id: uuid.UUID) -> list[ReconciliationMatch]:
    return [m for m in latest_matches(session, run_id) if m.review_status == "PENDING"]
