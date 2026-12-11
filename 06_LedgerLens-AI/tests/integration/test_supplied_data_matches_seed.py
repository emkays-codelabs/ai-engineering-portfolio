"""The typed supplied-data fixture equals the seeded database, field by field."""

from __future__ import annotations

import pytest
import supplied_data as sd
from sqlalchemy import text

pytestmark = pytest.mark.integration


def _rows(conn, sql: str) -> dict:
    return {r[0]: tuple(r[1:]) for r in conn.execute(text(sql))}


def test_fixture_equals_seeded_rows(seeded, engine):
    with engine.connect() as conn:
        inv = _rows(
            conn,
            "select i.invoice_id, v.vendor_name, i.invoice_date, i.taxable_value, i.cgst, i.sgst,"
            " i.total_amount, i.source_file, i.source_page from invoices i"
            " join vendors v using (vendor_id)",
        )
        txn = _rows(
            conn,
            "select transaction_id, transaction_date, mode, description, invoice_reference,"
            " direction, amount, bank_reference, source_file, source_page from bank_transactions",
        )
        acc = _rows(
            conn,
            "select invoice_id, vendor_name, booked_total, booked_tax, entry_date"
            " from accounting_entries",
        )
        stmt = conn.execute(
            text(
                "select account_ref, period_start, period_end, opening_balance, closing_balance"
                " from bank_statements"
            )
        ).one()
        vendors = [r[0] for r in conn.execute(text("select vendor_name from vendors order by 1"))]
    assert inv == {
        i.invoice_id: (
            i.vendor_name, i.invoice_date, i.taxable_value, i.cgst, i.sgst, i.total_amount,
            i.source.source_file, i.source.source_page,
        )
        for i in sd.INVOICES
    }  # fmt: skip
    assert txn == {
        t.transaction_id: (
            t.transaction_date, t.mode, t.description, t.invoice_reference, t.direction.value,
            t.amount, t.bank_reference, t.source.source_file, t.source.source_page,
        )
        for t in sd.TRANSACTIONS
    }  # fmt: skip
    assert acc == {
        a.invoice_id: (a.vendor_name, a.booked_total, a.booked_tax, a.entry_date)
        for a in sd.ACCOUNTING
    }
    h = sd.STATEMENT
    assert tuple(stmt) == (
        h.account_ref,
        h.period_start,
        h.period_end,
        h.opening_balance,
        h.closing_balance,
    )
    assert vendors == sorted(sd.VENDORS)
