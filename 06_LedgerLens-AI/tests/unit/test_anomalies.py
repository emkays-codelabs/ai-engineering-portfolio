"""SENTRIX rules without a database (T-10, T-11, T-12 and the oracle exceptions 1-7 of LLD 14.2)."""

from __future__ import annotations

from decimal import Decimal as D

import pytest
import supplied_data as sd

from app.domain.anomalies import detect_findings, suspicion_flags
from app.domain.duplicates import find_duplicate_candidates
from app.domain.matching import run_cascade
from app.domain.overpayment import invoice_positions
from app.schemas.enums import ExceptionType as ET
from app.schemas.enums import Severity, TxnCategory


@pytest.fixture
def txns():
    return sd.categorized()


@pytest.fixture
def findings(txns):
    decisions = run_cascade(txns, sd.INVOICES)
    return detect_findings(
        transactions=txns,
        invoices=sd.INVOICES,
        vendor_names=sd.VENDORS,
        decisions=decisions,
        positions=invoice_positions(sd.INVOICES, decisions, D("0.00")),
        duplicates=find_duplicate_candidates(txns),
    )


def by_type(findings, kind):
    return [f for f in findings if f.exception_type is kind]


def subject(f):
    return f.related_invoice_id or f.related_transaction_id


def test_exactly_the_seven_sentrix_exceptions_of_the_oracle(findings):
    got = sorted((f.exception_type.value, subject(f)) for f in findings)
    assert got == sorted(
        [
            ("OVERPAYMENT", "INV-101"),
            ("OVERPAYMENT", "INV-102"),
            ("DUPLICATE_PAYMENT_CANDIDATE", "INV-101"),
            ("DUPLICATE_PAYMENT_CANDIDATE", "INV-102"),
            ("PARTIAL_PAYMENT", "INV-103"),
            ("UNMATCHED_BANK_DEBIT", "TXN-008"),
            ("UNPAID_INVOICE", "INV-107"),
        ]
    )  # TAX_MISMATCH (INV-106) is TAXORA's, Phase 06


def test_t11_t12_overpayments(findings):
    o = {f.related_invoice_id: f for f in by_type(findings, ET.OVERPAYMENT)}
    assert o["INV-101"].amount == D("118000.00") and o["INV-101"].severity is Severity.HIGH
    assert o["INV-102"].amount == D("23600.00")
    assert {s.source_id for s in o["INV-101"].sources} == {"TXN-001", "TXN-010", "INV-101"}
    assert {s.source_id for s in o["INV-102"].sources} == {"TXN-002", "TXN-003", "INV-102"}


def test_t10_duplicate_severities_roles_and_wording(findings):
    d = {f.related_transaction_id: f for f in by_type(findings, ET.DUPLICATE_PAYMENT_CANDIDATE)}
    assert set(d) == {"TXN-003", "TXN-010"}  # the later payment of each pair
    assert d["TXN-003"].severity is Severity.HIGH  # same day
    assert d["TXN-010"].severity is Severity.MEDIUM  # 16 days apart
    assert [(s.source_id, s.role) for s in d["TXN-003"].sources] == [
        ("TXN-002", "ORIGINAL"),
        ("TXN-003", "SURPLUS"),
    ]
    for f in d.values():
        assert "not a finding of fraud" in f.explanation
        assert f.exception_type.value != "FRAUD" and "fraud" not in f.evidence


def test_partial_and_unpaid_amounts(findings):
    p = by_type(findings, ET.PARTIAL_PAYMENT)[0]
    assert (p.amount, p.evidence["paid"], p.evidence["outstanding"]) == (
        D("59000.00"), "59000.00", "59000.00",
    )  # fmt: skip
    assert p.severity is Severity.MEDIUM
    u = by_type(findings, ET.UNPAID_INVOICE)[0]
    assert (u.related_invoice_id, u.amount) == ("INV-107", D("29500.00"))


def test_unmatched_txn008_has_the_three_oracle_flags(findings):
    f = by_type(findings, ET.UNMATCHED_BANK_DEBIT)[0]
    assert f.related_transaction_id == "TXN-008" and f.severity is Severity.HIGH
    assert f.amount == D("35400.00")
    assert set(f.evidence["flags"]) == {
        "MISSING_REFERENCE", "VENDOR_WITHOUT_INVOICES", "AMOUNT_EQUALS_UNRELATED_INVOICE",
    }  # fmt: skip


