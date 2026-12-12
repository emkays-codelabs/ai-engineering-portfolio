"""RECONEX: reconciliation (docs/LLD.md sections 3 and 5).

`reconcile` drives cycle 2: attempt 0 is the initial cascade; each further attempt changes the
parameters (`retry_params`) and stops on RESOLVED, EXHAUSTED or NO_PROGRESS. Human review is a
routing outcome decided later by the graph, never a retry. No LLM is involved, and nothing here
confirms a candidate match or writes an exception (SENTRIX and AUDITRA own those).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy.orm import Session

from app.domain.matching import MatchParams, retry_params
from app.domain.overpayment import invoice_positions
from app.repositories import invoices as invoice_repo
from app.repositories import matches as match_repo
from app.schemas.findings import InvoicePosition, MatchDecision
from app.tools.record_mapping import to_decisions, to_invoice
from app.tools.transaction_matching import AttemptResult, match_transactions


@dataclass
class ReconciliationSummary:
    attempts: list[AttemptResult] = field(default_factory=list)
    final_outcome: str = "RESOLVED"
    decisions: list[MatchDecision] = field(default_factory=list)  # latest attempt only
    positions: list[InvoicePosition] = field(default_factory=list)


def latest_decisions(session: Session, run_id: uuid.UUID) -> list[MatchDecision]:
    """Decisions of the highest attempt only (earlier attempts are history, never summed)."""
    return to_decisions(match_repo.latest_matches(session, run_id))


def positions_for_run(
    session: Session, run_id: uuid.UUID, tolerance: Decimal = Decimal("0.00")
) -> list[InvoicePosition]:
    invoices = [
        to_invoice(i, v) for i, v in invoice_repo.list_invoices_with_vendor(session, run_id)
    ]
    return invoice_positions(invoices, latest_decisions(session, run_id), tolerance)


def reconcile(
    session: Session,
    run_id: uuid.UUID,
    *,
    max_retries: int = 2,
    base: MatchParams | None = None,
    tolerance: Decimal = Decimal("0.00"),
) -> ReconciliationSummary:
    """Run attempts 0..max_retries until the loop stops; the caller owns the transaction."""
    if max_retries < 0:
        raise ValueError("max_retries must be >= 0")
    base = base or MatchParams()
    stored = match_repo.latest_attempt_no(session, run_id)
    if stored is not None and stored > max_retries:
        raise ValueError(
            f"run already has attempt {stored}; a smaller bound would corrupt its history"
        )
    summary = ReconciliationSummary()
    previous_hash: str | None = None
    for attempt_no in range(max_retries + 1):
        result = match_transactions(
            session,
            run_id,
            attempt_no,
            retry_params(attempt_no, base),
            previous_hash=previous_hash,
            max_retries=max_retries,
        )
        summary.attempts.append(result)
        previous_hash = result.result_hash
        if not result.retry:
            break
    summary.final_outcome = summary.attempts[-1].outcome
    summary.decisions = latest_decisions(session, run_id)
    summary.positions = positions_for_run(session, run_id, tolerance)
    return summary
