"""Domain rules on the supplied data (LLD section 15: T-04..T-17 domain parts, T-23)."""

from __future__ import annotations

from decimal import Decimal as D

import pytest
import supplied_data as sd
from pydantic import ValidationError

from app.domain.categorization import categorize
from app.domain.duplicates import find_duplicate_candidates
from app.domain.matching import (
    MatchParams,
    result_hash,
    retry_params,
    run_cascade,
    unresolved_set,
)
from app.domain.money import to_money
from app.domain.normalization import normalize_name, normalize_reference, reference_key
from app.domain.overpayment import invoice_positions
from app.domain.tax import tax_differences
from app.domain.validators import validate_invoice_total, validate_statement_balance
from app.schemas.enums import (
    Direction,
    ExceptionType,
    InvoiceState,
    MatchType,
    ReviewStatus,
    Severity,
    TxnCategory,
)
from app.schemas.records import BankTransaction, StatementHeader

TOL = D("0.00")


@pytest.fixture
def txns():
    return sd.categorized()


@pytest.fixture
def decisions(txns):
    return {d.transaction_id: d for d in run_cascade(txns, sd.INVOICES)}


# --- money and normalization -------------------------------------------------------------------


def test_money_rejects_float_and_extra_places():
    with pytest.raises(ValueError):
        to_money(1.1)
    with pytest.raises(ValueError):
        to_money("1.005")
    assert to_money("118000") == D("118000.00")


def test_normalization():
    assert normalize_name("Paper & Pens Co") == "PAPER PENS CO"
    assert normalize_reference(" inv-101 ") == "INV-101"
    assert reference_key("INV-101") == "INV101"


# --- categorization (T-04) ----------------------------------------------------------------------


def test_categories_of_supplied_transactions(txns):
    cat = {t.transaction_id: t.txn_category for t in txns}
    assert cat["TXN-004"] is TxnCategory.CUSTOMER_RECEIPT
    assert cat["TXN-006"] is TxnCategory.GST_STATUTORY_PAYMENT
    assert cat["TXN-009"] is TxnCategory.BANK_CHARGE
    assert cat["TXN-001"] is TxnCategory.VENDOR_PAYMENT
    assert cat["TXN-008"] is TxnCategory.VENDOR_PAYMENT  # a known payee, but no invoice


def test_unknown_payee_debit_is_other():
    assert (
        categorize(
            direction=Direction.DR, mode="NEFT", description="ZED TRADERS",
            reference="X-1", vendor_names=sd.VENDORS,
        )
        is TxnCategory.OTHER
    )  # fmt: skip


# --- validators (T-05, T-06) --------------------------------------------------------------------


def test_supplied_invoices_total_ok():
    for inv in sd.INVOICES:
        assert validate_invoice_total(inv, D("0.01")) == []


def test_invoice_total_mismatch_detected():
    bad = sd.INVOICES[0].model_copy(update={"total_amount": D("118001.00")})
    assert validate_invoice_total(bad, D("0.01"))[0].code == "INVOICE_TOTAL_MISMATCH"


def test_statement_balance_ok_and_broken(txns):
    assert validate_statement_balance(sd.STATEMENT, txns) == []  # 500000 + 59000 - 537790 = 21210
    broken = sd.STATEMENT.model_copy(update={"closing_balance": D("21211.00")})
    assert validate_statement_balance(broken, txns)[0].code == "STATEMENT_BALANCE_MISMATCH"


def test_direction_is_not_interchangeable(txns):
    flipped = [
        t.model_copy(update={"direction": Direction.CR}) if t.transaction_id == "TXN-001" else t
        for t in txns
    ]
    assert validate_statement_balance(sd.STATEMENT, flipped)  # a flipped direction breaks it


# --- cascade (T-07..T-10, T-23) -----------------------------------------------------------------


def test_cascade_match_types(decisions):
    mt = {k: v.match_type for k, v in decisions.items()}
    assert mt["TXN-001"] is MatchType.EXACT_REF_AMOUNT
    assert mt["TXN-010"] is MatchType.REF_SURPLUS
    assert mt["TXN-002"] is MatchType.EXACT_REF_AMOUNT
    assert mt["TXN-003"] is MatchType.REF_SURPLUS
    assert mt["TXN-005"] is MatchType.PARTIAL_REF
    assert mt["TXN-007"] is MatchType.EXACT_REF_AMOUNT
    assert mt["TXN-011"] is MatchType.EXACT_REF_AMOUNT
    assert mt["TXN-012"] is MatchType.EXACT_REF_AMOUNT
    assert mt["TXN-004"] is MatchType.NON_INVOICE
    assert mt["TXN-006"] is MatchType.NON_INVOICE
    assert mt["TXN-009"] is MatchType.NON_INVOICE


