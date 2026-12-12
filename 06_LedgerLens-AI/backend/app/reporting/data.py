"""Report content: one immutable structure that both the CSV and the PDF writers render.

Money is carried as decimal strings, never floats. Everything comes from stored records.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.reporting.narrative import follow_up, model_label, narrative_with_llm
from app.repositories import exceptions as exception_repo
from app.repositories import invoices as invoice_repo
from app.repositories import reviews as review_repo
from app.repositories import runs as run_repo
from app.repositories import transactions as txn_repo
from app.tools.evidence import check_evidence, rank


@dataclass(frozen=True)
class SourceRef:
    source_type: str
    source_id: str
    file: str
    page: int | None

    @property
    def label(self) -> str:
        where = f" ({self.file}, page {self.page})" if self.file else ""
        return f"{self.source_type}:{self.source_id}{where}"


@dataclass(frozen=True)
class FindingRow:
    exception_id: int
    exception_type: str
    severity: str
    status: str
    amount: str
    related_invoice: str
    related_transaction: str
    narrative: str
    narrative_source: str  # TEMPLATE or LLM (validated)
    narrative_model: str  # model id when LLM, else empty
    follow_up: str
    sources: tuple[SourceRef, ...]
    decisions: tuple[str, ...]  # "APPROVE by <reviewer>: <comment>"
    evidence_complete: bool

    @property
    def source_ids(self) -> list[str]:
        return [s.source_id for s in self.sources]


@dataclass(frozen=True)
class ReportData:
    run_id: str
    period_start: date
    period_end: date
    findings: tuple[FindingRow, ...]

    @property
    def counts_by_severity(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for f in self.findings:
            out[f.severity] = out.get(f.severity, 0) + 1
        return out


def _ref(session: Session, source_type: str, source_id: str) -> SourceRef:
    if source_type == "BANK_TRANSACTION":
        rec = txn_repo.get_transaction(session, source_id)
    elif source_type == "INVOICE":
        rec = invoice_repo.get_invoice(session, source_id)
    else:
        rec = None  # accounting entries are seed records without a page
    return SourceRef(
        source_type,
        source_id,
        getattr(rec, "source_file", "") or "",
        getattr(rec, "source_page", None),
    )


def build_report_data(session: Session, run_id: uuid.UUID, llm: Any | None = None) -> ReportData:
    run = run_repo.get_run(session, run_id)
    if run is None:
        raise LookupError(f"audit run {run_id} not found")
    decisions = review_repo.list_decisions(session, run_id)
    rows: list[FindingRow] = []
    keys = {e.source_record_key for e in invoice_repo.list_accounting_entries(session)}
    for exc in rank(exception_repo.list_exceptions_for_run(session, run_id)):
        sources = tuple(
            _ref(session, s.source_type, s.source_id)
            for s in exception_repo.list_sources(session, exc.exception_id)
        )
        amount = None if exc.amount is None else f"{exc.amount:.2f}"
        text, text_source = narrative_with_llm(
            llm,
            exception_type=exc.exception_type,
            severity=exc.severity,
            amount=amount,
            explanation=exc.explanation,
            source_ids=[s.source_id for s in sources],
        )
        rows.append(
            FindingRow(
                exception_id=exc.exception_id,
                exception_type=exc.exception_type,
                severity=exc.severity,
                status=exc.status,
                amount=amount or "",
                related_invoice=exc.related_invoice_id or "",
                related_transaction=exc.related_transaction_id or "",
                narrative=text,
                narrative_source=text_source,
                narrative_model=model_label(llm) if text_source == "LLM" else "",
                follow_up=follow_up(exc.exception_type),
                sources=sources,
                decisions=tuple(
                    f"{d.decision} by {d.reviewer}" + (f": {d.comment}" if d.comment else "")
                    for d in decisions
                    if d.exception_id == exc.exception_id
                ),
                evidence_complete=not check_evidence(session, exc, keys),
            )
        )
    return ReportData(str(run_id), run.period_start, run.period_end, tuple(rows))
