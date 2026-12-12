"""SENTRIX: fraud and anomaly analysis (docs/LLD.md sections 3, 6, 7).

Reads only the latest reconciliation attempt and writes exceptions through the repository with a
stable fingerprint, so a rerun never duplicates a finding. It opens findings; only a human
resolves or dismisses them. It never edits a source record and never uses an LLM to decide.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.agents.reconex import latest_decisions, positions_for_run
from app.domain.anomalies import detect_findings
from app.domain.duplicates import DuplicateParams
from app.domain.idempotency import exception_fingerprint
from app.models import AuditException
from app.repositories import exceptions as exception_repo
from app.repositories import invoices as invoice_repo
from app.repositories import transactions as txn_repo
from app.schemas.findings import ExceptionFinding
from app.tools.duplicate_detection import detect_duplicate_payments
from app.tools.record_mapping import to_invoice, to_transaction


@dataclass
class SentrixResult:
    findings: list[ExceptionFinding] = field(default_factory=list)
    exceptions: list[AuditException] = field(default_factory=list)
    created: int = 0


def finding_fingerprint(finding: ExceptionFinding, period_start: date, period_end: date) -> str:
    return exception_fingerprint(
        finding.exception_type.value,
        finding.fingerprint_ids,
        period_start,
        period_end,
    )


def persist_findings(
    session: Session,
    run_id: uuid.UUID,
    period_start: date,
    period_end: date,
    findings: list[ExceptionFinding],
) -> SentrixResult:
    """Upsert each finding by fingerprint. Existing status is never changed here."""
    result = SentrixResult(findings=list(findings))
    for f in findings:
        exc, created = exception_repo.upsert_exception(
            session,
            fingerprint=finding_fingerprint(f, period_start, period_end),
            exception_type=f.exception_type.value,
            severity=f.severity.value,
            explanation=f.explanation,
            run_id=run_id,
            sources=[(s.source_type, s.source_id, s.role) for s in f.sources],
            amount=f.amount,
            related_transaction_id=f.related_transaction_id,
            related_invoice_id=f.related_invoice_id,
            evidence=f.evidence,
        )
        result.exceptions.append(exc)
        result.created += int(created)
    return result


def analyze(
    session: Session,
    run_id: uuid.UUID,
    period_start: date,
    period_end: date,
    *,
    duplicate_params: DuplicateParams | None = None,
    unusual_multiple: int = 5,
    tolerance: Decimal = Decimal("0.00"),
) -> SentrixResult:
    """Detect and persist SENTRIX findings for the latest reconciliation attempt of a run."""
    invoices = [
        to_invoice(i, v) for i, v in invoice_repo.list_invoices_with_vendor(session, run_id)
    ]
    transactions = [to_transaction(t) for t in txn_repo.list_transactions(session, run_id)]
    findings = detect_findings(
        transactions=transactions,
        invoices=invoices,
        vendor_names=invoice_repo.list_vendor_names(session),
        decisions=latest_decisions(session, run_id),
        positions=positions_for_run(session, run_id, tolerance),
        duplicates=detect_duplicate_payments(transactions, duplicate_params),
        unusual_multiple=unusual_multiple,
    )
    return persist_findings(session, run_id, period_start, period_end, findings)
