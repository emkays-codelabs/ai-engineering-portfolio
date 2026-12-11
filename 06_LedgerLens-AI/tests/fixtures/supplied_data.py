"""The supplied training data (seed.sql / LLD Appendix B) as typed records. Values are verbatim."""

from __future__ import annotations

from datetime import date
from decimal import Decimal as D

from app.schemas.enums import Direction
from app.schemas.records import (
    AccountingEntry,
    BankTransaction,
    Invoice,
    SourceRef,
    StatementHeader,
)

_INV_FILE = "03_Synthetic_Vendor_Invoices.pdf"
_BANK_FILE = "02_Synthetic_Bank_Statement.pdf"

VENDORS = [
    "ACME OFFICE SYSTEMS", "PAPER & PENS CO", "TECHNOVA SERVICES", "METRO FACILITIES",
    "NORTHSTAR LOGISTICS", "BRIGHT CLOUD HOSTING", "PIXELWORKS DESIGN", "UNKNOWN CONSULTING",
]  # fmt: skip


def _inv(n: int, vendor: str, d: str, taxable: str, tax: str, total: str) -> Invoice:
    iid = f"INV-{n}"
    return Invoice(
        invoice_id=iid, vendor_name=vendor, invoice_date=date.fromisoformat(d),
        taxable_value=D(taxable), cgst=D(tax), sgst=D(tax), total_amount=D(total),
        source=SourceRef(source_file=_INV_FILE, source_page=n - 100, record_key=f"INV:{iid}"),
    )  # fmt: skip


INVOICES = [
    _inv(101, VENDORS[0], "2026-04-01", "100000.00", "9000.00", "118000.00"),
    _inv(102, VENDORS[1], "2026-04-02", "20000.00", "1800.00", "23600.00"),
    _inv(103, VENDORS[2], "2026-04-04", "100000.00", "9000.00", "118000.00"),
    _inv(104, VENDORS[3], "2026-04-08", "40000.00", "3600.00", "47200.00"),
    _inv(105, VENDORS[4], "2026-04-19", "30000.00", "2700.00", "35400.00"),
    _inv(106, VENDORS[5], "2026-04-19", "50000.00", "4500.00", "59000.00"),
    _inv(107, VENDORS[6], "2026-04-21", "25000.00", "2250.00", "29500.00"),
]  # fmt: skip

STATEMENT = StatementHeader(
    account_ref="XXXX-TRAINING-0042", period_start=date(2026, 4, 1), period_end=date(2026, 4, 30),
    opening_balance=D("500000.00"), closing_balance=D("21210.00"),
    source=SourceRef(source_file=_BANK_FILE, source_page=1, record_key="STMT:XXXX-TRAINING-0042"),
)  # fmt: skip


def _txn(n: int, d: str, mode: str, desc: str, ref: str, dr: str, amt: str, bref: str):
    tid = f"TXN-{n:03d}"
    return BankTransaction(
        transaction_id=tid, transaction_date=date.fromisoformat(d), mode=mode, description=desc,
        invoice_reference=ref, direction=Direction(dr), amount=D(amt), bank_reference=bref,
        source=SourceRef(source_file=_BANK_FILE, source_page=1, record_key=f"BANK:{tid}:{bref}"),
    )  # fmt: skip


TRANSACTIONS = [
    _txn(1, "2026-04-02", "NEFT", "ACME OFFICE SYSTEMS", "INV-101", "DR", "118000.00", "N101"),
    _txn(2, "2026-04-03", "UPI", "PAPER & PENS CO", "INV-102", "DR", "23600.00", "U202"),
    _txn(3, "2026-04-03", "UPI", "PAPER & PENS CO", "INV-102", "DR", "23600.00", "U203"),
    _txn(4, "2026-04-05", "NEFT", "CLIENT RECEIPT - ORBIT", "ORBIT-APR", "CR", "59000.00", "C405"),
    _txn(5, "2026-04-07", "NEFT", "TECHNOVA SERVICES", "INV-103", "DR", "59000.00", "N407"),
    _txn(6, "2026-04-09", "NEFT", "GST PAYMENT", "GST-APR", "DR", "18000.00", "G409"),
    _txn(7, "2026-04-10", "NEFT", "METRO FACILITIES", "INV-104", "DR", "47200.00", "N410"),
    _txn(8, "2026-04-12", "NEFT", "UNKNOWN CONSULTING", "NO-REF", "DR", "35400.00", "N412"),
    _txn(9, "2026-04-15", "BANK CHG", "BANK SERVICE CHARGE", "CHG-APR", "DR", "590.00", "B415"),
    _txn(10, "2026-04-18", "NEFT", "ACME OFFICE SYSTEMS", "INV-101", "DR", "118000.00", "N418"),
    _txn(11, "2026-04-20", "NEFT", "BRIGHT CLOUD HOSTING", "INV-106", "DR", "59000.00", "N420"),
    _txn(12, "2026-04-22", "NEFT", "NORTHSTAR LOGISTICS", "INV-105", "DR", "35400.00", "N422"),
]  # fmt: skip


def _acc(n: int, vendor: str, total: str, tax: str, d: str) -> AccountingEntry:
    return AccountingEntry(
        entry_key=f"ACC:INV-{n}:{d}", invoice_id=f"INV-{n}", vendor_name=vendor,
        booked_total=D(total), booked_tax=D(tax), entry_date=date.fromisoformat(d),
    )  # fmt: skip


ACCOUNTING = [
    _acc(101, VENDORS[0], "118000.00", "18000.00", "2026-04-02"),
    _acc(102, VENDORS[1], "23600.00", "3600.00", "2026-04-03"),
    _acc(103, VENDORS[2], "118000.00", "18000.00", "2026-04-07"),
    _acc(104, VENDORS[3], "47200.00", "7200.00", "2026-04-10"),
    _acc(105, VENDORS[4], "35400.00", "5400.00", "2026-04-22"),
    _acc(106, VENDORS[5], "59000.00", "8000.00", "2026-04-20"),
    _acc(107, VENDORS[6], "29500.00", "4500.00", "2026-04-21"),
]  # fmt: skip


def categorized():
    """Transactions with `txn_category` set by the deterministic categorizer."""
    from app.domain.categorization import categorize

    return [
        t.model_copy(
            update={
                "txn_category": categorize(
                    direction=t.direction, mode=t.mode, description=t.description,
                    reference=t.invoice_reference, vendor_names=VENDORS,
                )
            }
        )
        for t in TRANSACTIONS
    ]  # fmt: skip
