"""ORM rows -> typed schema records, so domain rules never see SQLAlchemy objects."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from app.models import BankTransaction as TxnRow
from app.models import Invoice as InvoiceRow
from app.models import ReconciliationMatch
from app.schemas.enums import Direction, MatchType, ReviewStatus, TxnCategory
from app.schemas.findings import MatchDecision
from app.schemas.records import BankTransaction, Invoice, SourceRef


def _page(page: int | None, key: str) -> int:
    """A record without a page has lost its evidence: fail loudly, never invent page 1."""
    if page is None:
        raise ValueError(f"{key} has no source page")
    return page


def to_invoice(row: InvoiceRow, vendor_name: str) -> Invoice:
    return Invoice(
        invoice_id=row.invoice_id,
        vendor_name=vendor_name,
        invoice_date=row.invoice_date,
        taxable_value=row.taxable_value,
        cgst=row.cgst,
        sgst=row.sgst,
        total_amount=row.total_amount,
        currency=row.currency.strip(),
        source=SourceRef(
            source_file=row.source_file,
            source_page=_page(row.source_page, row.source_record_key),
            record_key=row.source_record_key,
        ),
    )


def to_transaction(row: TxnRow) -> BankTransaction:
    return BankTransaction(
        transaction_id=row.transaction_id,
        transaction_date=row.transaction_date,
        mode=row.mode,
        description=row.description,
        invoice_reference=row.invoice_reference,
        direction=Direction(row.direction),
        amount=row.amount,
        bank_reference=row.bank_reference,
        txn_category=TxnCategory(row.txn_category) if row.txn_category else None,
        source=SourceRef(
            source_file=row.source_file,
            source_page=_page(row.source_page, row.source_record_key),
            record_key=row.source_record_key,
        ),
    )


def to_decision(row: ReconciliationMatch) -> MatchDecision:
    return MatchDecision(
        transaction_id=row.transaction_id,
        invoice_id=row.invoice_id,
        matched_amount=row.matched_amount,
        match_type=MatchType(row.match_type),
        confidence=Decimal(row.confidence),
        rationale=row.rationale,
        review_status=ReviewStatus(row.review_status),
    )


def to_decisions(rows: Sequence[ReconciliationMatch]) -> list[MatchDecision]:
    return [to_decision(r) for r in rows]
