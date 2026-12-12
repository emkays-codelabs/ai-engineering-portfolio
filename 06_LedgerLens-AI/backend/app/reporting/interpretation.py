"""AI Audit Intelligence: what the results tell us (ADR-15).

Observations are computed here from `ReportData`, so they are deterministic, always present and
carry the finding, transaction and invoice ids they rest on. A model is optional and only
rewords one overview paragraph: its text must pass `validate_explanation` (known ids, numbers
that already exist in the facts, no conclusions). Any refusal, invalid answer or fault keeps the
deterministic overview. Nothing here approves, resolves or confirms anything.
"""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING, Any

from app.domain.exposure import Exposure
from app.reporting.data import Interpretation, Observation
from app.reporting.labels import inr
from app.reporting.narrative import DISCLAIMER, model_label, validated_explanation

if TYPE_CHECKING:
    from app.reporting.data import FindingRow, ReportData

_NOTE = "Computed from stored records; the interpretation is not a verified audit conclusion."


def _ids(rows: list[FindingRow]) -> tuple[int, ...]:
    return tuple(r.exception_id for r in rows)


def _txns(rows: list[FindingRow]) -> tuple[str, ...]:
    return tuple(sorted({t for r in rows for t in r.transaction_ids}))


def _invs(rows: list[FindingRow]) -> tuple[str, ...]:
    return tuple(sorted({r.related_invoice for r in rows if r.related_invoice}))


def _of(data: ReportData, *types: str) -> list[FindingRow]:
    return [f for f in data.findings if f.exception_type in types]


def _observations(data: ReportData) -> list[Observation]:
    ex: Exposure | None = data.exposure
    out: list[Observation] = []
    k = data.kpis
    if not data.findings:
        return [Observation("No findings", "The run produced no findings.", "FACT",
                            basis="count of stored findings = 0", uncertainty=_NOTE)]  # fmt: skip
    sev = ", ".join(f"{n} {s.title()}" for s, n in sorted(k.by_severity.items()))
    out.append(Observation(
        "Overall picture",
        f"{k.total} findings ({sev}); {k.open} open, {k.resolved} resolved; they involve "
        f"{k.affected_transactions} bank transactions and {k.affected_invoices} invoices.",
        "FACT", finding_ids=_ids(list(data.findings)), basis="counts of stored findings",
    ))  # fmt: skip
    high = [f for f in data.findings if f.severity == "HIGH"]
    if high:
        out.append(Observation(
            "Most significant findings",
            "High-severity findings: " + "; ".join(f"#{f.exception_id} {f.title}"
            + (f" ({inr(f.amount)})" if f.amount else "") for f in high) + ".",
            "FACT", finding_ids=_ids(high), transaction_ids=_txns(high),
            invoice_ids=_invs(high), basis="severity assigned by the detection rules",
        ))  # fmt: skip
    repeated = Counter(t for f in data.findings for t in f.transaction_ids)
    multi = sorted(t for t, n in repeated.items() if n > 1)
    if multi:
        rows = [f for f in data.findings if set(f.transaction_ids) & set(multi)]
        out.append(Observation(
            "Records implicated more than once",
            f"Transactions {', '.join(multi)} appear in more than one finding, so the findings "
            "describe overlapping events and their amounts must not be added together.",
            "FACT", finding_ids=_ids(rows), transaction_ids=tuple(multi),
            basis="transactions shared across findings",
        ))  # fmt: skip
    dups = _of(data, "DUPLICATE_PAYMENT_CANDIDATE")
    if dups:
        out.append(Observation(
            "Duplicate-payment candidates",
            "Two payments reference the same invoice, which is a reason to ask the vendor. It is "
            "a candidate, not confirmed fraud: a split payment, a reissued payment or an "
            "allocation error would look the same in the bank data.",
            "AI_INTERPRETATION", finding_ids=_ids(dups), transaction_ids=_txns(dups),
            invoice_ids=_invs(dups), amount=f"{ex.amount('DUPLICATE_CANDIDATE'):.2f}" if ex else "",
            basis="amount of the second payment of each pair",
            uncertainty="The bank data cannot show the vendor's intent or a credit note.",
        ))  # fmt: skip
    over = _of(data, "OVERPAYMENT")
    if over and ex:
        out.append(Observation(
            "Overpayment analysis",
            f"Confirmed matches pay {len(_invs(over))} invoice(s) more than their total; the "
            f"surplus is INR {ex.amount('OVERPAYMENT_SURPLUS'):,.2f}. Duplicate candidates on the "
            "same invoices describe the same surplus and are counted once.",
            "FACT", finding_ids=_ids(over), transaction_ids=_txns(over), invoice_ids=_invs(over),
            amount=f"{ex.amount('OVERPAYMENT_SURPLUS'):.2f}",
            basis="paid by confirmed matches minus invoice total",
            uncertainty="Recoverability depends on the vendor's confirmation.",
        ))  # fmt: skip
    pend = _of(data, "PARTIAL_PAYMENT", "UNPAID_INVOICE")
    if pend and ex:
        out.append(Observation(
            "Outstanding invoice exposure",
            f"INR {ex.amount('OUTSTANDING_INVOICE'):,.2f} remains outstanding on "
            f"{len(_invs(pend))} invoice(s). This is money possibly still owed, not money lost.",
            "FACT", finding_ids=_ids(pend), transaction_ids=_txns(pend), invoice_ids=_invs(pend),
            amount=f"{ex.amount('OUTSTANDING_INVOICE'):.2f}",
            basis="invoice total minus confirmed payments",
            uncertainty="Payment terms and due dates are not in the stored data.",
        ))  # fmt: skip
    unm = _of(data, "UNMATCHED_BANK_DEBIT")
    if unm and ex:
        out.append(Observation(
            "Unmatched bank debit",
            "A bank debit matches no invoice by reference, vendor, amount and date. An amount "
            "equal to an unrelated invoice is not a reason to match it.",
            "AI_INTERPRETATION", finding_ids=_ids(unm), transaction_ids=_txns(unm),
            amount=f"{ex.amount('UNMATCHED_DEBIT'):.2f}", basis="debit amount",
            uncertainty="The payee's purpose is unknown until supporting documents are obtained.",
        ))  # fmt: skip
    tax = _of(data, "TAX_MISMATCH")
    if tax and ex:
        out.append(Observation(
            "Tax and accounting discrepancy",
            f"Invoice tax and booked tax differ by INR {ex.amount('TAX_VARIANCE'):,.2f} in total. "
            "This is an accounting difference, not a cash payment.",
            "FACT", finding_ids=_ids(tax), invoice_ids=_invs(tax),
            amount=f"{ex.amount('TAX_VARIANCE'):.2f}", basis="invoice CGST + SGST minus booked tax",
        ))  # fmt: skip
    return out