def test_expected_absences(findings):
    for kind in (
        ET.AMOUNT_MISMATCH, ET.AMBIGUOUS_MATCH_CANDIDATE, ET.UNKNOWN_VENDOR_OR_REFERENCE,
        ET.SUSPICIOUS_TRANSACTION, ET.TAX_MISMATCH,
    ):  # fmt: skip
        assert by_type(findings, kind) == []
    touched = {s.source_id for f in findings for s in f.sources}
    assert not touched & {"TXN-004", "TXN-006", "TXN-009", "INV-104", "INV-105"}


def test_findings_are_deterministic(txns):
    def run(rows):
        decisions = run_cascade(rows, sd.INVOICES)
        return detect_findings(
            transactions=rows, invoices=sd.INVOICES, vendor_names=sd.VENDORS, decisions=decisions,
            positions=invoice_positions(sd.INVOICES, decisions, D("0.00")),
            duplicates=find_duplicate_candidates(rows),
        )  # fmt: skip

    assert run(txns) == run(list(reversed(txns)))


def test_flags_for_clean_payments_are_empty(txns):
    for t in txns:
        if t.transaction_id in {"TXN-005", "TXN-007", "TXN-011", "TXN-012"}:
            assert (
                suspicion_flags(t, transactions=txns, invoices=sd.INVOICES, vendor_names=sd.VENDORS)
                == []
            )


def test_credits_and_non_invoice_items_are_never_flagged(txns):
    for t in txns:
        if t.txn_category in (TxnCategory.CUSTOMER_RECEIPT, TxnCategory.BANK_CHARGE):
            assert (
                suspicion_flags(t, transactions=txns, invoices=sd.INVOICES, vendor_names=sd.VENDORS)
                == []
            )


def test_standalone_suspicious_transaction_for_an_unusual_amount(txns):
    big = txns[4].model_copy(  # TECHNOVA SERVICES paying INV-103, but 10x the usual
        update={"transaction_id": "TXN-950", "amount": D("590000.00"), "bank_reference": "N950"}
    )
    rows = [*txns, big]
    flags = suspicion_flags(big, transactions=rows, invoices=sd.INVOICES, vendor_names=sd.VENDORS)
    assert "UNUSUAL_AMOUNT" in flags
    decisions = run_cascade(rows, sd.INVOICES)
    found = detect_findings(
        transactions=rows, invoices=sd.INVOICES, vendor_names=sd.VENDORS, decisions=decisions,
        positions=invoice_positions(sd.INVOICES, decisions, D("0.00")),
        duplicates=find_duplicate_candidates(rows),
    )  # fmt: skip
    amount_issue = by_type(found, ET.AMOUNT_MISMATCH)
    assert [f.related_transaction_id for f in amount_issue] == ["TXN-950"]
    assert by_type(found, ET.SUSPICIOUS_TRANSACTION) == []  # already covered by AMOUNT_MISMATCH


def test_fuzzy_reference_becomes_an_ambiguous_candidate(txns):
    fuzzy = txns[0].model_copy(
        update={
            "transaction_id": "TXN-951",
            "invoice_reference": "INV101",
            "bank_reference": "N951",
        }
    )
    rows = [*txns, fuzzy]
    decisions = run_cascade(rows, sd.INVOICES)
    found = detect_findings(
        transactions=rows, invoices=sd.INVOICES, vendor_names=sd.VENDORS, decisions=decisions,
        positions=invoice_positions(sd.INVOICES, decisions, D("0.00")),
        duplicates=find_duplicate_candidates(rows),
    )  # fmt: skip
    amb = by_type(found, ET.AMBIGUOUS_MATCH_CANDIDATE)
    assert [f.related_transaction_id for f in amb] == ["TXN-951"]
    assert "nothing was matched" in amb[0].explanation


def test_unknown_payee_debit_raises_unknown_vendor(txns):
    stray = txns[0].model_copy(
        update={
            "transaction_id": "TXN-952", "description": "ZED TRADERS", "invoice_reference": "X-1",
            "bank_reference": "N952", "txn_category": TxnCategory.OTHER,
        }
    )  # fmt: skip
    rows = [*txns, stray]
    decisions = run_cascade(rows, sd.INVOICES)
    found = detect_findings(
        transactions=rows, invoices=sd.INVOICES, vendor_names=sd.VENDORS, decisions=decisions,
        positions=invoice_positions(sd.INVOICES, decisions, D("0.00")),
        duplicates=find_duplicate_candidates(rows),
    )  # fmt: skip
    u = by_type(found, ET.UNKNOWN_VENDOR_OR_REFERENCE)
    assert [(f.related_transaction_id, f.severity) for f in u] == [("TXN-952", Severity.HIGH)]


