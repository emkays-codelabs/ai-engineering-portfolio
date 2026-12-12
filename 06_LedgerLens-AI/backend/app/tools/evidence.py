"""Finding ranking and evidence completeness, shared by AUDITRA and the report builder."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import AuditException
from app.repositories import exceptions as exception_repo
from app.repositories import invoices as invoice_repo
from app.repositories import transactions as txn_repo

_SEVERITY_RANK = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}


@dataclass(frozen=True)
class EvidenceGap:
    exception_id: int
    source_type: str
    source_id: str
    reason: str


def rank(findings: list[AuditException]) -> list[AuditException]:
    """Severity first, then larger amount, then id: a stable, explainable order."""
    return sorted(
        findings,
        key=lambda e: (
            _SEVERITY_RANK.get(e.severity, 9),
            -(e.amount if e.amount is not None else Decimal(0)),
            e.exception_id,
        ),
    )


def check_evidence(
    session: Session, exc: AuditException, accounting_keys: set[str] | None = None
) -> list[EvidenceGap]:
    """Every finding must cite sources that exist; documents must carry a file and a page.

    Pass `accounting_keys` when checking many findings so the keys are read once.
    """
    sources = exception_repo.list_sources(session, exc.exception_id)
    if not sources:
        return [EvidenceGap(exc.exception_id, "-", "-", "finding has no source records")]
    if accounting_keys is None:
        accounting_keys = {
            e.source_record_key for e in invoice_repo.list_accounting_entries(session)
        }
    gaps: list[EvidenceGap] = []
    for s in sources:
        if s.source_type == "ACCOUNTING_ENTRY":
            if s.source_id not in accounting_keys:
                gaps.append(
                    EvidenceGap(exc.exception_id, s.source_type, s.source_id, "record not found")
                )
            continue
        if s.source_type == "BANK_TRANSACTION":
            record = txn_repo.get_transaction(session, s.source_id)
        else:
            record = invoice_repo.get_invoice(session, s.source_id)
        if record is None:
            gaps.append(
                EvidenceGap(exc.exception_id, s.source_type, s.source_id, "record not found")
            )
        elif not record.source_file or record.source_page is None:
            gaps.append(
                EvidenceGap(exc.exception_id, s.source_type, s.source_id, "file or page missing")
            )
    return gaps