def _priorities(data: ReportData) -> tuple[str, ...]:
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    live = [f for f in data.findings if f.status in ("OPEN", "UNDER_REVIEW")]
    live.sort(key=lambda f: (order.get(f.severity, 3), f.exception_id))
    return tuple(
        f"Start with #{f.exception_id} {f.title} ({f.severity.title()}): {f.decision_needed}"
        for f in live[:5]
    )


def _risks(data: ReportData) -> tuple[str, ...]:
    risks = []
    live = [f for f in data.findings if f.status in ("OPEN", "UNDER_REVIEW")]
    if live:
        risks.append(f"{len(live)} finding(s) are still open or under review.")
    waiting = [f for f in live if not f.actions]
    if waiting:
        risks.append(f"{len(waiting)} finding(s) have no recorded follow-up action.")
    weak = [f for f in data.findings if not f.evidence_complete]
    if weak:
        risks.append(f"{len(weak)} finding(s) have incomplete evidence.")
    return tuple(risks)


def build_interpretation(data: ReportData, llm: Any | None = None) -> Interpretation:
    obs = _observations(data)
    k = data.kpis
    overview = (
        f"{k.total} findings were recorded: {k.open} open and {k.resolved} resolved. "
        "Amounts are shown per category and are not added into one total. " + DISCLAIMER
    )
    source, model = "DETERMINISTIC", ""
    if llm is not None and data.findings:
        facts = {"findings": str(k.total), "open": str(k.open), "resolved": str(k.resolved),
                 "ids": ", ".join(f"#{f.exception_id}" for f in data.findings)}  # fmt: skip
        ids = [str(f.exception_id) for f in data.findings] + sorted(
            {t for f in data.findings for t in f.transaction_ids}
        )
        text = validated_explanation(llm, facts, ids)
        if text is not None:
            overview, source, model = f"{text} {DISCLAIMER}", "LLM", model_label(llm)
    return Interpretation(
        observations=tuple(obs), overview=overview, overview_source=source,
        overview_model=model, priorities=_priorities(data), risks=_risks(data),
    )  # fmt: skip
