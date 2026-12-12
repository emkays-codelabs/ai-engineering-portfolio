"""Report content: one immutable structure that the CSV, PDF and XLSX writers all render.

Money is carried as decimal strings (or `Decimal` inside `Exposure`), never floats. Everything
comes from stored records and the deterministic domain modules; building it writes nothing.
"""

from __future__ import annotations

import uuid
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.domain.errors import NotFound
from app.domain.exposure import Exposure, FindingFact, PositionFact, calculate_exposure
from app.domain.money import ZERO
from app.domain.overpayment import invoice_positions
from app.reporting import labels
from app.reporting.narrative import follow_up, model_label, narrative_with_llm
from app.repositories import actions as action_repo
from app.repositories import exceptions as exception_repo
from app.repositories import invoices as invoice_repo
from app.repositories import matches as match_repo
from app.repositories import reviews as review_repo
from app.repositories import runs as run_repo
from app.repositories import transactions as txn_repo
from app.tools.evidence import check_evidence, rank
from app.tools.record_mapping import to_decisions, to_invoice


def _c(value: Decimal | None) -> str:
    """Display form with thousands separators (report text only; stored values stay plain)."""
    return "" if value is None else f"{value:,.2f}"


def fmt(value: Decimal | None) -> str:
    return "" if value is None else f"{value:.2f}"


@dataclass(frozen=True)
class SourceRef:
    source_type: str
    source_id: str
    file: str
    page: int | None

    @property
    def label(self) -> str:
        where = f" ({self.file}, page {self.page})" if self.file else ""
        return f"{self.source_type}:{self.source_id}{where}"


@dataclass(frozen=True)
class DecisionRow:
    decision: str
    reviewer: str
    comment: str
    at: str  # ISO timestamp as stored


@dataclass(frozen=True)
class ActionRow:
    action_id: int
    exception_id: int
    description: str
    owner: str
    owner_role: str
    required_evidence: str
    status: str
    due_date: str
    updated_by: str
    updated_at: str


@dataclass(frozen=True)
class FindingRow:
    exception_id: int
    exception_type: str
    severity: str
    status: str
    amount: str
    related_invoice: str
    related_transaction: str
    narrative: str
    narrative_source: str  # TEMPLATE or LLM (validated)
    narrative_model: str  # model id when LLM, else empty
    follow_up: str
    sources: tuple[SourceRef, ...]
    decisions: tuple[str, ...]  # "APPROVE by <reviewer>: <comment>"
    evidence_complete: bool
    # Added in ADR-15; the CSV does not use them.
    vendor: str = ""
    transaction_ids: tuple[str, ...] = ()
    explanation: str = ""
    impact: tuple[tuple[str, str], ...] = ()  # (label, value) lines relevant to the type
    decision_rows: tuple[DecisionRow, ...] = ()
    remedy: str = ""
    evidence_needed: str = ""
    decision_needed: str = ""
    group: str = ""
    usual_role: str = ""
    actions: tuple[ActionRow, ...] = ()

    @property
    def source_ids(self) -> list[str]:
        return [s.source_id for s in self.sources]

    @property
    def title(self) -> str:
        return labels.type_label(self.exception_type)

    @property
    def action_open(self) -> bool:
        return not self.actions or any(
            a.status not in ("COMPLETED", "CANCELLED", "NOT_APPLICABLE") for a in self.actions
        )


@dataclass(frozen=True)
class InvoiceRow:
    invoice_id: str
    vendor: str
    invoice_date: str
    total: str
    paid: str
    outstanding: str
    surplus: str
    state: str
    findings: tuple[int, ...]
    tax: str
    booked_tax: str  # empty when no accounting entry
    tax_variance: str
    source_file: str
    source_page: int | None


@dataclass(frozen=True)
class TransactionRow:
    transaction_id: str
    date: str
    description: str
    debit: str
    credit: str
    reference: str
    invoice_ids: tuple[str, ...]
    match_types: tuple[str, ...]
    findings: tuple[int, ...]
    source_file: str
    source_page: int | None


@dataclass(frozen=True)
class Observation:
    title: str
    text: str
    kind: str  # "FACT" (computed) or "AI_INTERPRETATION" (interpretation of facts)
    finding_ids: tuple[int, ...] = ()
    transaction_ids: tuple[str, ...] = ()
    invoice_ids: tuple[str, ...] = ()
    amount: str = ""
    basis: str = ""
    uncertainty: str = ""


@dataclass(frozen=True)
class Interpretation:
    observations: tuple[Observation, ...] = ()
    overview: str = ""
    overview_source: str = "DETERMINISTIC"  # or "LLM" once validated
    overview_model: str = ""
    priorities: tuple[str, ...] = ()
    risks: tuple[str, ...] = ()