def test_txn008_not_matched_to_inv105_despite_equal_amount(decisions):
    d = decisions["TXN-008"]
    assert d.match_type is MatchType.UNMATCHED
    assert d.invoice_id is None
    assert d.raises is ExceptionType.UNMATCHED_BANK_DEBIT


def test_txn004_credit_never_matches_an_invoice(decisions):
    assert decisions["TXN-004"].invoice_id is None


def test_amount_alone_never_matches(txns):
    # A debit to the wrong payee with INV-106's exact amount must not match INV-106.
    stray = txns[0].model_copy(
        update={
            "transaction_id": "TXN-900", "description": "SOMEONE ELSE", "invoice_reference": None,
            "amount": D("59000.00"), "txn_category": TxnCategory.VENDOR_PAYMENT,
        }
    )  # fmt: skip
    only = [d for d in run_cascade([stray], sd.INVOICES)]
    assert only[0].match_type is MatchType.UNMATCHED


def test_overpayment_payment_above_balance_is_candidate(txns):
    big = txns[4].model_copy(  # TXN-005 shape: INV-103, but pays more than the balance
        update={"transaction_id": "TXN-901", "amount": D("200000.00")}
    )
    d = run_cascade([big], sd.INVOICES)[0]
    assert d.match_type is MatchType.FUZZY_CANDIDATE
    assert d.raises is ExceptionType.AMOUNT_MISMATCH
    assert d.review_status is ReviewStatus.PENDING


def test_reference_with_wrong_vendor_is_candidate(txns):
    wrong = txns[0].model_copy(
        update={"transaction_id": "TXN-902", "description": "METRO FACILITIES"}
    )
    d = run_cascade([wrong], sd.INVOICES)[0]
    assert d.match_type is MatchType.FUZZY_CANDIDATE
    assert d.raises is ExceptionType.AMBIGUOUS_MATCH_CANDIDATE


def test_stage3_window_and_widened_window_is_only_candidate(txns):
    noref = txns[6].model_copy(  # METRO FACILITIES, 47200, no reference
        update={"transaction_id": "TXN-903", "invoice_reference": None}
    )
    d0 = run_cascade([noref], sd.INVOICES)[0]  # 2 days after INV-104
    assert d0.match_type is MatchType.VENDOR_AMOUNT_WINDOW
    assert d0.review_status is ReviewStatus.PENDING
    late = noref.model_copy(update={"transaction_date": noref.transaction_date.replace(day=17)})
    outside = run_cascade([late], sd.INVOICES)[0]  # 9 days: outside the window
    assert outside.match_type is MatchType.FUZZY_CANDIDATE  # stage 4: single similar vendor
    assert outside.review_status is ReviewStatus.PENDING
    assert "widened" not in outside.rationale
    widened = run_cascade([late], sd.INVOICES, retry_params(1))[0]
    assert widened.match_type is MatchType.FUZZY_CANDIDATE  # never auto-confirmed
    assert "widened" in widened.rationale
    assert widened.confidence <= D("0.70")


def test_cascade_is_deterministic_and_input_order_independent(txns):
    a = run_cascade(txns, sd.INVOICES)
    b = run_cascade(list(reversed(txns)), sd.INVOICES)
    assert a == b


def test_uncategorized_transaction_is_rejected():
    with pytest.raises(ValueError):
        run_cascade(sd.TRANSACTIONS, sd.INVOICES)


# --- bounded retry (T-11, T-12) -----------------------------------------------------------------


def test_retry_params_change_real_inputs():
    assert retry_params(0) == MatchParams()
    assert retry_params(1).date_window_days == 10
    assert retry_params(2).date_window_days == 15
    assert retry_params(2).fuzzy_min_similarity == D("0.80")


def test_unresolved_set_is_txn008_and_retry_makes_no_progress(txns):
    first = run_cascade(txns, sd.INVOICES, retry_params(0))
    u0 = unresolved_set(first)
    assert [d.transaction_id for d in u0] == ["TXN-008"]
    second = run_cascade(txns, sd.INVOICES, retry_params(1))
    u1 = unresolved_set(second)
    assert [d.transaction_id for d in u1] == ["TXN-008"]
    assert result_hash(u0) == result_hash(u1)  # NO_PROGRESS
    assert result_hash(u0) != result_hash([])


# --- invoice position and overpayment (T-13, T-14, T-15) ----------------------------------------


