"""Vendors, invoices and accounting entries."""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import AccountingEntry, AuditRunDocument, Invoice, SourceDocument, Vendor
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


def list_invoices_with_vendor(session: Session) -> list[tuple[Invoice, str]]:
    stmt = (
        select(Invoice, Vendor.vendor_name)
        .join(Vendor, Vendor.vendor_id == Invoice.vendor_id)
        .order_by(Invoice.invoice_id)
    )
    return [(inv, name) for inv, name in session.execute(stmt).all()]


def list_invoices_for_run(session: Session, run_id: uuid.UUID) -> list[tuple[Invoice, str]]:
    """Invoices loaded from the documents attached to this run."""
    stmt = (
        select(Invoice, Vendor.vendor_name)
        .join(Vendor, Vendor.vendor_id == Invoice.vendor_id)
        .where(
            Invoice.source_file.in_(
                select(SourceDocument.file_name)
                .join(
                    AuditRunDocument,
                    AuditRunDocument.source_document_id == SourceDocument.source_document_id,
                )
                .where(AuditRunDocument.run_id == run_id)
            )
        )
        .order_by(Invoice.invoice_id)
    )
    return [(inv, name) for inv, name in session.execute(stmt).all()]


def list_accounting_entries(session: Session) -> list[AccountingEntry]:
    return list(
        session.execute(select(AccountingEntry).order_by(AccountingEntry.entry_id)).scalars()
    )
