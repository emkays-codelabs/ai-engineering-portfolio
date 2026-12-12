"""Financial exposure for a run, without double counting (ADR-15, docs/plans/PART_A_DESIGN.md).

Finding amounts are not additive: one overpayment is also reported as a duplicate-payment
candidate. Exposure is therefore built from invoice positions and distinct records, and every
overlap is listed instead of added. Heterogeneous categories are never summed into one total,
except `payment_side`, whose definition is stated. Pure functions; no database, no LLM.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.domain.money import ZERO, sum_money
from app.schemas.enums import ExceptionType


@dataclass(frozen=True)
class FindingFact:
    exception_id: int
    exception_type: str
    amount: Decimal | None
    invoice_id: str | None
    transaction_ids: frozenset[str]


@dataclass(frozen=True)
class PositionFact:
    invoice_id: str
    surplus: Decimal
    outstanding: Decimal


@dataclass(frozen=True)
class CategoryExposure:
    key: str
    label: str
    amount: Decimal
    basis: str  # the formula in words
    invoice_ids: tuple[str, ...]
    transaction_ids: tuple[str, ...]
    finding_ids: tuple[int, ...]


@dataclass(frozen=True)
class Overlap:
    covered_finding_id: int
    covering_finding_id: int
    shared_amount: Decimal
    invoice_id: str
    transaction_ids: tuple[str, ...]
    note: str


@dataclass(frozen=True)
class Exposure:
    gross_finding_amount: Decimal  # sum of finding amounts: NOT an exposure
    categories: tuple[CategoryExposure, ...]
    overlaps: tuple[Overlap, ...]
    payment_side: Decimal
    payment_side_basis: str

    def amount(self, key: str) -> Decimal:
        return next((c.amount for c in self.categories if c.key == key), ZERO)


PAYMENT_SIDE_BASIS = (
    "overpayment surplus + unmatched bank debits + the part of any duplicate-payment candidate "
    "not already inside an overpayment finding. Outstanding balances and tax variance are not cash "
    "already paid and are excluded."
)
_DUP = ExceptionType.DUPLICATE_PAYMENT_CANDIDATE.value
_OVER = ExceptionType.OVERPAYMENT.value
_UNMATCHED = ExceptionType.UNMATCHED_BANK_DEBIT.value
_TAX = ExceptionType.TAX_MISMATCH.value


def _sorted(values: Iterable[str]) -> tuple[str, ...]:
    return tuple(sorted(set(values)))


def find_overlaps(findings: Sequence[FindingFact]) -> tuple[Overlap, ...]:
    """A duplicate candidate is covered by an overpayment of the same invoice that already
    contains all of its transactions; the shared amount is the smaller of the two."""
    out: list[Overlap] = []
    overpayments = [f for f in findings if f.exception_type == _OVER and f.invoice_id]
    for dup in (f for f in findings if f.exception_type == _DUP and f.invoice_id):
        for over in overpayments:
            if over.invoice_id == dup.invoice_id and dup.transaction_ids <= over.transaction_ids:
                shared = min(dup.amount or ZERO, over.amount or ZERO)
                out.append(
                    Overlap(
                        covered_finding_id=dup.exception_id,
                        covering_finding_id=over.exception_id,
                        shared_amount=shared,
                        invoice_id=dup.invoice_id or "",
                        transaction_ids=_sorted(dup.transaction_ids),
                        note="The duplicate-payment candidate describes the same surplus as the "
                        "overpayment; it is counted once.",
                    )
                )
                break
    return tuple(out)


def calculate_exposure(
    findings: Sequence[FindingFact], positions: Sequence[PositionFact]
) -> Exposure:
    by_type: dict[str, list[FindingFact]] = {}
    for f in findings:
        by_type.setdefault(f.exception_type, []).append(f)
    overlaps = find_overlaps(findings)

    surplus_pos = [p for p in positions if p.surplus > ZERO]
    over_tx = {t for f in by_type.get(_OVER, []) for t in f.transaction_ids}
    outstanding_pos = [p for p in positions if p.outstanding > ZERO]
    unmatched: dict[frozenset[str], FindingFact] = {}
    for f in by_type.get(_UNMATCHED, []):
        unmatched.setdefault(f.transaction_ids, f)  # one per distinct transaction set
    dups = by_type.get(_DUP, [])
    tax = by_type.get(_TAX, [])

    categories = (
        CategoryExposure(
            "OVERPAYMENT_SURPLUS",
            "Overpayment surplus",
            sum_money(p.surplus for p in surplus_pos),
            "paid by confirmed matches minus invoice total, per overpaid invoice",
            _sorted(p.invoice_id for p in surplus_pos),
            _sorted(over_tx),
            tuple(sorted(f.exception_id for f in by_type.get(_OVER, []))),
        ),
        CategoryExposure(
            "DUPLICATE_CANDIDATE",
            "Duplicate-payment candidates",
            sum_money(f.amount or ZERO for f in dups),
            "amount of the second payment in each candidate pair (a candidate, not a loss; "
            "see overlaps)",
            _sorted(f.invoice_id or "" for f in dups if f.invoice_id),
            _sorted(t for f in dups for t in f.transaction_ids),
            tuple(sorted(f.exception_id for f in dups)),
        ),
        CategoryExposure(
            "OUTSTANDING_INVOICE",
            "Outstanding invoice balance",
            sum_money(p.outstanding for p in outstanding_pos),
            "invoice total minus confirmed payments, for partly paid and unpaid invoices",
            _sorted(p.invoice_id for p in outstanding_pos),
            (),
            tuple(
                sorted(
                    f.exception_id
                    for t in ("PARTIAL_PAYMENT", "UNPAID_INVOICE")
                    for f in by_type.get(t, [])
                )
            ),
        ),
        CategoryExposure(
            "UNMATCHED_DEBIT",
            "Unmatched bank debits",
            sum_money(f.amount or ZERO for f in unmatched.values()),
            "debit amount of each distinct bank transaction with no invoice match",
            (),
            _sorted(t for k in unmatched for t in k),
            tuple(sorted(f.exception_id for f in unmatched.values())),
        ),
        CategoryExposure(
            "TAX_VARIANCE",
            "Tax variance (accounting difference)",
            sum_money(abs(f.amount or ZERO) for f in tax),
            "absolute difference between invoice tax and booked tax; not a cash amount",
            _sorted(f.invoice_id or "" for f in tax if f.invoice_id),
            (),
            tuple(sorted(f.exception_id for f in tax)),
        ),
    )
    shared = sum_money(o.shared_amount for o in overlaps)
    uncovered_dup = sum_money(f.amount or ZERO for f in dups) - shared
    payment_side = (
        sum_money(p.surplus for p in surplus_pos)
        + sum_money(f.amount or ZERO for f in unmatched.values())
        + max(uncovered_dup, ZERO)
    )
    return Exposure(
        gross_finding_amount=sum_money(f.amount or ZERO for f in findings),
        categories=categories,
        overlaps=overlaps,
        payment_side=payment_side,
        payment_side_basis=PAYMENT_SIDE_BASIS,
    )
