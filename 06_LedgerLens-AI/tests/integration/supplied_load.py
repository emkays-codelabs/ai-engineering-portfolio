"""Loads the supplied PDFs into the test database (shared by the integration modules)."""

from __future__ import annotations

from pathlib import Path

import supplied_data as sd

from app import database
from app.agents.docuvision import DocType, extract_document
from app.tools.database_loader import LoadResult, load_records_to_db

MATERIAL = Path(__file__).resolve().parents[2] / "material"
STATEMENT_PDF = MATERIAL / "02_Synthetic_Bank_Statement.pdf"
INVOICE_PDF = MATERIAL / "03_Synthetic_Vendor_Invoices.pdf"


def load_supplied_pdfs(engine) -> LoadResult:
    """PDFs -> DOCUVISION -> `load_records_to_db`, plus the vendor master and accounting entries."""
    statement = extract_document(STATEMENT_PDF, DocType.BANK_STATEMENT)
    invoices = extract_document(INVOICE_PDF, DocType.INVOICE)
    assert statement.header is not None
    with database.session_scope(engine) as s:
        return load_records_to_db(
            s,
            header=statement.header,
            transactions=statement.transactions,
            invoices=invoices.invoices,
            accounting_entries=sd.ACCOUNTING,
            vendor_master=["UNKNOWN CONSULTING"],
        )
