"""Vendors, invoices and accounting entries."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import AccountingEntry, Invoice, Vendor
from app.repositories import documents as doc_repo
from app.repositories._common import InsertResult, insert_idempotent


def get_or_create_vendor(session: Session, vendor_name: str, normalized_name: str) -> Vendor:
    session.execute(
        pg_insert(Vendor)
        .values(vendor_name=vendor_name, normalized_name=normalized_name)
        .on_conflict_do_nothing(index_elements=["vendor_name"])
    )
    return session.execute(select(Vendor).where(Vendor.vendor_name == vendor_name)).scalar_one()


def insert_invoices(session: Session, rows: Sequence[Mapping[str, Any]]) -> InsertResult:
    return insert_idempotent(
        session, Invoice, rows, required=("source_file", "source_page", "source_record_key")
    )


def insert_accounting_entries(session: Session, rows: Sequence[Mapping[str, Any]]) -> InsertResult:
    return insert_idempotent(session, AccountingEntry, rows)


def get_invoice(session: Session, invoice_id: str) -> Invoice | None:
    return session.get(Invoice, invoice_id)


def list_invoices(session: Session) -> list[Invoice]:
    return list(session.execute(select(Invoice).order_by(Invoice.invoice_id)).scalars())


def list_vendor_names(session: Session) -> list[str]:
    """The vendor master (seeded and invoice sellers). Payees are categorized against it."""
    return list(session.execute(select(Vendor.vendor_name).order_by(Vendor.vendor_id)).scalars())


def list_invoices_with_vendor(
    session: Session, run_id: uuid.UUID | None = None
) -> list[tuple[Invoice, str]]:
    """All invoices with their vendor name, or those loaded from the documents of `run_id`.

    A run with no attached documents (direct service use, seed data) is not narrowed.
    """
    stmt = (
        select(Invoice, Vendor.vendor_name)
        .join(Vendor, Vendor.vendor_id == Invoice.vendor_id)
        .order_by(Invoice.invoice_id)
    )
    if run_id is not None:
        ids = doc_repo.run_document_ids(session, run_id)
        if ids:
            stmt = stmt.where(Invoice.source_document_id.in_(ids))
    return [(inv, name) for inv, name in session.execute(stmt).all()]


def link_invoices_to_document(session: Session, keys: Sequence[str], document_id: int) -> int:
    """Fill a missing document link on stored invoices (see `transactions.link_to_document`)."""
    if not keys:
        return 0
    result = session.execute(
        update(Invoice)
        .where(Invoice.source_record_key.in_(keys), Invoice.source_document_id.is_(None))
        .values(source_document_id=document_id)
    )
    return result.rowcount


def list_accounting_entries(
    session: Session, run_id: uuid.UUID | None = None
) -> list[AccountingEntry]:
    """Booked entries, or those of the invoices that belong to `run_id`."""
    stmt = select(AccountingEntry).order_by(AccountingEntry.entry_id)
    if run_id is not None:
        ids = doc_repo.run_document_ids(session, run_id)
        if ids:
            stmt = stmt.where(
                AccountingEntry.invoice_id.in_(
                    select(Invoice.invoice_id).where(Invoice.source_document_id.in_(ids))
                )
            )
    return list(session.execute(stmt).scalars())