def test_positions_match_oracle(txns):
    pos = {
        p.invoice_id: p for p in invoice_positions(sd.INVOICES, run_cascade(txns, sd.INVOICES), TOL)
    }
    assert (pos["INV-101"].state, pos["INV-101"].surplus) == (InvoiceState.OVERPAID, D("118000.00"))
    assert (pos["INV-102"].state, pos["INV-102"].surplus) == (InvoiceState.OVERPAID, D("23600.00"))
    assert pos["INV-103"].state is InvoiceState.PARTIAL
    assert pos["INV-103"].outstanding == D("59000.00")
    assert pos["INV-107"].state is InvoiceState.UNPAID
    assert pos["INV-107"].outstanding == D("29500.00")
    assert pos["INV-105"].state is InvoiceState.SETTLED  # TXN-012, not TXN-008
    assert pos["INV-104"].state is InvoiceState.SETTLED
    assert pos["INV-106"].state is InvoiceState.SETTLED


def test_pending_candidates_are_not_counted_as_paid(txns):
    noref = txns[6].model_copy(update={"transaction_id": "TXN-903", "invoice_reference": None})
    decisions = run_cascade([noref], sd.INVOICES)
    pos = invoice_positions([sd.INVOICES[3]], decisions, TOL)[0]
    assert pos.paid == D("0.00")
    assert pos.state is InvoiceState.UNPAID


# --- duplicates (T-16) ---------------------------------------------------------------------------


def test_duplicate_candidates_inv102_and_inv101(txns):
    found = {c.invoice_reference: c for c in find_duplicate_candidates(txns)}
    assert set(found) == {"INV-101", "INV-102"}
    close = found["INV-102"]
    assert (close.original_transaction_id, close.surplus_transaction_id) == ("TXN-002", "TXN-003")
    assert close.severity is Severity.HIGH
    assert close.score == D("1.00")
    far = found["INV-101"]
    assert far.days_apart == 16
    assert far.severity is Severity.MEDIUM  # 16 days: inside the 30-day lookback, not close
    assert far.score == D("0.80")


def test_reversal_lowers_severity(txns):
    reversal = txns[3].model_copy(
        update={
            "transaction_id": "TXN-950", "description": "REFUND PAPER & PENS CO",
            "amount": D("23600.00"), "transaction_date": txns[2].transaction_date,
        }
    )  # fmt: skip
    found = {c.invoice_reference: c for c in find_duplicate_candidates([*txns, reversal])}
    assert found["INV-102"].severity is Severity.LOW
    assert found["INV-102"].reversal_found is True


def test_repeat_outside_lookback_is_not_candidate(txns):
    late = txns[0].model_copy(
        update={
            "transaction_id": "TXN-951",
            "transaction_date": txns[0].transaction_date.replace(month=6),
        }
    )
    refs = {c.surplus_transaction_id for c in find_duplicate_candidates([txns[0], late])}
    assert refs == set()


# --- tax (T-17) -----------------------------------------------------------------------------------


def test_only_inv106_has_a_tax_difference():
    diffs = tax_differences(sd.INVOICES, sd.ACCOUNTING, D("0.01"))
    bad = [d for d in diffs if d.is_mismatch]
    assert [d.invoice_id for d in bad] == ["INV-106"]
    assert bad[0].difference == D("1000.00")
    assert bad[0].total_difference == D("0.00")
    assert len(diffs) == 7


# --- review regressions (12 Dec 2026) ----------------------------------------------------------


def test_t08_fuzzy_reference_is_candidate_not_window_match(txns):
    fuzzy = txns[0].model_copy(update={"transaction_id": "TXN-904", "invoice_reference": "INV101"})
    d = run_cascade([fuzzy], sd.INVOICES)[0]
    assert d.match_type is MatchType.FUZZY_CANDIDATE
    assert d.raises is ExceptionType.AMBIGUOUS_MATCH_CANDIDATE
    assert d.review_status is ReviewStatus.PENDING
    assert d in unresolved_set([d])


def test_credit_before_the_repeat_is_not_a_reversal(txns):
    early = txns[3].model_copy(
        update={
            "transaction_id": "TXN-952", "description": "PAPER & PENS CO",
            "amount": D("23600.00"), "transaction_date": txns[1].transaction_date.replace(day=2),
        }
    )  # fmt: skip
    found = {c.invoice_reference: c for c in find_duplicate_candidates([*txns, early])}
    assert found["INV-102"].reversal_found is False
    assert found["INV-102"].severity is Severity.HIGH


