"""ADR-15: exposure is built from underlying records, never by adding finding amounts."""

from __future__ import annotations

from decimal import Decimal

from app.domain.exposure import FindingFact, PositionFact, calculate_exposure, find_overlaps

D = Decimal


def fact(i, kind, amount, invoice, *tx):
    return FindingFact(i, kind, D(amount) if amount is not None else None, invoice, frozenset(tx))


def sample():
    findings = [
        fact(1, "OVERPAYMENT", "118000.00", "INV-101", "TXN-001", "TXN-010"),
        fact(2, "DUPLICATE_PAYMENT_CANDIDATE", "118000.00", "INV-101", "TXN-001", "TXN-010"),
        fact(3, "OVERPAYMENT", "23600.00", "INV-102", "TXN-002", "TXN-003"),
        fact(4, "DUPLICATE_PAYMENT_CANDIDATE", "23600.00", "INV-102", "TXN-002", "TXN-003"),
        fact(5, "PARTIAL_PAYMENT", "59000.00", "INV-103", "TXN-005"),
        fact(6, "UNMATCHED_BANK_DEBIT", "35400.00", None, "TXN-008"),
        fact(7, "UNPAID_INVOICE", "29500.00", "INV-107"),
        fact(8, "TAX_MISMATCH", "1000.00", "INV-106"),
    ]
    positions = [
        PositionFact("INV-101", D("118000.00"), D("0.00")),
        PositionFact("INV-102", D("23600.00"), D("0.00")),
        PositionFact("INV-103", D("0.00"), D("59000.00")),
        PositionFact("INV-107", D("0.00"), D("29500.00")),
    ]
    return findings, positions


def test_supplied_pattern_does_not_double_count():
    ex = calculate_exposure(*sample())
    assert ex.gross_finding_amount == D(
        "408100.00"
    )  # the plain sum of finding amounts: NOT an exposure
    assert ex.amount("OVERPAYMENT_SURPLUS") == D("141600.00")
    assert ex.amount("DUPLICATE_CANDIDATE") == D("141600.00")
    assert ex.amount("OUTSTANDING_INVOICE") == D("88500.00")
    assert ex.amount("UNMATCHED_DEBIT") == D("35400.00")
    assert ex.amount("TAX_VARIANCE") == D("1000.00")
    assert ex.payment_side == D("177000.00")  # surplus + unmatched; duplicates covered
    assert len(ex.overlaps) == 2
    assert {o.covered_finding_id for o in ex.overlaps} == {2, 4}


def test_a_duplicate_without_an_overpayment_counts_on_its_own():
    ex = calculate_exposure(
        [fact(1, "DUPLICATE_PAYMENT_CANDIDATE", "500.00", "INV-1", "T1", "T2")], []
    )
    assert ex.overlaps == ()
    assert ex.payment_side == D("500.00")


def test_overlap_needs_same_invoice_and_contained_transactions():
    over = fact(1, "OVERPAYMENT", "10.00", "INV-1", "T1", "T2")
    other_invoice = fact(2, "DUPLICATE_PAYMENT_CANDIDATE", "10.00", "INV-2", "T1", "T2")
    extra_txn = fact(3, "DUPLICATE_PAYMENT_CANDIDATE", "10.00", "INV-1", "T1", "T9")
    assert find_overlaps([over, other_invoice, extra_txn]) == ()


def test_unmatched_debit_is_counted_once_per_transaction():
    twice = [fact(1, "UNMATCHED_BANK_DEBIT", "5.00", None, "T1"),
             fact(2, "UNMATCHED_BANK_DEBIT", "5.00", None, "T1")]  # fmt: skip
    assert calculate_exposure(twice, []).amount("UNMATCHED_DEBIT") == D("5.00")


def test_empty_input_is_zero_everywhere():
    ex = calculate_exposure([], [])
    assert ex.gross_finding_amount == D("0.00") and ex.payment_side == D("0.00")
    assert all(c.amount == D("0.00") for c in ex.categories)


def test_every_amount_is_decimal():
    ex = calculate_exposure(*sample())
    assert all(isinstance(c.amount, Decimal) for c in ex.categories)
    assert isinstance(ex.payment_side, Decimal)
