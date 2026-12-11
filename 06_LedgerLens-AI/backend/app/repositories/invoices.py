"""Vendors, invoices and accounting entries."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import AccountingEntry, Invoice, Vendor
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
