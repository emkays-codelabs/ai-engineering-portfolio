"""Pure metric arithmetic over `RawFacts`. No SQL, no clock, no I/O: the same facts always give
the same numbers. A zero denominator gives NOT_AVAILABLE (no value), never 0 or 100%."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from app.domain.exposure import Exposure
from app.llm.stats import LlmSnapshot
from app.repositories.metrics import RawFacts

COUNTED = ("EXACT_REF_AMOUNT", "PARTIAL_REF", "REF_SURPLUS")
SUCCESS = ("COMPLETED", "COMPLETED_WITH_OPEN_ITEMS")
TERMINAL = (*SUCCESS, "FAILED")


@dataclass(frozen=True)
class Calc:
    value: str | None
    numerator: str | None = None
    denominator: str | None = None
    breakdown: tuple[tuple[str, str], ...] = ()
    note: str = ""


@dataclass
class Calcs:
    values: dict[str, Calc] = field(default_factory=dict)


def _q(x: Decimal, places: str) -> str:
    return str(x.quantize(Decimal(places), rounding=ROUND_HALF_UP))


def ratio(num: int, den: int) -> Calc:
    if den == 0:
        return Calc(None, str(num), "0", note="no data: the denominator is zero")
    return Calc(_q(Decimal(num) / Decimal(den), "0.0001"), str(num), str(den))


def count(n: int) -> Calc:
    return Calc(str(n))


def mean(values: list[float], places: str, unit_note: str = "") -> Calc:
    if not values:
        return Calc(None, note="no data")
    return Calc(_q(Decimal(str(sum(values))) / len(values), places), None, str(len(values)),
                note=unit_note)  # fmt: skip


def breakdown(d: dict[str, int]) -> Calc:
    items = tuple(sorted(((k, str(v)) for k, v in d.items()), key=lambda kv: (-int(kv[1]), kv[0])))
    return Calc(str(sum(d.values())), breakdown=items)


def node_durations(events: list[tuple[str, str, str, datetime]]) -> dict[str, list[float]]:
    """Gap between a node's completion event and the event before it in the same run.

    Approximation: only completion times are stored. The gap after an INTERRUPTED event is a
    human wait and is skipped; the first event of a run has no predecessor and is skipped."""
    out: dict[str, list[float]] = defaultdict(list)
    prev: tuple[str, str, datetime] | None = None
    for run, node, status, ts in events:
        waiting = prev is None or prev[0] != run or prev[1] == "INTERRUPTED"
        if not waiting and status in ("SUCCEEDED", "FAILED"):
            out[node].append((ts - prev[2]).total_seconds())  # type: ignore[index]
        prev = (run, status, ts)
    return out


def workflow(f: RawFacts) -> dict[str, Calc]:
    terminal = sum(f.run_status.get(s, 0) for s in TERMINAL)
    ok = sum(f.run_status.get(s, 0) for s in SUCCESS)
    nd = node_durations(f.events)
    nd_items = tuple(
        (n, _q(Decimal(str(sum(v))) / len(v), "0.01")) for n, v in sorted(nd.items()) if v
    )
    statuses = [s for _, _, s, _ in f.events]
    return {
        "run.total": count(sum(f.run_status.values())),
        "run.success_rate": ratio(ok, terminal),
        "run.failed": count(f.run_status.get("FAILED", 0)),
        "run.duration_avg_s": mean(f.run_durations_s, "0.1"),
        "node.duration_avg_s": Calc(
            str(len(nd_items)) if nd_items else None,
            breakdown=nd_items,
            note="nodes with a measurable duration; seconds each (approximate)",
        ),  # fmt: skip
        "node.failures": count(statuses.count("FAILED")),
        "run.interruptions": count(statuses.count("INTERRUPTED")),
    }


def reconciliation(f: RawFacts) -> dict[str, Calc]:
    with_retry = sum(1 for n in f.recon_attempts.values() if n > 1)
    total_matches = sum(f.match_types.values())
    counted = sum(f.match_types.get(t, 0) for t in COUNTED)
    return {
        "recon.retry_rate": ratio(with_retry, len(f.recon_attempts)),
        "recon.no_progress": count(f.recon_outcomes.get("NO_PROGRESS", 0)),
        "recon.exhausted": count(f.recon_outcomes.get("EXHAUSTED", 0)),
        "match.auto_rate": ratio(counted, total_matches),
        "match.in_review": count(f.matches_in_review),
        "match.mix": breakdown(f.match_types),
    }


def documents(f: RawFacts) -> dict[str, Calc]:
    return {
        "doc.total": count(f.docs_total),
        "doc.page_coverage": ratio(f.docs_with_pages, f.docs_total),
        "val.issues": count(f.issues_total),
        "val.unresolved": count(f.issues_unresolved),
    }


def findings(f: RawFacts) -> dict[str, Calc]:
    total = sum(f.exc_by_status.values())
    oldest = max(f.open_ages_hours) if f.open_ages_hours else None
    return {
        "find.total": count(total),
        "find.open": count(f.exc_by_status.get("OPEN", 0)),
        "find.open_high": count(f.exc_open_by_severity.get("HIGH", 0)),
        "find.by_type": breakdown(f.exc_by_type),
        "find.provenance": ratio(f.exc_with_sources, total),
        "review.decisions": count(f.decisions_total),
        "review.latency_avg_h": mean(f.first_decision_hours, "0.1"),
        "review.oldest_open_h": Calc(
            _q(Decimal(str(oldest)), "0.1") if oldest is not None else None,
            note="" if oldest is not None else "no unreviewed open findings",
        ),  # fmt: skip
    }


def actions(f: RawFacts) -> dict[str, Calc]:
    a = f.actions_by_status
    live = sum(a.values()) - a.get("CANCELLED", 0) - a.get("NOT_APPLICABLE", 0)
    return {
        "action.total": count(sum(a.values())),
        "action.completion_rate": ratio(a.get("COMPLETED", 0), live),
    }


def exposure(e: Exposure) -> dict[str, Calc]:
    return {
        "exp.payment_side": Calc(str(e.payment_side)),
        "exp.outstanding": Calc(str(e.amount("OUTSTANDING_INVOICE"))),
        "exp.tax_variance": Calc(str(e.amount("TAX_VARIANCE"))),
    }


def llm(s: LlmSnapshot) -> dict[str, Calc]:
    tokens = (
        None if s.prompt_tokens is None and s.completion_tokens is None
        else str((s.prompt_tokens or 0) + (s.completion_tokens or 0))
    )  # fmt: skip
    return {
        "llm.calls": Calc(str(s.calls), note=f"{s.refused} refused before reaching the gateway"),
        "llm.failure_rate": ratio(s.failures, s.calls),
        "llm.latency_avg_ms": (
            Calc(None, note="no model calls yet")
            if s.calls == 0
            else Calc(_q(Decimal(s.total_ms) / s.calls, "0.1"), str(s.total_ms), str(s.calls))
        ),
        "llm.tokens": Calc(tokens, note="" if tokens else "the gateway has not reported usage"),
    }  # fmt: skip


def evaluation(report: object) -> dict[str, Calc]:
    """Vendor-similarity evaluation (ADR-18) as a metric. INSUFFICIENT_DATA gives no value."""
    r = report  # an evaluation.harness.Report
    if r.status != "EVALUATED":  # type: ignore[attr-defined]
        return {"qual.vendor_similarity": Calc(None, note=r.note)}  # type: ignore[attr-defined]
    c = r.confusion  # type: ignore[attr-defined]
    items = (
        ("precision", r.precision), ("recall", r.recall),  # type: ignore[attr-defined]
        ("true positives", str(c.tp)), ("false positives", str(c.fp)),
        ("true negatives", str(c.tn)), ("false negatives", str(c.fn)),
    )  # fmt: skip
    return {
        "qual.vendor_similarity": Calc(
            r.f1,  # type: ignore[attr-defined]
            breakdown=tuple((k, str(v)) for k, v in items),
            note=f"{r.dataset} {r.dataset_version}, {r.cases} cases, threshold {r.threshold}. "  # type: ignore[attr-defined]
            + r.note,  # type: ignore[attr-defined]
        )
    }


def display(unit: str, value: str | None) -> str:
    """Human text for a metric value, by string arithmetic only: 0.7500 -> 75.00%."""
    if value is None:
        return "Not available"
    if unit == "ratio":
        whole, _, frac = value.partition(".")
        digits = (whole.lstrip("0") + (frac + "00")[:2]).lstrip("0") or "0"
        rest = frac[2:]
        return f"{digits}{'.' + rest if rest else ''}%"
    if unit == "inr":
        return f"INR {value}"
    return value
