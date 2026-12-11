"""Tax review (docs/LLD.md section 8): invoice CGST + SGST against booked tax, in `Decimal`."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from app.domain.money import sum_money
from app.schemas.findings import TaxDifference
from app.schemas.records import AccountingEntry, Invoice


def tax_difference(invoice: Invoice, entry: AccountingEntry, tolerance: Decimal) -> TaxDifference:
    """Signed variances: invoice minus booked. A mismatch is a tax variance beyond the tolerance."""
    invoice_tax = sum_money([invoice.cgst, invoice.sgst])
    difference = sum_money([invoice_tax, -entry.booked_tax])
    return TaxDifference(
        invoice_id=invoice.invoice_id,
        entry_key=entry.entry_key,
        invoice_tax=invoice_tax,
        booked_tax=entry.booked_tax,
        difference=difference,
        total_difference=sum_money([invoice.total_amount, -entry.booked_total]),
        is_mismatch=abs(difference) > tolerance
        or abs(sum_money([invoice.total_amount, -entry.booked_total])) > tolerance,
    )


def tax_differences(
    invoices: Sequence[Invoice], entries: Sequence[AccountingEntry], tolerance: Decimal
) -> list[TaxDifference]:
    """One result per accounting entry that references a known invoice."""
    by_id = {i.invoice_id: i for i in invoices}
    return [
        tax_difference(by_id[e.invoice_id], e, tolerance) for e in entries if e.invoice_id in by_id
    ]
