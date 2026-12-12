"""Shared helpers for the graph, oracle and CLI integration tests."""

from __future__ import annotations

from datetime import date

import supplied_data as sd
from sqlalchemy import select, text
from supplied_load import INVOICE_PDF, STATEMENT_PDF

from app.database import session_scope
from app.graph.checkpointing import open_checkpointer
from app.graph.nodes import GraphContext
from app.models import WorkflowEvent
from app.services.audit_run import resume_run, start_run
from app.services.review import submit_decision

PERIOD = (date(2026, 4, 1), date(2026, 4, 30))


def make_context(engine, reports_dir, **kw) -> GraphContext:
    base = dict(
        engine=engine, reports_dir=reports_dir,
        accounting_entries=sd.ACCOUNTING, vendor_master=["UNKNOWN CONSULTING"],
    )  # fmt: skip
    return GraphContext(**{**base, **kw})


def reset_db(engine) -> None:
    with session_scope(engine) as s:
        names = s.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname='public'"
                 " AND tablename <> 'alembic_version'")
        ).scalars().all()  # fmt: skip
        s.execute(text("TRUNCATE " + ", ".join(names) + " RESTART IDENTITY CASCADE"))


def go(ctx, dsn, **kw):
    with open_checkpointer(dsn) as saver:
        return start_run(ctx, saver, statement=kw.pop("statement", STATEMENT_PDF),
                         invoices=kw.pop("invoices", INVOICE_PDF),
                         period_start=PERIOD[0], period_end=PERIOD[1], **kw)  # fmt: skip


def go_resume(ctx, dsn, run_id):
    with open_checkpointer(dsn) as saver:
        return resume_run(ctx, saver, run_id)


def events(engine, run_id):
    with session_scope(engine) as s:
        rows = s.execute(select(WorkflowEvent).where(WorkflowEvent.run_id == run_id)).scalars()
        return [(e.node, e.status, e.detail) for e in rows]


def decide_all(engine, out, decision="APPROVE", reviewer="Asha"):
    with session_scope(engine) as s:
        for item in out.pending_items:
            submit_decision(s, run_id=out.run_id, item_type=item["item_type"], decision=decision,
                            reviewer=reviewer, exception_id=item.get("exception_id"),
                            match_id=item.get("match_id"))  # fmt: skip
