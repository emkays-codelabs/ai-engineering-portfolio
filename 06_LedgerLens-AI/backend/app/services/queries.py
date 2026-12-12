"""Read models for the API and the CLI: plain dicts with money as decimal strings.

No calculation happens here that a deterministic domain function does not already own; this module
only assembles stored rows; anything a screen shows is computed in the backend.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.repositories import documents as doc_repo
from app.repositories import exceptions as exception_repo
from app.repositories import invoices as invoice_repo
from app.repositories import matches as match_repo
from app.repositories import runs as run_repo
from app.repositories import transactions as txn_repo
from app.repositories import validation_issues as issue_repo
from app.schemas.records import AccountingEntry
from app.tools.record_mapping import to_invoice
from app.tools.tax_calculation import calculate_all


def money(value: Decimal | None) -> str | None:
    return None if value is None else f"{value:.2f}"


def run_view(run) -> dict[str, Any]:
    return {
        "run_id": str(run.run_id),
        "status": run.status,
        "period_start": run.period_start.isoformat(),
        "period_end": run.period_end.isoformat(),
        "created_at": run.created_at.isoformat(),
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
    }


def list_runs(session: Session) -> list[dict[str, Any]]:
    return [run_view(r) for r in run_repo.list_runs(session)]


def run_summary(session: Session, run_id: uuid.UUID) -> dict[str, Any] | None:
    run = run_repo.get_run(session, run_id)
    if run is None:
        return None
    findings = exception_repo.list_exceptions_for_run(session, run_id)
    matches = match_repo.latest_matches(session, run_id)
    by_type: dict[str, int] = {}
    for e in findings:
        by_type[e.exception_type] = by_type.get(e.exception_type, 0) + 1
    return {
        **run_view(run),
        "counts": {
            "transactions": len(txn_repo.list_transactions_for_run(session, run_id)),
            "matched": sum(1 for m in matches if m.match_type not in {"UNMATCHED", "NON_INVOICE"}),
            "unmatched": sum(1 for m in matches if m.match_type == "UNMATCHED"),
            "findings": len(findings),
            "open_findings": sum(1 for e in findings if e.status in {"OPEN", "UNDER_REVIEW"}),
            "findings_by_type": by_type,
        },
    }


def documents_view(session: Session, run_id: uuid.UUID) -> dict[str, Any]:
    docs = doc_repo.list_run_documents(session, run_id)
    issues = issue_repo.list_issues(session, run_id)
    return {
        "documents": [
            {
                "document_id": d.source_document_id,
                "doc_type": d.doc_type,
                "file_name": d.file_name,
                "sha256": d.sha256,
                "page_count": d.page_count,
            }
            for d in docs
        ],  # fmt: skip
        "validation_issues": [
            {
                "code": i.code,
                "severity": i.severity,
                "message": i.message,
                "record_ref": i.record_ref,
                "source_page": i.source_page,
            }
            for i in issues
        ],  # fmt: skip
    }


def transactions_view(session: Session, run_id: uuid.UUID) -> list[dict[str, Any]]:
    matches: dict[str, list] = {}
    for m in match_repo.latest_matches(session, run_id):
        matches.setdefault(m.transaction_id, []).append(m)
    rows = []
    for t in txn_repo.list_transactions_for_run(session, run_id):
        ms = matches.get(t.transaction_id, [])
        rows.append(
            {
                "transaction_id": t.transaction_id,
                "date": t.transaction_date.isoformat(),
                "mode": t.mode,
                "description": t.description,
                "invoice_reference": t.invoice_reference,
                "direction": t.direction,
                "amount": money(t.amount),
                "category": t.txn_category,
                "source_file": t.source_file,
                "source_page": t.source_page,
                "matches": [
                    {
                        "invoice_id": m.invoice_id,
                        "match_type": m.match_type,
                        "matched_amount": money(m.matched_amount),
                        "confidence": str(m.confidence),
                        "review_status": m.review_status,
                        "rationale": m.rationale,
                    }
                    for m in ms
                ],  # fmt: skip
            }
        )
    return rows


def tax_view(session: Session, run_id: uuid.UUID, tolerance: Decimal) -> list[dict[str, Any]]:
    invoices = [to_invoice(i, v) for i, v in invoice_repo.list_invoices_for_run(session, run_id)]
    ids = {i.invoice_id for i in invoices}
    entries = [
        AccountingEntry(
            entry_key=e.source_record_key, invoice_id=e.invoice_id, vendor_name=e.vendor_name,
            booked_total=e.booked_total, booked_tax=e.booked_tax, entry_date=e.entry_date,
        )
        for e in invoice_repo.list_accounting_entries(session)
        if e.invoice_id in ids
    ]  # fmt: skip
    return [
        {
            "invoice_id": d.invoice_id,
            "entry_key": d.entry_key,
            "invoice_tax": money(d.invoice_tax),
            "booked_tax": money(d.booked_tax),
            "difference": money(d.difference),
            "total_difference": money(d.total_difference),
            "is_mismatch": d.is_mismatch,
        }
        for d in calculate_all(invoices, entries, tolerance)
    ]
