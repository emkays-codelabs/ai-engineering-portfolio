"""Duplicate-payment candidates (docs/LLD.md section 7). A candidate is never confirmed fraud."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.domain.normalization import normalize_name, normalize_reference
from app.schemas.enums import Direction, Severity, TxnCategory
from app.schemas.findings import DuplicateCandidate
from app.schemas.records import BankTransaction

_BASE = Decimal("0.50")


@dataclass(frozen=True)
class DuplicateParams:
    close_days: int = 3
    lookback_days: int = 30


def _reversal_exists(
    transactions: Sequence[BankTransaction], repeat: BankTransaction, ref: str, payee: str
) -> bool:
    """A credit of equal amount, on or after the repeat, naming the reference or the vendor."""
    for t in transactions:
        if t.direction is not Direction.CR or t.amount != repeat.amount:
            continue
        if t.transaction_date < repeat.transaction_date:
            continue
        if normalize_reference(t.invoice_reference) == ref or payee in normalize_name(
            t.description
        ):
            return True
    return False


def find_duplicate_candidates(
    transactions: Sequence[BankTransaction], params: DuplicateParams = DuplicateParams()
) -> list[DuplicateCandidate]:
    """Pair each repeat payment with its predecessor (same reference, vendor and amount).

    Score starts at 0.50: +0.20 same amount, +0.20 within `close_days`, +0.10 same mode,
    -0.40 when a reversal or credit exists. Severity: LOW with a reversal, else HIGH when close,
    else MEDIUM within the lookback. Repeats beyond the lookback are not candidates. Nothing is
    deleted or reversed; the score is an uncalibrated default.
    """
    groups: dict[tuple[str, str, Decimal], list[BankTransaction]] = defaultdict(list)
    for t in transactions:
        ref = normalize_reference(t.invoice_reference)
        if t.direction is Direction.DR and t.txn_category is TxnCategory.VENDOR_PAYMENT and ref:
            groups[(ref, normalize_name(t.description), t.amount)].append(t)

    candidates: list[DuplicateCandidate] = []
    for (ref, payee, amount), members in sorted(groups.items()):
        ordered = sorted(members, key=lambda t: (t.transaction_date, t.transaction_id))
        for original, repeat in zip(ordered, ordered[1:], strict=False):
            days = (repeat.transaction_date - original.transaction_date).days
            if days > params.lookback_days:
                continue
            score = _BASE + Decimal("0.20")
            signals = ["SAME_REFERENCE_VENDOR_AMOUNT"]
            close = days <= params.close_days
            if close:
                score += Decimal("0.20")
                signals.append("CLOSE_IN_TIME")
            if repeat.mode.upper() == original.mode.upper():
                score += Decimal("0.10")
                signals.append("SAME_MODE")
            if repeat.bank_reference != original.bank_reference:
                signals.append("DISTINCT_BANK_REFERENCES")
            reversal = _reversal_exists(transactions, repeat, ref, payee)
            if reversal:
                score -= Decimal("0.40")
                signals.append("REVERSAL_FOUND")
            severity = Severity.LOW if reversal else Severity.HIGH if close else Severity.MEDIUM
            candidates.append(
                DuplicateCandidate(
                    invoice_reference=ref,
                    original_transaction_id=original.transaction_id,
                    surplus_transaction_id=repeat.transaction_id,
                    amount=amount,
                    days_apart=days,
                    score=score,
                    severity=severity,
                    reversal_found=reversal,
                    signals=tuple(signals),
                )
            )
    return candidates
