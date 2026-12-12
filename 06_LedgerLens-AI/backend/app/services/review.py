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
from app.repositories import runs as run_repo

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
    run = run_repo.get_run(session, run_id)
    if run is None:
        raise ValueError(f"run {run_id} not found")
    if item_type == "EXTRACTION_FAILURE" and run.status != "WAITING_FOR_REVIEW":
        raise ValueError(f"run {run_id} is {run.status}; no extraction review is pending")
    if (
        item_type == "EXCEPTION"
        and exception_id is not None
        and exception_id
        not in {e.exception_id for e in exception_repo.list_exceptions_for_run(session, run_id)}
    ):
        raise ValueError(f"exception {exception_id} was not found in run {run_id}")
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
    if item_type == "EXTRACTION_FAILURE" and decision == "CORRECT":
        _check_corrections(body)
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


def _check_corrections(payload: dict[str, Any]) -> None:
    """A correction is stored only if every record passes the same schema as extracted ones."""
    from pydantic import ValidationError

    from app.schemas.records import BankTransaction, Invoice, StatementHeader

    if "statement" not in payload and "invoices" not in payload:
        raise ValueError("a CORRECT decision needs corrected `statement` or `invoices` records")
    try:
        statement = payload.get("statement")
        if statement is not None:
            StatementHeader.model_validate(statement["header"])
            for t in statement["transactions"]:
                BankTransaction.model_validate(t)
        for i in payload.get("invoices", []):
            Invoice.model_validate(i)
    except (ValidationError, KeyError, TypeError) as exc:
        raise ValueError(f"corrected records are invalid: {type(exc).__name__}") from exc


def list_review_items(session: Session, run_id: uuid.UUID) -> list[dict[str, Any]]:
    """What a reviewer can decide now: findings under review and pending match candidates."""
    items: list[dict[str, Any]] = [
        {
            "item": f"EXCEPTION:{e.exception_id}",
            "type": e.exception_type,
            "severity": e.severity,
            "amount": None if e.amount is None else f"{e.amount:.2f}",
            "status": e.status,
        }
        for e in exception_repo.list_exceptions_for_run(session, run_id)
        if e.status == "UNDER_REVIEW"
    ]
    items += [
        {"item": f"MATCH_CANDIDATE:{m.match_id}", "type": m.match_type, "status": m.review_status,
         "amount": f"{m.matched_amount:.2f}"}
        for m in match_repo.pending_matches(session, run_id)
    ]  # fmt: skip
    return items
