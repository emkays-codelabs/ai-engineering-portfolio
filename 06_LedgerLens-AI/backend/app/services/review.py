"""Human review: validate a decision, record it append-only, then apply its effect.

A decision changes workflow state only (an exception's status, a match's review status). It never
touches ledger data and never moves money (docs/LLD.md sections 4.2 and 6).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models import ReviewDecision
from app.repositories import exceptions as exception_repo
from app.repositories import matches as match_repo
from app.repositories import reviews as review_repo

_ALLOWED = {
    "EXCEPTION": {"APPROVE", "REJECT", "REQUEST_MORE_EVIDENCE", "ABORT"},
    "MATCH_CANDIDATE": {"APPROVE", "REJECT", "REQUEST_MORE_EVIDENCE", "ABORT"},
    "EXTRACTION_FAILURE": {"CORRECT", "ABORT"},
}


def submit_decision(
    session: Session,
    *,
    run_id: uuid.UUID,
    item_type: str,
    decision: str,
    reviewer: str,
    exception_id: int | None = None,
    match_id: int | None = None,
    comment: str | None = None,
    payload: dict[str, Any] | None = None,
) -> ReviewDecision:
    """Validate, record and apply one reviewer decision in the caller's transaction."""
    if decision not in _ALLOWED.get(item_type, set()):
        raise ValueError(f"decision {decision!r} is not valid for item type {item_type!r}")
    # Validate everything BEFORE appending: the decision log is permanent, so a decision that
    # cannot be applied must never be stored.
    needs_state = decision in {"APPROVE", "REJECT", "REQUEST_MORE_EVIDENCE"}
    if item_type == "MATCH_CANDIDATE":
        if match_id is None:
            raise ValueError("a MATCH_CANDIDATE decision needs a match_id")
        match = match_repo.get_latest_match(session, run_id, match_id)
        if match is None:
            raise ValueError(f"match {match_id} is not in the latest attempt of run {run_id}")
        if needs_state and match.review_status != "PENDING":
            raise ValueError(f"match {match_id} is {match.review_status}; not pending")
    if item_type == "EXCEPTION" and needs_state:
        exc = (
            exception_repo.get_exception(session, exception_id, lock=True) if exception_id else None
        )
        if exc is not None and exc.status != "UNDER_REVIEW":
            raise ValueError(f"exception {exception_id} is {exc.status}; not under review")
    body = dict(payload or {})
    if match_id is not None:
        body["match_id"] = match_id
    row = review_repo.append_decision(
        session,
        run_id=run_id,
        review_item_type=item_type,
        decision=decision,
        reviewer=reviewer,
        exception_id=exception_id,
        comment=comment,
        payload=body,
    )
    if item_type == "EXCEPTION":
        exception_repo.apply_decision(session, row)
    elif item_type == "MATCH_CANDIDATE" and decision in {"APPROVE", "REJECT"}:
        match_repo.set_review_status(
            session, match_id, "ACCEPTED" if decision == "APPROVE" else "REJECTED"
        )
    return row
