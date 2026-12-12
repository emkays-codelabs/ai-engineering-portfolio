"""Exception rules (docs/LLD.md section 6): pure functions from decisions to findings.

Wording is "candidate" and "flag", never "fraud": a duplicate or a flag is a reason to look, not
a conclusion. Nothing here reads a database, deletes, reverses or changes a record.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from decimal import Decimal

from app.domain.matching import COUNTED_MATCH_TYPES, WRONG_PAYEE_RATIONALE
from app.domain.money import ZERO, sum_money
from app.domain.normalization import normalize_name, normalize_reference
from app.schemas.enums import (
    Direction,
    ExceptionType,
    InvoiceState,
    MatchType,
    Severity,
    TxnCategory,
)
from app.schemas.findings import (
    DuplicateCandidate,
    ExceptionFinding,
    InvoicePosition,
    MatchDecision,
    SourceLink,
    TaxDifference,
)
from app.schemas.records import BankTransaction, Invoice

TXN = "BANK_TRANSACTION"
INV = "INVOICE"

FLAGS = (
    "MISSING_REFERENCE",
    "VENDOR_WITHOUT_INVOICES",
    "AMOUNT_EQUALS_UNRELATED_INVOICE",
    "REPEATED_PAYMENT",
    "UNUSUAL_AMOUNT",
    "UNKNOWN_VENDOR",
)


def _txn(tid: str, role: str = "EVIDENCE") -> SourceLink:
    return SourceLink(source_type=TXN, source_id=tid, role=role)


def _inv(iid: str, role: str = "EVIDENCE") -> SourceLink:
    return SourceLink(source_type=INV, source_id=iid, role=role)


def _s(value: Decimal) -> str:
    return f"{value:.2f}"


def suspicion_flags(
    txn: BankTransaction,
    *,
    transactions: Sequence[BankTransaction],
    invoices: Sequence[Invoice],
    vendor_names: Iterable[str],
    unusual_multiple: int = 5,
) -> list[str]:
    """Flags for one vendor-style debit. A flag is a reason to look, not a verdict."""
    if txn.direction is not Direction.DR or txn.txn_category not in (
        TxnCategory.VENDOR_PAYMENT,
        TxnCategory.OTHER,
    ):
        return []
    payee = normalize_name(txn.description)
    ref = normalize_reference(txn.invoice_reference)
    invoice_ids = {normalize_reference(i.invoice_id) for i in invoices}
    flags: list[str] = []
    reference_unusable = not ref or ref not in invoice_ids
    if reference_unusable:
        flags.append("MISSING_REFERENCE")
    vendors = {normalize_name(v) for v in vendor_names}
    if payee in vendors and not any(normalize_name(i.vendor_name) == payee for i in invoices):
        flags.append("VENDOR_WITHOUT_INVOICES")
    # Only meaningful when nothing else identifies the invoice: a valid reference explains the
    # amount, and a coincidence with another vendor's invoice is not a reason to look.
    if reference_unusable and any(
        i.total_amount == txn.amount and normalize_name(i.vendor_name) != payee for i in invoices
    ):
        flags.append("AMOUNT_EQUALS_UNRELATED_INVOICE")
    others = [
        t
        for t in transactions
        if t.transaction_id != txn.transaction_id
        and t.direction is Direction.DR
        and normalize_name(t.description) == payee
    ]
    if ref and any(
        normalize_reference(t.invoice_reference) == ref and t.amount == txn.amount for t in others
    ):
        flags.append("REPEATED_PAYMENT")
    if others:
        average = sum_money(t.amount for t in others) / len(others)
        if txn.amount > average * unusual_multiple:
            flags.append("UNUSUAL_AMOUNT")
    if txn.txn_category is TxnCategory.OTHER:
        flags.append("UNKNOWN_VENDOR")
    return flags


def overpayment_findings(
    positions: Sequence[InvoicePosition], decisions: Sequence[MatchDecision]
) -> list[ExceptionFinding]:
    out = []
    for p in positions:
        if p.state is not InvoiceState.OVERPAID:
            continue
        paid_by = sorted(
            d.transaction_id
            for d in decisions
            if d.invoice_id == p.invoice_id and d.match_type in COUNTED_MATCH_TYPES
        )
        out.append(
            ExceptionFinding(
                exception_type=ExceptionType.OVERPAYMENT,
                severity=Severity.HIGH,
                amount=p.surplus,
                explanation=(
                    f"{p.invoice_id} was paid {_s(p.paid)} against a total of {_s(p.total)}; "
                    f"the surplus is {_s(p.surplus)}."
                ),
                sources=(*(_txn(t) for t in paid_by), _inv(p.invoice_id)),
                subject_ids=(p.invoice_id,),
                related_invoice_id=p.invoice_id,
                evidence={
                    "invoice_total": _s(p.total),
                    "paid": _s(p.paid),
                    "surplus": _s(p.surplus),
                    "transactions": paid_by,
                },
            )
        )
    return out


def partial_findings(
    positions: Sequence[InvoicePosition], decisions: Sequence[MatchDecision]
) -> list[ExceptionFinding]:
    out = []
    for p in positions:
        if p.state is not InvoiceState.PARTIAL:
            continue
        paid_by = sorted(
            d.transaction_id
            for d in decisions
            if d.invoice_id == p.invoice_id and d.match_type in COUNTED_MATCH_TYPES
        )
        out.append(
            ExceptionFinding(
                exception_type=ExceptionType.PARTIAL_PAYMENT,
                severity=Severity.MEDIUM,
                amount=p.outstanding,
                explanation=(
                    f"{p.invoice_id} is partly paid: {_s(p.paid)} of {_s(p.total)}; "
                    f"{_s(p.outstanding)} is outstanding."
                ),
                sources=(*(_txn(t) for t in paid_by), _inv(p.invoice_id)),
                subject_ids=(p.invoice_id,),
                related_invoice_id=p.invoice_id,
                evidence={
                    "invoice_total": _s(p.total),
                    "paid": _s(p.paid),
                    "outstanding": _s(p.outstanding),
                },
            )
        )
    return out


def unpaid_findings(
    positions: Sequence[InvoicePosition], decisions: Sequence[MatchDecision] = ()
) -> list[ExceptionFinding]:
    """An invoice with no CONFIRMED payment. Pending candidates do not count as paid, so the
    finding stays open and names them: a reviewer sees both facts."""
    pending: dict[str, list[str]] = defaultdict(list)
    for d in decisions:
        if d.invoice_id and d.match_type in (
            MatchType.VENDOR_AMOUNT_WINDOW,
            MatchType.FUZZY_CANDIDATE,
        ):
            pending[d.invoice_id].append(d.transaction_id)
    return [
        ExceptionFinding(
            exception_type=ExceptionType.UNPAID_INVOICE,
            severity=Severity.MEDIUM,
            amount=p.outstanding,
            explanation=(
                f"{p.invoice_id} has no confirmed payment; {_s(p.outstanding)} is outstanding."
            ),
            sources=(_inv(p.invoice_id),),
            related_invoice_id=p.invoice_id,
            subject_ids=(p.invoice_id,),
            evidence={
                "invoice_total": _s(p.total),
                "outstanding": _s(p.outstanding),
                "pending_candidates": sorted(set(pending.get(p.invoice_id, []))),
            },
        )
        for p in positions
        if p.state is InvoiceState.UNPAID
    ]


def duplicate_findings(
    candidates: Sequence[DuplicateCandidate], invoice_ids: set[str]
) -> list[ExceptionFinding]:
    out = []
    for c in candidates:
        ref = c.invoice_reference
        out.append(
            ExceptionFinding(
                exception_type=ExceptionType.DUPLICATE_PAYMENT_CANDIDATE,
                severity=c.severity,
                amount=c.amount,
                explanation=(
                    f"Candidate duplicate: {c.surplus_transaction_id} repeats "
                    f"{c.original_transaction_id} ({_s(c.amount)} for {ref}, {c.days_apart} days "
                    "apart). This is a candidate for review, not a finding of fraud."
                ),
                sources=(
                    _txn(c.original_transaction_id, "ORIGINAL"),
                    _txn(c.surplus_transaction_id, "SURPLUS"),
                ),
                related_transaction_id=c.surplus_transaction_id,
                related_invoice_id=ref if ref in invoice_ids else None,
                evidence={
                    "score": f"{c.score:.2f}",
                    "days_apart": c.days_apart,
                    "reversal_found": c.reversal_found,
                    "signals": list(c.signals),
                },
            )
        )
    return out


def unmatched_findings(
    decisions: Sequence[MatchDecision],
    flags_by_txn: dict[str, list[str]],
    transactions: dict[str, BankTransaction],
) -> list[ExceptionFinding]:
    out = []
    for d in decisions:
        if d.match_type is not MatchType.UNMATCHED:
            continue
        t = transactions[d.transaction_id]
        flags = flags_by_txn.get(t.transaction_id, [])
        out.append(
            ExceptionFinding(
                exception_type=ExceptionType.UNMATCHED_BANK_DEBIT,
                severity=Severity.HIGH,
                amount=t.amount,
                explanation=(
                    f"{t.transaction_id} paid {_s(t.amount)} to {t.description} and matches no "
                    f"invoice by reference, vendor, amount and date. "
                    f"Flags: {', '.join(flags) or 'none'}."
                ),
                sources=(_txn(t.transaction_id),),
                related_transaction_id=t.transaction_id,
                evidence={"flags": flags, "reference": t.invoice_reference or ""},
            )
        )
    return out


def candidate_findings(
    decisions: Sequence[MatchDecision], transactions: dict[str, BankTransaction]
) -> list[ExceptionFinding]:
    """FUZZY_CANDIDATE rows: AMOUNT_MISMATCH when the reference names the invoice and the vendor
    agrees but the amount is too large; otherwise AMBIGUOUS_MATCH_CANDIDATE (one per
    transaction)."""
    by_txn: dict[str, list[MatchDecision]] = defaultdict(list)
    for d in decisions:
        if d.match_type is MatchType.FUZZY_CANDIDATE:
            by_txn[d.transaction_id].append(d)
    out = []
    for tid, rows in sorted(by_txn.items()):
        t = transactions[tid]
        invoice_ids = sorted({r.invoice_id for r in rows if r.invoice_id})
        ref = normalize_reference(t.invoice_reference)
        exact_reference = len(invoice_ids) == 1 and ref == normalize_reference(invoice_ids[0])
        wrong_vendor = any(r.rationale == WRONG_PAYEE_RATIONALE for r in rows)
        kind = (
            ExceptionType.AMOUNT_MISMATCH
            if exact_reference and not wrong_vendor
            else ExceptionType.AMBIGUOUS_MATCH_CANDIDATE
        )
        out.append(
            ExceptionFinding(
                exception_type=kind,
                severity=Severity.MEDIUM,
                amount=t.amount,
                explanation=(
                    f"{tid} ({_s(t.amount)}) is only a candidate for {', '.join(invoice_ids)}: "
                    f"{rows[0].rationale}. A reviewer must confirm; nothing was matched."
                ),
                sources=(_txn(tid), *(_inv(i) for i in invoice_ids)),
                subject_ids=(tid,),
                related_transaction_id=tid,
                related_invoice_id=invoice_ids[0] if len(invoice_ids) == 1 else None,
                evidence={"candidate_invoices": invoice_ids, "confidence": _s(rows[0].confidence)},
            )
        )
    return out


def unknown_vendor_findings(
    decisions: Sequence[MatchDecision], transactions: dict[str, BankTransaction]
) -> list[ExceptionFinding]:
    out = []
    for d in decisions:
        t = transactions[d.transaction_id]
        if d.match_type is MatchType.NON_INVOICE and t.txn_category is TxnCategory.OTHER:
            out.append(
                ExceptionFinding(
                    exception_type=ExceptionType.UNKNOWN_VENDOR_OR_REFERENCE,
                    severity=Severity.HIGH,
                    amount=t.amount,
                    explanation=(
                        f"{t.transaction_id} paid {_s(t.amount)} to {t.description}, who is not a "
                        "known vendor."
                    ),
                    sources=(_txn(t.transaction_id),),
                    related_transaction_id=t.transaction_id,
                    evidence={"payee": t.description},
                )
            )
    return out


def suspicious_findings(
    flags_by_txn: dict[str, list[str]],
    covered: set[str],
    transactions: dict[str, BankTransaction],
) -> list[ExceptionFinding]:
    """Flagged transactions that no other exception already explains."""
    out = []
    for tid, flags in sorted(flags_by_txn.items()):
        if not flags or tid in covered:
            continue
        t = transactions[tid]
        out.append(
            ExceptionFinding(
                exception_type=ExceptionType.SUSPICIOUS_TRANSACTION,
                severity=Severity.MEDIUM if len(flags) >= 2 else Severity.LOW,
                amount=t.amount,
                explanation=(
                    f"{tid} carries flags {', '.join(flags)}; "
                    "flags are reasons to look, not a conclusion."
                ),
                sources=(_txn(tid),),
                related_transaction_id=tid,
                evidence={"flags": flags},
            )
        )
    return out


def tax_findings(differences: Sequence[TaxDifference]) -> list[ExceptionFinding]:
    """TAX_MISMATCH per invoice whose tax or total differs from the books beyond tolerance.

    The amount is the signed tax difference (invoice minus booked). The accounting entry is
    referenced by its record key, the stable identifier of the booking.
    """
    out = []
    for d in differences:
        if not d.is_mismatch:
            continue
        out.append(
            ExceptionFinding(
                exception_type=ExceptionType.TAX_MISMATCH,
                severity=Severity.MEDIUM,
                amount=d.difference,
                explanation=(
                    f"{d.invoice_id}: invoice tax {_s(d.invoice_tax)} but booked tax "
                    f"{_s(d.booked_tax)} (difference {_s(d.difference)}; total difference "
                    f"{_s(d.total_difference)})."
                ),
                sources=(
                    _inv(d.invoice_id),
                    SourceLink(source_type="ACCOUNTING_ENTRY", source_id=d.entry_key),
                ),
                related_invoice_id=d.invoice_id,
                evidence={
                    "invoice_tax": _s(d.invoice_tax),
                    "booked_tax": _s(d.booked_tax),
                    "difference": _s(d.difference),
                    "total_difference": _s(d.total_difference),
                },
            )
        )
    return out


def detect_findings(
    *,
    transactions: Sequence[BankTransaction],
    invoices: Sequence[Invoice],
    vendor_names: Iterable[str],
    decisions: Sequence[MatchDecision],
    positions: Sequence[InvoicePosition],
    duplicates: Sequence[DuplicateCandidate],
    unusual_multiple: int = 5,
) -> list[ExceptionFinding]:
    """All SENTRIX findings from the latest attempt. Tax findings belong to TAXORA."""
    vendors = list(vendor_names)
    by_id = {t.transaction_id: t for t in transactions}
    flags = {
        t.transaction_id: suspicion_flags(
            t,
            transactions=transactions,
            invoices=invoices,
            vendor_names=vendors,
            unusual_multiple=unusual_multiple,
        )
        for t in transactions
    }
    findings = [
        *overpayment_findings(positions, decisions),
        *duplicate_findings(duplicates, {i.invoice_id for i in invoices}),
        *partial_findings(positions, decisions),
        *unmatched_findings(decisions, flags, by_id),
        *unpaid_findings(positions, decisions),
        *candidate_findings(decisions, by_id),
        *unknown_vendor_findings(decisions, by_id),
    ]
    covered = {s.source_id for f in findings for s in f.sources if s.source_type == TXN}
    # A pending candidate already waits for a reviewer, so its transaction is covered too.
    covered |= {
        d.transaction_id
        for d in decisions
        if d.match_type in (MatchType.VENDOR_AMOUNT_WINDOW, MatchType.FUZZY_CANDIDATE)
    }
    # An overpayment covers its payments, but a flag on a transaction that only an overpayment or
    # duplicate explains is explained: that is what "covered" means.
    findings += suspicious_findings(flags, covered, by_id)
    return findings


__all__ = ["FLAGS", "ZERO", "detect_findings", "suspicion_flags"]
