"""TAXORA on the supplied data (T-16) and its boundaries."""

from __future__ import annotations

from decimal import Decimal as D

import supplied_data as sd

from app.domain.anomalies import tax_findings
from app.schemas.enums import ExceptionType, Severity
from app.tools.tax_calculation import calculate_all, calculate_tax_difference, check_tax_components


def test_t16_only_inv106_differs_and_six_tie():
    diffs = calculate_all(sd.INVOICES, sd.ACCOUNTING, D("0.01"))
    assert len(diffs) == 7
    assert [d.invoice_id for d in diffs if d.is_mismatch] == ["INV-106"]
    d = next(d for d in diffs if d.invoice_id == "INV-106")
    assert (d.invoice_tax, d.booked_tax, d.difference) == (D("9000.00"), D("8000.00"), D("1000.00"))
    assert all(x.difference == D("0.00") for x in diffs if x.invoice_id != "INV-106")


def test_tax_mismatch_finding_has_sources_and_signed_amount():
    found = tax_findings(calculate_all(sd.INVOICES, sd.ACCOUNTING, D("0.01")))
    assert len(found) == 1
    f = found[0]
    assert f.exception_type is ExceptionType.TAX_MISMATCH and f.severity is Severity.MEDIUM
    assert f.amount == D("1000.00") and f.related_invoice_id == "INV-106"
    assert [(s.source_type, s.source_id) for s in f.sources] == [
        ("INVOICE", "INV-106"),
        ("ACCOUNTING_ENTRY", "ACC:INV-106:2026-04-20"),
    ]
    assert f.evidence["difference"] == "1000.00"


def test_negative_difference_keeps_its_sign():
    entry = sd.ACCOUNTING[0].model_copy(update={"booked_tax": D("19000.00")})
    d = calculate_tax_difference(sd.INVOICES[0], entry)
    assert d.difference == D("-1000.00") and d.is_mismatch


def test_components_check_passes_on_supplied_invoices_and_warns_on_unequal_split():
    for inv in sd.INVOICES:
        assert check_tax_components(inv, D("0.01")) == []
    odd = sd.INVOICES[0].model_copy(update={"cgst": D("10000.00"), "sgst": D("8000.00")})
    issues = check_tax_components(odd, D("0.01"))
    assert [(i.code, i.severity) for i in issues] == [("TAX_SPLIT_UNEQUAL", "WARNING")]
    bad_total = sd.INVOICES[0].model_copy(update={"total_amount": D("118001.00")})
    assert check_tax_components(bad_total, D("0.01"))[0].code == "INVOICE_TOTAL_MISMATCH"


def test_entries_without_a_known_invoice_are_ignored():
    orphan = sd.ACCOUNTING[0].model_copy(update={"invoice_id": "INV-999", "entry_key": "ACC:X"})
    assert calculate_all(sd.INVOICES, [orphan], D("0.01")) == []
