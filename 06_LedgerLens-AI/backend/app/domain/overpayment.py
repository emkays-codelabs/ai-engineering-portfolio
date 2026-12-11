"""Invoice position: paid, surplus (overpayment) and outstanding balance (docs/LLD.md section 6)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from decimal import Decimal

from app.domain.matching import COUNTED_MATCH_TYPES
from app.domain.money import ZERO, sum_money
from app.schemas.enums import InvoiceState
from app.schemas.findings import InvoicePosition, MatchDecision
from app.schemas.records import Invoice


def invoice_position(
    invoice: Invoice, decisions: Iterable[MatchDecision], tolerance: Decimal
) -> InvoicePosition:
    """Sum the confirmed allocations (exact, partial, surplus) of one invoice.

    Candidates awaiting review (`FUZZY_CANDIDATE`, `VENDOR_AMOUNT_WINDOW`) are not counted as paid.
    """
    paid = sum_money(
        d.matched_amount
        for d in decisions
        if d.invoice_id == invoice.invoice_id and d.match_type in COUNTED_MATCH_TYPES
    )
    gap = invoice.total_amount - paid
    if paid == ZERO:
        state = InvoiceState.UNPAID
    elif -gap > tolerance:
        state = InvoiceState.OVERPAID
    elif gap > tolerance:
        state = InvoiceState.PARTIAL
    else:
        state = InvoiceState.SETTLED
    return InvoicePosition(
        invoice_id=invoice.invoice_id,
        total=invoice.total_amount,
        paid=paid,
        surplus=-gap if state is InvoiceState.OVERPAID else ZERO,
        outstanding=gap if gap > tolerance else ZERO,
        state=state,
    )


def invoice_positions(
    invoices: Sequence[Invoice], decisions: Sequence[MatchDecision], tolerance: Decimal
) -> list[InvoicePosition]:
    return [invoice_position(i, decisions, tolerance) for i in invoices]
