"""Tool `match_transactions` (docs/LLD.md section 12): ONE cascade pass, recorded as one attempt.

Reads the stored invoices and transactions, runs the deterministic cascade with the attempt's
parameters, and writes the attempt and its match rows. Re-running the same attempt on the same
data changes nothing. It never confirms a fuzzy candidate and never writes an exception.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from app.domain.matching import (
    MatchParams,
    decide_retry,
    result_hash,
    run_cascade,
    unresolved_set,
)
from app.repositories import invoices as invoice_repo
from app.repositories import matches as match_repo
from app.repositories import transactions as txn_repo
from app.schemas.findings import MatchDecision
from app.tools.database_loader import categorize_pending
from app.tools.record_mapping import to_invoice, to_transaction

STRATEGIES = {0: "INITIAL", 1: "WIDEN_DATE_WINDOW", 2: "WIDEN_WINDOW_AND_SIMILARITY"}


@dataclass(frozen=True)
class AttemptResult:
    attempt_no: int
    decisions: list[MatchDecision]
    unresolved: list[MatchDecision]
    result_hash: str
    retry: bool
    outcome: str


def _parameters(params: MatchParams) -> dict[str, object]:
    return {
        "date_window_days": params.date_window_days,
        "base_date_window_days": params.base_window,
        "fuzzy_min_similarity": str(params.fuzzy_min_similarity),
        "amount_tolerance": str(params.amount_tolerance),
    }


def match_transactions(
    session: Session,
    run_id: uuid.UUID,
    attempt_no: int,
    params: MatchParams,
    *,
    previous_hash: str | None,
    max_retries: int,
    min_confidence_auto: Decimal = Decimal("0.90"),
) -> AttemptResult:
    """Run the cascade over every stored transaction and persist attempt `attempt_no`."""
    categorize_pending(session)
    invoices = [
        to_invoice(i, vendor)
        for i, vendor in invoice_repo.list_invoices_with_vendor(session, run_id)
    ]
    transactions = [to_transaction(t) for t in txn_repo.list_transactions(session, run_id)]

    decisions = run_cascade(transactions, invoices, params)
    unresolved = unresolved_set(decisions, min_confidence_auto)
    digest = result_hash(unresolved)
    verdict = decide_retry(
        attempt_no=attempt_no,
        unresolved_count=len(unresolved),
        max_retries=max_retries,
        result_hash=digest,
        previous_hash=previous_hash,
    )
    attempt_id = match_repo.upsert_attempt(
        session,
        run_id=run_id,
        attempt_no=attempt_no,
        strategy=STRATEGIES.get(attempt_no, STRATEGIES[2]),
        parameters=_parameters(params),
        result_hash=digest,
        unresolved_count=len(unresolved),
        outcome=verdict.outcome,
    )
    for d in decisions:
        match_repo.upsert_match(
            session,
            reconciliation_run_id=attempt_id,
            transaction_id=d.transaction_id,
            invoice_id=d.invoice_id,
            matched_amount=d.matched_amount,
            match_type=d.match_type.value,
            confidence=d.confidence,
            rationale=d.rationale,
            review_status=d.review_status.value,
        )
    return AttemptResult(attempt_no, decisions, unresolved, digest, verdict.retry, verdict.outcome)
