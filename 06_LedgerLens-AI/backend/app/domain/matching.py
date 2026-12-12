"""The matching cascade (docs/LLD.md section 5.3) and the bounded-retry helpers (section 5.4).

`run_cascade` is ONE deterministic pass; it is not a retry. A retry is a separate re-execution
with changed `MatchParams` (`retry_params`), judged by `result_hash`. Amount alone never matches:
direction, category, vendor identity and (stage 3) a date window always apply.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from app.domain.idempotency import sha256_hex
from app.domain.money import ZERO, sum_money, within
from app.domain.normalization import normalize_name, normalize_reference, reference_key
from app.domain.similarity import score, similarity, within_one_edit
from app.schemas.enums import Direction, ExceptionType, MatchType, ReviewStatus, TxnCategory
from app.schemas.findings import MatchDecision
from app.schemas.records import BankTransaction, Invoice

# Match types that count as money paid against an invoice (section 6, OVERPAYMENT).
COUNTED_MATCH_TYPES = frozenset(
    {MatchType.EXACT_REF_AMOUNT, MatchType.PARTIAL_REF, MatchType.REF_SURPLUS}
)

WRONG_PAYEE_RATIONALE = "reference matches but the payee differs from the invoice vendor"


def _similarity_note(payee: str, vendor_name: str, threshold: Decimal) -> str:
    """Provenance of a fuzzy nomination: score, algorithm and confidence band (ADR-18)."""
    s = score(payee, normalize_name(vendor_name), threshold)
    return f"vendor-name similarity {s.value} by {s.algorithm}, {s.band} confidence"


_FUZZY_CONFIDENCE = Decimal("0.70")
_NON_INVOICE = {
    TxnCategory.CUSTOMER_RECEIPT,
    TxnCategory.GST_STATUTORY_PAYMENT,
    TxnCategory.BANK_CHARGE,
}


@dataclass(frozen=True)
class MatchParams:
    """Tunable cascade parameters. Defaults are the LLD defaults (decision D-03)."""

    date_window_days: int = 5
    # A stage-3 hit beyond this window is only a candidate; None = `date_window_days`.
    base_date_window_days: int | None = None
    fuzzy_min_similarity: Decimal = Decimal("0.85")
    amount_tolerance: Decimal = Decimal("0.00")

    @property
    def base_window(self) -> int:
        return (
            self.date_window_days
            if self.base_date_window_days is None
            else self.base_date_window_days
        )


def retry_params(attempt: int, base: MatchParams = MatchParams()) -> MatchParams:
    """Parameters for attempt `attempt` (0 = defaults). Each attempt changes real inputs."""
    if attempt < 0:
        raise ValueError("attempt must be >= 0")
    if attempt == 0:
        return base
    if attempt == 1:
        return replace(base, date_window_days=10, base_date_window_days=base.base_window)
    return replace(
        base,
        date_window_days=15,
        base_date_window_days=base.base_window,
        fuzzy_min_similarity=Decimal("0.80"),
    )


def _decision(
    txn: BankTransaction,
    invoice_id: str | None,
    amount: Decimal,
    match_type: MatchType,
    confidence: str,
    rationale: str,
    *,
    pending: bool = False,
    raises: ExceptionType | None = None,
) -> MatchDecision:
    return MatchDecision(
        transaction_id=txn.transaction_id,
        invoice_id=invoice_id,
        matched_amount=amount,
        match_type=match_type,
        confidence=Decimal(confidence),
        rationale=rationale,
        review_status=ReviewStatus.PENDING if pending else ReviewStatus.NOT_REQUIRED,
        raises=raises,
    )


def _days(a: date, b: date) -> int:
    return abs((a - b).days)


def run_cascade(
    transactions: Sequence[BankTransaction],
    invoices: Sequence[Invoice],
    params: MatchParams = MatchParams(),
) -> list[MatchDecision]:
    """One pass over every transaction, chronologically (ties by `transaction_id`)."""
    by_ref = {normalize_reference(i.invoice_id): i for i in invoices}
    paid: dict[str, Decimal] = {i.invoice_id: ZERO for i in invoices}
    tol = params.amount_tolerance
    out: list[MatchDecision] = []

    for txn in sorted(transactions, key=lambda t: (t.transaction_date, t.transaction_id)):
        if txn.txn_category is None:
            raise ValueError(f"{txn.transaction_id} has no category; categorize before matching")
        if txn.txn_category in _NON_INVOICE:
            out.append(
                _decision(
                    txn,
                    None,
                    txn.amount,
                    MatchType.NON_INVOICE,
                    "1.00",
                    f"category {txn.txn_category}: not an invoice payment",
                )
            )
            continue
        if txn.txn_category is TxnCategory.OTHER:
            out.append(
                _decision(
                    txn,
                    None,
                    txn.amount,
                    MatchType.NON_INVOICE,
                    "1.00",
                    "category OTHER: payee is not a known vendor",
                    raises=ExceptionType.UNKNOWN_VENDOR_OR_REFERENCE,
                )
            )
            continue
        if txn.direction is not Direction.DR:
            raise ValueError(f"{txn.transaction_id}: a vendor payment must be a debit")

        payee = normalize_name(txn.description)
        invoice = by_ref.get(normalize_reference(txn.invoice_reference))

        if invoice is not None:
            if normalize_name(invoice.vendor_name) != payee:
                out.append(
                    _decision(
                        txn,
                        invoice.invoice_id,
                        txn.amount,
                        MatchType.FUZZY_CANDIDATE,
                        "0.70",
                        "reference matches but the payee differs from the invoice vendor",
                        pending=True,
                        raises=ExceptionType.AMBIGUOUS_MATCH_CANDIDATE,
                    )
                )
                continue
            remaining = invoice.total_amount - paid[invoice.invoice_id]
            if remaining <= tol:
                paid[invoice.invoice_id] = sum_money([paid[invoice.invoice_id], txn.amount])
                out.append(
                    _decision(
                        txn,
                        invoice.invoice_id,
                        txn.amount,
                        MatchType.REF_SURPLUS,
                        "0.90",
                        f"{invoice.invoice_id} is already fully covered; this payment is surplus",
                    )
                )
            elif within(txn.amount, remaining, tol):
                paid[invoice.invoice_id] = sum_money([paid[invoice.invoice_id], txn.amount])
                out.append(
                    _decision(
                        txn,
                        invoice.invoice_id,
                        txn.amount,
                        MatchType.EXACT_REF_AMOUNT,
                        "1.00",
                        "reference, vendor and remaining balance agree",
                    )
                )
            elif txn.amount < remaining:
                paid[invoice.invoice_id] = sum_money([paid[invoice.invoice_id], txn.amount])
                out.append(
                    _decision(
                        txn,
                        invoice.invoice_id,
                        txn.amount,
                        MatchType.PARTIAL_REF,
                        "0.95",
                        f"amount {txn.amount} is below the remaining balance {remaining}",
                    )
                )
            else:
                out.append(
                    _decision(
                        txn,
                        invoice.invoice_id,
                        txn.amount,
                        MatchType.FUZZY_CANDIDATE,
                        "0.70",
                        f"amount {txn.amount} exceeds the remaining balance {remaining}",
                        pending=True,
                        raises=ExceptionType.AMOUNT_MISMATCH,
                    )
                )
            continue

        # A reference one edit from an invoice id (INV101) is not "no reference": stage 4 owns it.
        ref_key = reference_key(txn.invoice_reference)
        same_key = [i for i in invoices if ref_key and ref_key == reference_key(i.invoice_id)]
        near_ref = same_key or [
            i for i in invoices if ref_key and within_one_edit(ref_key, reference_key(i.invoice_id))
        ]
        if len(near_ref) == 1:
            out.append(
                _decision(
                    txn,
                    near_ref[0].invoice_id,
                    txn.amount,
                    MatchType.FUZZY_CANDIDATE,
                    "0.70",
                    "reference is one edit from an invoice id; a reviewer must confirm",
                    pending=True,
                    raises=ExceptionType.AMBIGUOUS_MATCH_CANDIDATE,
                )
            )
            continue

        # A reference one edit from an invoice id (INV101) is not "no reference": stage 4 owns it.
        ref_key = reference_key(txn.invoice_reference)
        same_key = [i for i in invoices if ref_key and ref_key == reference_key(i.invoice_id)]
        near_ref = same_key or [
            i for i in invoices if ref_key and within_one_edit(ref_key, reference_key(i.invoice_id))
        ]
        if len(near_ref) == 1:
            out.append(
                _decision(
                    txn,
                    near_ref[0].invoice_id,
                    txn.amount,
                    MatchType.FUZZY_CANDIDATE,
                    "0.70",
                    "reference is one edit from an invoice id; a reviewer must confirm",
                    pending=True,
                    raises=ExceptionType.AMBIGUOUS_MATCH_CANDIDATE,
                )
            )
            continue

        # Stage 3: no usable reference; same vendor, open invoice, equal amount, date window.
        window_hits = [
            i
            for i in invoices
            if normalize_name(i.vendor_name) == payee
            and i.total_amount - paid[i.invoice_id] > tol
            and within(txn.amount, i.total_amount - paid[i.invoice_id], tol)
            and _days(txn.transaction_date, i.invoice_date) <= params.date_window_days
        ]
        if len(window_hits) == 1:
            hit = window_hits[0]
            in_base = _days(txn.transaction_date, hit.invoice_date) <= params.base_window
            if in_base:
                out.append(
                    _decision(
                        txn,
                        hit.invoice_id,
                        txn.amount,
                        MatchType.VENDOR_AMOUNT_WINDOW,
                        "0.80",
                        "vendor and amount agree within the date window; no usable reference",
                        pending=True,
                    )
                )
            else:
                out.append(
                    _decision(
                        txn,
                        hit.invoice_id,
                        txn.amount,
                        MatchType.FUZZY_CANDIDATE,
                        "0.70",
                        "found only under a widened date window",
                        pending=True,
                        raises=ExceptionType.AMBIGUOUS_MATCH_CANDIDATE,
                    )
                )
            continue
        if len(window_hits) > 1:
            ids = sorted(i.invoice_id for i in window_hits)
            for invoice_id in ids:  # one pending row per candidate: the reviewer picks, we do not
                out.append(
                    _decision(
                        txn,
                        invoice_id,
                        txn.amount,
                        MatchType.FUZZY_CANDIDATE,
                        "0.70",
                        f"one of several fitting invoices ({', '.join(ids)}); reviewer must choose",
                        pending=True,
                        raises=ExceptionType.AMBIGUOUS_MATCH_CANDIDATE,
                    )
                )
            continue

        # Stage 4: a single fuzzy candidate (one-edit reference or similar vendor name).
        near_vendor = [
            i
            for i in invoices
            if i.total_amount - paid[i.invoice_id] > tol
            and similarity(payee, normalize_name(i.vendor_name)) >= params.fuzzy_min_similarity
        ]
        near = near_vendor if len(near_vendor) == 1 else []
        if near:
            out.append(
                _decision(
                    txn,
                    near[0].invoice_id,
                    txn.amount,
                    MatchType.FUZZY_CANDIDATE,
                    "0.70",
                    "reference or vendor name is close to a single invoice ("
                    + _similarity_note(payee, near[0].vendor_name, params.fuzzy_min_similarity)
                    + ")",
                    pending=True,
                    raises=ExceptionType.AMBIGUOUS_MATCH_CANDIDATE,
                )
            )
            continue

        out.append(
            _decision(
                txn,
                None,
                txn.amount,
                MatchType.UNMATCHED,
                "1.00",
                "no invoice by reference, vendor, amount and date window",
                raises=ExceptionType.UNMATCHED_BANK_DEBIT,
            )
        )
    return out


@dataclass(frozen=True)
class RetryDecision:
    """Outcome of one attempt and whether another attempt follows (docs/LLD.md section 5.4)."""

    retry: bool
    outcome: str  # UNRESOLVED (loop continues), RESOLVED, EXHAUSTED or NO_PROGRESS


def decide_retry(
    *,
    attempt_no: int,
    unresolved_count: int,
    max_retries: int,
    result_hash: str,
    previous_hash: str | None,
) -> RetryDecision:
    """Retry only while U is non-empty, attempts remain and the hash changed since the last one.

    Attempt 0 is the initial cascade; the first retry is allowed without a comparison. From
    attempt 1 on, an unchanged `result_hash` means the changed parameters found nothing new.
    """
    if unresolved_count == 0:
        return RetryDecision(False, "RESOLVED")
    if attempt_no >= 1 and previous_hash is not None and result_hash == previous_hash:
        return RetryDecision(False, "NO_PROGRESS")
    if attempt_no >= max_retries:
        return RetryDecision(False, "EXHAUSTED")
    return RetryDecision(True, "UNRESOLVED")


def unresolved_set(
    decisions: Sequence[MatchDecision], min_confidence_auto: Decimal = Decimal("0.90")
) -> list[MatchDecision]:
    """U: UNMATCHED, or FUZZY_CANDIDATE below the auto-confidence threshold."""
    return [
        d
        for d in decisions
        if d.match_type is MatchType.UNMATCHED
        or (d.match_type is MatchType.FUZZY_CANDIDATE and d.confidence < min_confidence_auto)
    ]


def result_hash(unresolved: Sequence[MatchDecision]) -> str:
    """SHA-256 over the sorted (transaction_id, match_type, invoice_id) of U (no-progress test)."""
    rows = sorted((d.transaction_id, str(d.match_type), d.invoice_id or "") for d in unresolved)
    return sha256_hex("|".join(",".join(r) for r in rows))
