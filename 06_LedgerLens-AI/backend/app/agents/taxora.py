"""TAXORA: tax intelligence (docs/LLD.md sections 3 and 8).

Compares each invoice's CGST + SGST with the tax booked in accounting, in `Decimal`. The numbers
come from code; an LLM may later phrase an explanation but never supplies a value.
"""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.agents.sentrix import SentrixResult, persist_findings
from app.domain.anomalies import tax_findings
from app.repositories import invoices as invoice_repo
from app.schemas.records import AccountingEntry
from app.tools.record_mapping import to_invoice
from app.tools.tax_calculation import calculate_all


def analyze(
    session: Session,
    run_id: uuid.UUID,
    period_start: date,
    period_end: date,
    *,
    tolerance: Decimal = Decimal("0.01"),
) -> SentrixResult:
    """Detect and persist TAX_MISMATCH findings for every invoice with an accounting entry."""
    invoices = [
        to_invoice(i, v) for i, v in invoice_repo.list_invoices_with_vendor(session, run_id)
    ]
    entries = [
        AccountingEntry(
            entry_key=e.source_record_key,
            invoice_id=e.invoice_id,
            vendor_name=e.vendor_name,
            booked_total=e.booked_total,
            booked_tax=e.booked_tax,
            entry_date=e.entry_date,
        )
        for e in invoice_repo.list_accounting_entries(session, run_id)
    ]
    findings = tax_findings(calculate_all(invoices, entries, tolerance))
    return persist_findings(session, run_id, period_start, period_end, findings)