def test_third_payment_is_paired_with_its_predecessor(txns):
    base = txns[1]
    rows = [
        base.model_copy(update={"transaction_id": f"TXN-96{i}", "transaction_date": d})
        for i, d in enumerate(
            [base.transaction_date.replace(day=1), base.transaction_date.replace(day=25)]
        )
    ]
    third = base.model_copy(
        update={
            "transaction_id": "TXN-962",
            "transaction_date": base.transaction_date.replace(month=5, day=15),
        }
    )
    pairs = {
        (c.original_transaction_id, c.surplus_transaction_id)
        for c in find_duplicate_candidates([*rows, third])
    }
    assert pairs == {("TXN-960", "TXN-961"), ("TXN-961", "TXN-962")}


def test_base_window_follows_date_window_at_attempt_zero(txns):
    noref = txns[6].model_copy(
        update={
            "transaction_id": "TXN-905", "invoice_reference": None,
            "transaction_date": txns[6].transaction_date.replace(day=14),
        }
    )  # fmt: skip
    wide = MatchParams(date_window_days=7)  # 6 days after INV-104
    assert run_cascade([noref], sd.INVOICES, wide)[0].match_type is MatchType.VENDOR_AMOUNT_WINDOW


def test_money_rejects_overflow_and_huge_exponents():
    for bad in ("1e30", "10000000000000000.00", "NaN", "Infinity"):
        with pytest.raises(ValueError):
            to_money(bad)
    assert to_money("9999999999999999.99") == D("9999999999999999.99")


def test_total_variance_without_tax_variance_is_flagged():
    entry = sd.ACCOUNTING[0].model_copy(update={"booked_total": D("100000.00")})
    diff = tax_differences([sd.INVOICES[0]], [entry], D("0.01"))[0]
    assert diff.difference == D("0.00")
    assert diff.total_difference == D("18000.00")
    assert diff.is_mismatch is True


def test_tax_tolerance_boundary():
    entry = sd.ACCOUNTING[0].model_copy(update={"booked_tax": D("17999.99")})
    assert tax_differences([sd.INVOICES[0]], [entry], D("0.01"))[0].is_mismatch is False
    assert tax_differences([sd.INVOICES[0]], [entry], D("0.00"))[0].is_mismatch is True


def test_overdrawn_statement_header_is_valid():
    header = sd.STATEMENT.model_copy(update={"opening_balance": D("-10.00")})
    assert StatementHeader.model_validate(header.model_dump()).opening_balance == D("-10.00")


def test_t04_schema_rejects_bad_records():
    base = sd.TRANSACTIONS[0].model_dump()
    for change in ({"amount": D("-1.00")}, {"direction": "XX"}, {"transaction_id": ""}):
        with pytest.raises(ValidationError):
            BankTransaction.model_validate({**base, **change})
    with pytest.raises(ValidationError):
        BankTransaction.model_validate({k: v for k, v in base.items() if k != "amount"})
    with pytest.raises(ValidationError):
        BankTransaction.model_validate({**base, "amount": 1.5})


def test_t17_bound_is_exhausted_by_a_changing_fixture(txns):
    """A fixture whose unresolved set changes every attempt keeps retrying until the bound."""
    hashes = []
    for attempt in range(3):
        extra = [
            txns[7].model_copy(update={"transaction_id": f"TXN-97{i}"}) for i in range(attempt)
        ]
        hashes.append(
            result_hash(
                unresolved_set(run_cascade([*txns, *extra], sd.INVOICES, retry_params(attempt)))
            )
        )
    assert len(set(hashes)) == 3  # progress each time: only the bound (2 retries) stops the loop


# --- retry decision (T-17) ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("attempt", "unresolved", "max_retries", "same_hash", "retry", "outcome"),
    [
        (0, 0, 2, False, False, "RESOLVED"),
        (0, 1, 2, False, True, "UNRESOLVED"),  # first retry needs no hash comparison
        (0, 1, 0, False, False, "EXHAUSTED"),  # no retries allowed
        (1, 1, 2, True, False, "NO_PROGRESS"),  # same unresolved set as attempt 0
        (1, 1, 2, False, True, "UNRESOLVED"),  # progress: continue
        (2, 1, 2, False, False, "EXHAUSTED"),  # bound reached even with progress
        (1, 0, 2, True, False, "RESOLVED"),  # resolved wins over a same hash
    ],
)
def test_decide_retry_table(attempt, unresolved, max_retries, same_hash, retry, outcome):
    from app.domain.matching import decide_retry

    verdict = decide_retry(
        attempt_no=attempt,
        unresolved_count=unresolved,
        max_retries=max_retries,
        result_hash="a" if same_hash else "b",
        previous_hash=None if attempt == 0 else "a",
    )
    assert (verdict.retry, verdict.outcome) == (retry, outcome)