@dataclass(frozen=True)
class Kpis:
    total: int
    by_severity: dict[str, int]
    by_status: dict[str, int]
    open: int
    resolved: int
    affected_transactions: int
    affected_invoices: int


@dataclass(frozen=True)
class ReportData:
    run_id: str
    period_start: date
    period_end: date
    findings: tuple[FindingRow, ...]
    generated_on: date = date(1970, 1, 1)
    classification: str = ""
    exposure: Exposure | None = None
    invoices: tuple[InvoiceRow, ...] = ()
    transactions: tuple[TransactionRow, ...] = ()
    interpretation: Interpretation = field(default_factory=Interpretation)
    limitations: tuple[str, ...] = ()
    metrics: tuple[tuple[str, str, str], ...] = ()  # (name, shown value, how it is worked out)

    @property
    def counts_by_severity(self) -> dict[str, int]:
        return dict(Counter(f.severity for f in self.findings))

    @property
    def kpis(self) -> Kpis:
        txns = {t for f in self.findings for t in f.transaction_ids}
        invs = {f.related_invoice for f in self.findings if f.related_invoice}
        by_status = dict(Counter(f.status for f in self.findings))
        return Kpis(
            total=len(self.findings),
            by_severity=self.counts_by_severity,
            by_status=by_status,
            open=by_status.get("OPEN", 0),
            resolved=by_status.get("RESOLVED", 0),
            affected_transactions=len(txns),
            affected_invoices=len(invs),
        )

    @property
    def management_groups(self) -> tuple[tuple[str, tuple[FindingRow, ...]], ...]:
        """Findings grouped by the kind of decision they need. A finding with a recorded
        RESOLVED or DISMISSED status and a reviewer decision needs no further action *recorded*;
        that is a review outcome, not proof the underlying money issue was corrected."""
        groups: dict[str, list[FindingRow]] = {}
        for f in self.findings:
            done = f.status in ("RESOLVED", "DISMISSED") and f.decision_rows
            groups.setdefault("No further action recommended" if done else f.group, []).append(f)
        return tuple((g, tuple(groups[g])) for g in labels.GROUP_ORDER if g in groups)

    def chart_series(self) -> dict[str, list[tuple[str, int | Decimal]]]:
        """Series for the charts, each present only when it has something meaningful to show."""
        out: dict[str, list[tuple[str, int | Decimal]]] = {}
        sev = Counter(f.severity for f in self.findings)
        out["severity"] = [(s, sev[s]) for s in ("HIGH", "MEDIUM", "LOW") if sev[s]]
        typ = Counter(f.title for f in self.findings)
        out["type"] = sorted(typ.items(), key=lambda kv: (-kv[1], kv[0]))
        status = Counter(f.status for f in self.findings)
        out["status"] = [(s, status[s]) for s in labels.STATUS_LABEL if status[s]]
        if self.exposure is not None:
            out["exposure"] = [
                (c.label, c.amount) for c in self.exposure.categories if c.amount > ZERO
            ]
        vendors = Counter(f.vendor for f in self.findings if f.vendor)
        out["vendor"] = sorted(vendors.items(), key=lambda kv: (-kv[1], kv[0]))
        return out


def _ref(session: Session, source_type: str, source_id: str) -> SourceRef:
    if source_type == "BANK_TRANSACTION":
        rec = txn_repo.get_transaction(session, source_id)
    elif source_type == "INVOICE":
        rec = invoice_repo.get_invoice(session, source_id)
    else:
        rec = None  # accounting entries are seed records without a page
    return SourceRef(
        source_type,
        source_id,
        getattr(rec, "source_file", "") or "",
        getattr(rec, "source_page", None),
    )


