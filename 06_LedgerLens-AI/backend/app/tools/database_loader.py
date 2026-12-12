"""Tool `load_records_to_db` (docs/LLD.md section 12): idempotent load plus categorization.

Writes only source-derived rows with their provenance; reruns insert nothing and report any
stored row whose content differs as a conflict (never overwritten). Categorization is derived
data and touches no source field.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.domain.categorization import categorize
from app.domain.normalization import normalize_name
from app.repositories import invoices as invoice_repo
from app.repositories import transactions as txn_repo
from app.schemas.enums import Direction
from app.schemas.records import AccountingEntry, BankTransaction, Invoice, StatementHeader
from app.tools.record_mapping import to_transaction


@dataclass
class LoadResult:
    invoices_inserted: int = 0
    transactions_inserted: int = 0
    accounting_inserted: int = 0
    categorized: int = 0
    conflicts: list[str] = field(default_factory=list)


def categorize_pending(session: Session) -> int:
    """Re-derive `txn_category` for every transaction against the CURRENT vendor master.

    The category is derived data, so it is recomputed whenever vendors may have changed; a
    statement loaded before its invoices therefore never keeps a stale OTHER. Returns how many
    categories were set or changed. Source fields are never touched.
    """
    vendors = invoice_repo.list_vendor_names(session)
    count = 0
    for row in txn_repo.list_transactions(session):
        category = categorize(
            direction=Direction(row.direction),
            mode=row.mode,
            description=row.description,
            reference=row.invoice_reference,
            vendor_names=vendors,
        )
        if row.txn_category == category.value:
            continue
        txn_repo.set_category(session, row.transaction_id, category.value)
        count += 1
    return count


def load_records_to_db(
    session: Session,
    *,
    header: StatementHeader,
    transactions: Sequence[BankTransaction],
    invoices: Sequence[Invoice],
    accounting_entries: Sequence[AccountingEntry] = (),
    vendor_master: Sequence[str] = (),
    statement_document_id: int | None = None,
    invoices_document_id: int | None = None,
) -> LoadResult:
    """Load extracted records. The caller owns the transaction (commit or roll back).

    `vendor_master` lists payees that are known vendors even without an invoice (the seed's
    vendor table, for example UNKNOWN CONSULTING). Without it only invoice sellers are vendors,
    and a payment to any other payee is categorized OTHER (UNKNOWN_VENDOR_OR_REFERENCE).
    """
    result = LoadResult()
    for name in vendor_master:
        invoice_repo.get_or_create_vendor(session, name, normalize_name(name))
    vendor_ids = {
        name: invoice_repo.get_or_create_vendor(session, name, normalize_name(name)).vendor_id
        for name in sorted({i.vendor_name for i in invoices})
    }
    inv_rows = [
        {
            "invoice_id": i.invoice_id,
            "vendor_id": vendor_ids[i.vendor_name],
            "invoice_date": i.invoice_date,
            "taxable_value": i.taxable_value,
            "cgst": i.cgst,
            "sgst": i.sgst,
            "total_amount": i.total_amount,
            "currency": i.currency,
            "source_file": i.source.source_file,
            "source_page": i.source.source_page,
            "source_record_key": i.source.record_key,
            "source_document_id": invoices_document_id,
        }
        for i in invoices
    ]
    inserted = invoice_repo.insert_invoices(session, inv_rows)
    result.invoices_inserted, result.conflicts = inserted.inserted, list(inserted.conflicts)

    statement = txn_repo.get_or_create_statement(
        session,
        account_ref=header.account_ref,
        period_start=header.period_start,
        period_end=header.period_end,
        opening_balance=header.opening_balance,
        closing_balance=header.closing_balance,
    )
    txn_rows = [
        {
            "transaction_id": t.transaction_id,
            "statement_id": statement.statement_id,
            "transaction_date": t.transaction_date,
            "mode": t.mode,
            "description": t.description,
            "invoice_reference": t.invoice_reference,
            "direction": t.direction.value,
            "amount": t.amount,
            "bank_reference": t.bank_reference,
            "source_file": t.source.source_file,
            "source_page": t.source.source_page,
            "source_record_key": t.source.record_key,
            "source_document_id": statement_document_id,
        }
        for t in transactions
    ]
    inserted = txn_repo.insert_transactions(session, txn_rows)
    result.transactions_inserted = inserted.inserted
    result.conflicts += inserted.conflicts

    if accounting_entries:
        entry_rows = [
            {
                "invoice_id": e.invoice_id,
                "vendor_name": e.vendor_name,
                "booked_total": e.booked_total,
                "booked_tax": e.booked_tax,
                "entry_date": e.entry_date,
                "source_record_key": e.entry_key,
            }
            for e in accounting_entries
        ]
        inserted = invoice_repo.insert_accounting_entries(session, entry_rows)
        result.accounting_inserted = inserted.inserted
        result.conflicts += inserted.conflicts

    # Rows stored before the link existed are repaired when the same file is loaded again.
    # Rows that collided with different content or another document are never linked: they are
    # not this document's records.
    clash = set(result.conflicts)
    if invoices_document_id is not None:
        invoice_repo.link_invoices_to_document(
            session,
            [i.source.record_key for i in invoices if i.source.record_key not in clash],
            invoices_document_id,
        )
    if statement_document_id is not None:
        txn_repo.link_to_document(
            session,
            [t.source.record_key for t in transactions if t.source.record_key not in clash],
            statement_document_id,
        )
    result.categorized = categorize_pending(session)
    return result


def stored_transactions(session: Session) -> list[BankTransaction]:
    return [to_transaction(r) for r in txn_repo.list_transactions(session)]
