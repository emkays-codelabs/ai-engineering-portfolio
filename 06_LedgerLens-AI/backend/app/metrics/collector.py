"""Collect metrics: facts from PostgreSQL, pure calculations, catalogue-shaped output.

One failing group never takes the others down: its metrics become NOT_AVAILABLE with the reason.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from app.llm.stats import STATS, LlmSnapshot
from app.metrics import calculations as calc
from app.metrics import definitions as defs
from app.metrics.calculations import Calc
from app.repositories import metrics as metrics_repo

log = logging.getLogger(__name__)
AVAILABLE, NOT_AVAILABLE, PROPOSED = "AVAILABLE", "NOT_AVAILABLE", "PROPOSED"


@dataclass(frozen=True)
class Metric:
    id: str
    name: str
    category: str
    kind: str
    unit: str
    status: str
    value: str | None
    numerator: str | None
    denominator: str | None
    breakdown: tuple[tuple[str, str], ...]
    note: str
    formula: str
    source: str


@dataclass(frozen=True)
class MetricsReport:
    generated_at: datetime
    scope: str  # "all runs" or the run id
    metrics: tuple[Metric, ...]

    def by_id(self) -> dict[str, Metric]:
        return {m.id: m for m in self.metrics}


def _build(d: defs.Definition, c: Calc | None, failure: str | None) -> Metric:
    if d.kind == defs.PROPOSED:
        status, c = PROPOSED, Calc(None, note=d.note)
    elif d.kind == defs.UNAVAILABLE or c is None:
        status, c = NOT_AVAILABLE, Calc(None, note=failure or d.note or "no source")
    else:
        status = AVAILABLE if c.value is not None else NOT_AVAILABLE
    return Metric(d.id, d.name, d.category, d.kind, d.unit, status, c.value, c.numerator,
                  c.denominator, c.breakdown, c.note or d.note, d.formula, d.source)  # fmt: skip


def _similarity_report():
    from decimal import Decimal  # noqa: PLC0415

    from app.evaluation.datasets import VENDOR_NAMES  # noqa: PLC0415
    from app.evaluation.harness import evaluate  # noqa: PLC0415

    return evaluate(VENDOR_NAMES, Decimal("0.85"))


def collect_metrics(
    session: Session,
    run_id: uuid.UUID | None = None,
    *,
    llm_snapshot: LlmSnapshot | None = None,
    exposure_fn: Callable[[Session, uuid.UUID], object] | None = None,
) -> MetricsReport:
    values: dict[str, Calc] = {}
    failures: dict[str, str] = {}  # category -> reason

    def group(category: str, fn: Callable[[], dict[str, Calc]]) -> None:
        try:
            values.update(fn())
        except Exception as exc:  # noqa: BLE001 - isolate one group's failure
            log.error("metric group %s failed: %s", category, type(exc).__name__)
            failures[category] = f"collection failed ({type(exc).__name__})"

    facts = None
    try:
        facts = metrics_repo.collect(session, run_id)
    except Exception as exc:  # noqa: BLE001 - all DB-backed groups become NOT_AVAILABLE
        log.error("metric facts failed: %s", type(exc).__name__)
        for c in (defs.WORKFLOW, defs.RECON, defs.DOCS, defs.FINDINGS, defs.ACTIONS):
            failures[c] = f"database read failed ({type(exc).__name__})"
    if facts is not None:
        group(defs.WORKFLOW, lambda: calc.workflow(facts))
        group(defs.RECON, lambda: calc.reconciliation(facts))
        group(defs.DOCS, lambda: calc.documents(facts))
        group(defs.FINDINGS, lambda: calc.findings(facts))
        group(defs.ACTIONS, lambda: calc.actions(facts))
    if run_id is not None and exposure_fn is not None:
        group(defs.EXPOSURE, lambda: calc.exposure(exposure_fn(session, run_id)))  # type: ignore[arg-type]
    elif run_id is None:
        failures[defs.EXPOSURE] = "select a run: exposure is computed per run"
    group(defs.LLM, lambda: calc.llm(llm_snapshot or STATS.snapshot()))
    group(defs.QUALITY, lambda: calc.evaluation(_similarity_report()))

    metrics = tuple(_build(d, values.get(d.id), failures.get(d.category)) for d in defs.CATALOGUE)
    now = facts.now if facts else datetime.now().astimezone()
    return MetricsReport(now, str(run_id) if run_id else "all runs", metrics)