def _impact(exc: Any, pos: Any, tax: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    """Only the figures that belong to this finding type; all from stored, deterministic values."""
    t = exc.exception_type
    lines: list[tuple[str, str]] = []
    if t in ("OVERPAYMENT", "PARTIAL_PAYMENT", "UNPAID_INVOICE") and pos is not None:
        lines += [
            ("Invoice amount (INR)", _c(pos.total)),
            ("Paid by matched payments (INR)", _c(pos.paid)),
        ]
        if t == "OVERPAYMENT":
            lines.append(("Surplus (INR)", _c(pos.surplus)))
            lines.append(("Basis", "paid minus invoice amount"))
        else:
            lines.append(("Outstanding (INR)", _c(pos.outstanding)))
            lines.append(("Basis", "invoice amount minus paid"))
    elif t == "DUPLICATE_PAYMENT_CANDIDATE":
        lines += [("Candidate duplicate amount (INR)", _c(exc.amount)),
                  ("Basis", "amount of the second payment, same invoice reference")]  # fmt: skip
        if pos is not None:
            lines.insert(0, ("Invoice amount (INR)", _c(pos.total)))
    elif t == "UNMATCHED_BANK_DEBIT":
        lines += [("Debit amount (INR)", _c(exc.amount)),
                  ("Basis", "no invoice matched by reference, vendor, amount, date")]  # fmt: skip
    elif t == "TAX_MISMATCH" and exc.related_invoice_id in tax:
        inv_tax, booked = tax[exc.related_invoice_id]
        lines += [("Invoice tax (INR)", _c(inv_tax)), ("Booked tax (INR)", _c(booked)),
                  ("Difference (INR)", _c(abs(inv_tax - booked))),
                  ("Basis", "invoice CGST + SGST minus accounting-entry tax")]  # fmt: skip
    elif exc.amount is not None:
        lines.append(("Amount (INR)", _c(exc.amount)))
    return tuple(lines)


def _action_row(a: Any) -> ActionRow:
    return ActionRow(
        action_id=a.action_id, exception_id=a.exception_id, description=a.action_description,
        owner=a.owner or labels.NOT_ASSIGNED, owner_role=a.owner_role or labels.NOT_RECORDED,
        required_evidence=a.required_evidence or labels.NOT_RECORDED, status=a.status,
        due_date=a.due_date.isoformat() if a.due_date else labels.NOT_RECORDED,
        updated_by=a.updated_by, updated_at=a.updated_at.isoformat(timespec="seconds"),
    )  # fmt: skip


def build_report_data(
    session: Session, run_id: uuid.UUID, llm: Any | None = None, today: date | None = None
) -> ReportData:
    from app.reporting.interpretation import build_interpretation  # noqa: PLC0415 - avoids a cycle

    run = run_repo.get_run(session, run_id)
    if run is None:
        raise NotFound(f"audit run {run_id} not found")
    entries = invoice_repo.list_accounting_entries(session, run_id)
    keys = {e.source_record_key for e in invoice_repo.list_accounting_entries(session)}
    pairs = invoice_repo.list_invoices_with_vendor(session, run_id)
    vendor_of = {i.invoice_id: v for i, v in pairs}
    positions = {
        p.invoice_id: p
        for p in invoice_positions(
            [to_invoice(i, v) for i, v in pairs],
            to_decisions(match_repo.latest_matches(session, run_id)),
            ZERO,
        )
    }
    inv_tax = {i.invoice_id: i.cgst + i.sgst for i, _ in pairs}
    booked = {e.invoice_id: e.booked_tax for e in entries if e.invoice_id}
    tax = {k: (inv_tax[k], booked[k]) for k in inv_tax if k in booked}

    excs = rank(exception_repo.list_exceptions_for_run(session, run_id))
    decisions = review_repo.list_decisions_for_exceptions(session, [e.exception_id for e in excs])
    action_rows = action_repo.list_actions_for_run(session, [e.exception_id for e in excs])
    rows: list[FindingRow] = []
    facts: list[FindingFact] = []
    for exc in excs:
        sources = tuple(
            _ref(session, s.source_type, s.source_id)
            for s in exception_repo.list_sources(session, exc.exception_id)
        )
        tx_ids = tuple(sorted(s.source_id for s in sources if s.source_type == "BANK_TRANSACTION"))
        amount = None if exc.amount is None else fmt(exc.amount)
        text, text_source = narrative_with_llm(
            llm,
            exception_type=exc.exception_type,
            severity=exc.severity,
            amount=amount,
            explanation=exc.explanation,
            source_ids=[s.source_id for s in sources],
        )
        mine = [d for d in decisions if d.exception_id == exc.exception_id]
        rem, need, ask, group, role = labels.remedy(exc.exception_type)
        facts.append(FindingFact(exc.exception_id, exc.exception_type, exc.amount,
                                 exc.related_invoice_id, frozenset(tx_ids)))  # fmt: skip
        rows.append(
            FindingRow(
                exception_id=exc.exception_id,
                exception_type=exc.exception_type,
                severity=exc.severity,
                status=exc.status,
                amount=amount or "",
                related_invoice=exc.related_invoice_id or "",
                related_transaction=exc.related_transaction_id or "",
                narrative=text,
                narrative_source=text_source,
                narrative_model=model_label(llm) if text_source == "LLM" else "",
                follow_up=follow_up(exc.exception_type),
                sources=sources,
                decisions=tuple(
                    f"{d.decision} by {d.reviewer}" + (f": {d.comment}" if d.comment else "")
                    for d in mine
                ),
                evidence_complete=not check_evidence(session, exc, keys),
                vendor=vendor_of.get(exc.related_invoice_id or "", ""),
                transaction_ids=tx_ids,
                explanation=exc.explanation,
                impact=_impact(exc, positions.get(exc.related_invoice_id or ""), tax),
                decision_rows=tuple(
                    DecisionRow(d.decision, d.reviewer, d.comment or "",
                                d.created_at.isoformat(timespec="seconds"))
                    for d in mine
                ),  # fmt: skip
                remedy=rem, evidence_needed=need, decision_needed=ask, group=group,
                usual_role=role,
                actions=tuple(
                    _action_row(a) for a in action_rows if a.exception_id == exc.exception_id
                ),
            )
        )  # fmt: skip

    exposure = calculate_exposure(
        facts, [PositionFact(p.invoice_id, p.surplus, p.outstanding) for p in positions.values()]
    )
    by_invoice: dict[str, list[int]] = {}
    by_txn: dict[str, list[int]] = {}
    for f in rows:
        if f.related_invoice:
            by_invoice.setdefault(f.related_invoice, []).append(f.exception_id)
        for t in f.transaction_ids:
            by_txn.setdefault(t, []).append(f.exception_id)
    invoice_rows = []
    for i, v in pairs:
        p = positions[i.invoice_id]
        t_inv, t_book = tax.get(i.invoice_id, (i.cgst + i.sgst, None))
        invoice_rows.append(
            InvoiceRow(
                i.invoice_id, v, i.invoice_date.isoformat(), fmt(p.total), fmt(p.paid),
                fmt(p.outstanding), fmt(p.surplus), p.state.value,
                tuple(by_invoice.get(i.invoice_id, ())), fmt(t_inv), fmt(t_book),
                "" if t_book is None else fmt(t_inv - t_book), i.source_file, i.source_page,
            )
        )  # fmt: skip
    matched: dict[str, list[Any]] = {}
    for m in match_repo.latest_matches(session, run_id):
        matched.setdefault(m.transaction_id, []).append(m)
    txn_rows = []
    for t in txn_repo.list_transactions(session, run_id):
        if t.transaction_id not in by_txn and t.transaction_id not in matched:
            continue  # only transactions that are evidence or matched; nothing is invented
        ms = matched.get(t.transaction_id, [])
        txn_rows.append(
            TransactionRow(
                t.transaction_id, t.transaction_date.isoformat(), t.description,
                fmt(t.amount) if t.direction == "DR" else "",
                fmt(t.amount) if t.direction == "CR" else "",
                t.invoice_reference or "",
                tuple(sorted({m.invoice_id for m in ms if m.invoice_id})),
                tuple(sorted({m.match_type for m in ms})),
                tuple(by_txn.get(t.transaction_id, ())), t.source_file, t.source_page,
            )
        )  # fmt: skip
    files = [i.source_file for i, _ in pairs] + [r.source_file for r in txn_rows]
    synthetic = bool(files) and all("synthetic" in f.lower() for f in files)
    classification = (
        "SYNTHETIC SAMPLE DATA - not real financial records"
        if synthetic
        else "DATA ORIGIN NOT DECLARED - confirm before relying on this report"
    )
    base = ReportData(
        run_id=str(run_id), period_start=run.period_start, period_end=run.period_end,
        findings=tuple(rows), generated_on=today or date.today(), classification=classification,
        exposure=exposure, invoices=tuple(invoice_rows), transactions=tuple(txn_rows),
        limitations=(
            "Findings are candidates for human review, not conclusions.",
            "Exposure figures are computed from stored records; they are not a confirmed loss.",
            "A RESOLVED status records a review outcome; it does not prove the money issue "
            "was corrected.",
            "Action tracking shows only what a reviewer recorded; unrecorded items read "
            "Not assigned or Not recorded.",
            "AI wording only rephrases computed facts and cannot change any figure.",
        ),
    )  # fmt: skip
    return replace(
        base, interpretation=build_interpretation(base, llm), metrics=_run_metrics(session, run_id)
    )


# Only metrics that are a pure function of stored records, so a report is reproducible: nothing
# time-based (waiting hours) and nothing from this process (model counters).
REPORT_METRICS = (
    "find.total",
    "find.open",
    "find.open_high",
    "find.provenance",
    "match.auto_rate",
    "match.in_review",
    "recon.retry_rate",
    "recon.no_progress",
    "val.issues",
    "val.unresolved",
    "review.decisions",
    "run.interruptions",
)


def _run_metrics(session: Session, run_id: uuid.UUID) -> tuple[tuple[str, str, str], ...]:
    from app.metrics.calculations import display  # noqa: PLC0415 - avoids an import cycle
    from app.metrics.collector import collect_metrics  # noqa: PLC0415

    by_id = collect_metrics(session, run_id).by_id()
    return tuple(
        (m.name, display(m.unit, m.value), m.formula) for m in (by_id[i] for i in REPORT_METRICS)
    )