# --- review regressions (Phase 05) -----------------------------------------------------------------


def _run(rows, invoices=sd.INVOICES):
    decisions = run_cascade(rows, invoices)
    return detect_findings(
        transactions=rows, invoices=invoices, vendor_names=sd.VENDORS, decisions=decisions,
        positions=invoice_positions(invoices, decisions, D("0.00")),
        duplicates=find_duplicate_candidates(rows),
    )  # fmt: skip


def _fp(finding):
    from datetime import date

    from app.agents.sentrix import finding_fingerprint

    return finding_fingerprint(finding, date(2026, 4, 1), date(2026, 4, 30))


def test_overpayment_fingerprint_is_stable_when_another_payment_arrives(txns):
    before = by_type(_run(txns), ET.OVERPAYMENT)
    third = txns[0].model_copy(
        update={"transaction_id": "TXN-960", "bank_reference": "N960",
                "transaction_date": txns[0].transaction_date.replace(day=25)}
    )  # fmt: skip
    after = by_type(_run([*txns, third]), ET.OVERPAYMENT)
    a = {f.related_invoice_id: f for f in before}["INV-101"]
    b = {f.related_invoice_id: f for f in after}["INV-101"]
    assert b.amount == D("236000.00") and a.amount == D("118000.00")  # the facts changed
    assert _fp(a) == _fp(b)  # the logical finding did not: one row, refreshed


def test_partial_fingerprint_is_stable_when_another_payment_arrives(txns):
    extra = txns[4].model_copy(
        update={"transaction_id": "TXN-961", "bank_reference": "N961", "amount": D("20000.00"),
                "transaction_date": txns[4].transaction_date.replace(day=20)}
    )  # fmt: skip
    a = by_type(_run(txns), ET.PARTIAL_PAYMENT)[0]
    b = by_type(_run([*txns, extra]), ET.PARTIAL_PAYMENT)[0]
    assert (a.amount, b.amount) == (D("59000.00"), D("39000.00"))
    assert _fp(a) == _fp(b)


def test_standalone_suspicious_transaction_is_emitted_with_its_flags(txns):
    big_invoice = sd.INVOICES[0].model_copy(
        update={"invoice_id": "INV-900", "taxable_value": D("1000000.00"), "cgst": D("0.00"),
                "sgst": D("0.00"), "total_amount": D("1000000.00")}
    )  # fmt: skip
    pay = txns[0].model_copy(
        update={"transaction_id": "TXN-962", "invoice_reference": "INV-900", "bank_reference": "N962",
                "amount": D("1000000.00"), "transaction_date": txns[0].transaction_date.replace(day=26)}
    )  # fmt: skip
    found = _run([*txns, pay], [*sd.INVOICES, big_invoice])
    s = by_type(found, ET.SUSPICIOUS_TRANSACTION)
    assert [(f.related_transaction_id, f.severity) for f in s] == [("TXN-962", Severity.LOW)]
    assert s[0].evidence["flags"] == ["UNUSUAL_AMOUNT"]


def test_a_stage3_match_pending_review_is_not_also_suspicious_and_unpaid_names_it(txns):
    noref = txns[6].model_copy(  # METRO FACILITIES, INV-104 amount, no reference
        update={"transaction_id": "TXN-963", "invoice_reference": None, "bank_reference": "N963"}
    )  # fmt: skip
    invoices = [i for i in sd.INVOICES]
    rows = [t for t in txns if t.transaction_id != "TXN-007"] + [noref]
    found = _run(rows, invoices)
    assert by_type(found, ET.SUSPICIOUS_TRANSACTION) == []  # the pending match covers it
    unpaid = {f.related_invoice_id: f for f in by_type(found, ET.UNPAID_INVOICE)}
    assert unpaid["INV-104"].evidence["pending_candidates"] == ["TXN-963"]


def test_wrong_vendor_reference_is_ambiguous_not_amount_mismatch(txns):
    wrong = txns[0].model_copy(
        update={"transaction_id": "TXN-964", "description": "METRO FACILITIES", "bank_reference": "N964"}
    )  # fmt: skip
    found = by_type(_run([*txns, wrong]), ET.AMBIGUOUS_MATCH_CANDIDATE)
    assert [f.related_transaction_id for f in found] == ["TXN-964"]
    assert by_type(_run([*txns, wrong]), ET.AMOUNT_MISMATCH) == []
