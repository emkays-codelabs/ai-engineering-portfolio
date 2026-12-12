"""Review decisions: append-only, reviewer identity required (docs/LLD.md section 13)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditException, ExceptionHistory, ReviewDecision

DECISIONS = {"APPROVE", "REJECT", "REQUEST_MORE_EVIDENCE", "CORRECT", "ABORT"}
ITEM_TYPES = {"EXCEPTION", "EXTRACTION_FAILURE", "MATCH_CANDIDATE"}


def append_decision(
    session: Session,
    *,
    run_id: uuid.UUID,
    review_item_type: str,
    decision: str,
    reviewer: str,
    exception_id: int | None = None,
    comment: str | None = None,
    payload: dict[str, Any] | None = None,
) -> ReviewDecision:
    """Record a human decision. Rows are never updated or deleted (a DB trigger enforces it).

    This records the decision only; it does not change an exception's status or any ledger data.
    """
    if not reviewer or not reviewer.strip():
        raise ValueError("reviewer name is required")
    if decision not in DECISIONS:
        raise ValueError(f"invalid decision {decision!r}")
    if review_item_type not in ITEM_TYPES:
        raise ValueError(f"invalid review item type {review_item_type!r}")
    if review_item_type == "EXCEPTION" and (
        exception_id is None or session.get(AuditException, exception_id) is None
    ):
        raise ValueError("an EXCEPTION decision needs an existing exception_id")
    reviewer = reviewer.strip()
    row = ReviewDecision(
        run_id=run_id,
        exception_id=exception_id,
        review_item_type=review_item_type,
        decision=decision,
        reviewer=reviewer,
        comment=comment,
        payload=payload or {},
    )
    session.add(row)
    if exception_id is not None:
        session.add(
            ExceptionHistory(
                exception_id=exception_id,
                event_type="DECISION_RECORDED",
                actor=reviewer,
                comment=f"{decision}: {comment}" if comment else decision,
                run_id=run_id,
            )
        )
    session.flush()
    return row


def list_decisions_for_exceptions(
    session: Session, exception_ids: list[int]
) -> list[ReviewDecision]:
    """Every recorded decision on these findings, from any run: a finding's status may come
    from a decision made in an earlier run, and the report must show it."""
    if not exception_ids:
        return []
    stmt = select(ReviewDecision).where(ReviewDecision.exception_id.in_(exception_ids))
    return list(session.execute(stmt.order_by(ReviewDecision.review_decision_id)).scalars())


def list_decisions(session: Session, run_id: uuid.UUID) -> list[ReviewDecision]:
    stmt = select(ReviewDecision).where(ReviewDecision.run_id == run_id)
    return list(session.execute(stmt.order_by(ReviewDecision.review_decision_id)).scalars())
