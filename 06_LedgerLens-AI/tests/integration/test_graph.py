"""Phase 08: the 14-node graph on PostgreSQL checkpoints (T-17, T-18, repair part of T-25)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import uuid
from datetime import date
from pathlib import Path

import pytest
import supplied_data as sd
from pdf_factory import invoice_pdf, statement_pdf
from sqlalchemy import select
from supplied_load import INVOICE_PDF, STATEMENT_PDF

from app.agents.docuvision import DocType, extract_document
from app.database import session_scope
from app.graph.builder import CANONICAL_EDGES, CANONICAL_NODES, build_graph
from app.graph.checkpointing import open_checkpointer, setup_checkpoint_schema
from app.graph.nodes import GraphContext
from app.models import AuditException, ReportArtifact, WorkflowEvent
from app.repositories import reviews as review_repo
from app.repositories import runs as run_repo
from app.services.audit_run import resume_run, run_status, start_run
from app.services.review import submit_decision

pytestmark = pytest.mark.integration
PERIOD = (date(2026, 4, 1), date(2026, 4, 30))
HERE = Path(__file__).parent


@pytest.fixture
def dsn(test_dsn):
    return test_dsn


@pytest.fixture
def fresh(engine, dsn, tmp_path):
    """Empty business tables for each test; returns a context factory."""
    from sqlalchemy import text

    with session_scope(engine) as s:
        names = s.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname='public'"
                 " AND tablename <> 'alembic_version'")
        ).scalars().all()  # fmt: skip
        s.execute(text("TRUNCATE " + ", ".join(names) + " RESTART IDENTITY CASCADE"))
    setup_checkpoint_schema(dsn)

    def make(**kw):
        base = dict(
            engine=engine, reports_dir=tmp_path / "reports",
            accounting_entries=sd.ACCOUNTING, vendor_master=["UNKNOWN CONSULTING"],
        )  # fmt: skip
        return GraphContext(**{**base, **kw})

    return make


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


def test_graph_has_exactly_the_canonical_nodes_and_edges(fresh, engine, dsn):
    with open_checkpointer(dsn) as saver:
        drawn = build_graph(fresh(), saver).get_graph()
    assert set(drawn.nodes) - {"__start__", "__end__"} == set(CANONICAL_NODES)
    assert len(CANONICAL_NODES) == 14
    edges = {(e.source, e.target) for e in drawn.edges}
    assert edges <= CANONICAL_EDGES, sorted(edges - CANONICAL_EDGES)
    required = {  # every canonical edge except the terminal-error ones must exist
        e
        for e in CANONICAL_EDGES
        if e[1] != "completion_node" or e[0] in {"human_review_node", "report_generation_node"}
    }
    assert required <= edges, sorted(required - edges)
    assert {(n, "completion_node") for n in CANONICAL_NODES if n != "completion_node"} <= edges


def test_oracle_run_retries_once_then_stops_and_waits_for_review(fresh, engine, dsn):
    """T-17 on the supplied data: attempt 0 UNRESOLVED, attempt 1 NO_PROGRESS."""
    out = go(fresh(), dsn)
    assert out.interrupted and out.status == "WAITING_FOR_REVIEW"
    assert out.pending_items and all(i["item_type"] == "EXCEPTION" for i in out.pending_items)
    with open_checkpointer(dsn) as saver:
        graph = build_graph(fresh(), saver)
        state = graph.get_state({"configurable": {"thread_id": str(out.run_id)}}).values
    assert [(r["attempt"], r["outcome"]) for r in state["retry_log"]] == [
        (0, "UNRESOLVED"), (1, "NO_PROGRESS")]  # fmt: skip
    assert state["reconciliation_attempts"] == 1
    assert state["retry_log"][0]["result_hash"] == state["retry_log"][1]["result_hash"]
    ev = events(engine, out.run_id)
    assert ("human_review_node", "INTERRUPTED", {"items": len(out.pending_items)}) in ev
    with session_scope(engine) as s:
        assert len(s.execute(select(AuditException)).scalars().all()) == 8


def test_bound_zero_exhausts_without_a_retry(fresh, engine, dsn):
    out = go(fresh(max_reconciliation_retries=0), dsn)
    with open_checkpointer(dsn) as saver:
        state = build_graph(fresh(), saver).get_state(
            {"configurable": {"thread_id": str(out.run_id)}}).values  # fmt: skip
    assert [r["outcome"] for r in state["retry_log"]] == ["EXHAUSTED"]
    assert state["reconciliation_attempts"] == 0


def decide_all(engine, out, decision="APPROVE", reviewer="Asha"):
    with session_scope(engine) as s:
        for item in out.pending_items:
            submit_decision(s, run_id=out.run_id, item_type=item["item_type"], decision=decision,
                            reviewer=reviewer, exception_id=item.get("exception_id"),
                            match_id=item.get("match_id"))  # fmt: skip


def test_resume_after_a_process_restart_completes_with_reports(fresh, engine, dsn, url, tmp_path):
    """T-18: start in one process, record decisions, resume in another process."""
    fresh()
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(
        [str(HERE.parents[1] / "backend"), str(HERE.parent / "fixtures")])}  # fmt: skip
    base = [sys.executable, str(HERE / "graph_runner.py"), url, dsn, str(tmp_path / "rep")]
    first = json.loads(subprocess.run(
        [*base, "start", str(STATEMENT_PDF), str(INVOICE_PDF)],
        capture_output=True, text=True, env=env, check=True).stdout.splitlines()[-1])  # fmt: skip
    assert first["interrupted"] and first["status"] == "WAITING_FOR_REVIEW"
    run_id = uuid.UUID(first["run_id"])
    with session_scope(engine) as s:  # a reviewer records decisions in the database
        for item in first["items"]:
            submit_decision(s, run_id=run_id, item_type=item["item_type"], decision="APPROVE",
                            reviewer="Asha", exception_id=item.get("exception_id"),
                            match_id=item.get("match_id"))  # fmt: skip
    second = json.loads(subprocess.run(
        [*base, "resume", str(run_id)], capture_output=True, text=True, env=env, check=True
    ).stdout.splitlines()[-1])  # fmt: skip
    assert not second["interrupted"] and second["status"] == "COMPLETED_WITH_OPEN_ITEMS"
    assert sorted(p.suffix for p in (tmp_path / "rep" / str(run_id)).iterdir()) == [".csv", ".pdf"]
    with session_scope(engine) as s:
        assert len(s.execute(select(ReportArtifact)).scalars().all()) == 2
        assert run_repo.get_run(s, run_id).status == "COMPLETED_WITH_OPEN_ITEMS"
        assert len(s.execute(select(AuditException)).scalars().all()) == 8
    seen = [(n, st) for n, st, _ in events(engine, run_id)]
    assert seen.count(("human_review_node", "INTERRUPTED")) == 1
    assert seen.count(("human_review_node", "RESUMED")) == 1


def test_resume_waits_until_every_gated_item_is_decided(fresh, engine, dsn):
    ctx = fresh()
    out = go(ctx, dsn)
    assert len(out.pending_items) >= 1
    with pytest.raises(LookupError):  # an unknown run cannot be resumed
        go_resume(ctx, dsn, uuid.uuid4())
    first = out.pending_items[0]
    with session_scope(engine) as s:
        submit_decision(s, run_id=out.run_id, item_type="EXCEPTION", decision="APPROVE",
                        reviewer="Asha", exception_id=first["exception_id"])  # fmt: skip
    assert len(out.pending_items) > 1  # the oracle has several gated findings
    again = go_resume(ctx, dsn, out.run_id)  # not all decided: the run stays waiting
    assert again.interrupted and again.status == "WAITING_FOR_REVIEW"
    decide_all_rest = [i for i in out.pending_items[1:]]
    with session_scope(engine) as s:
        for item in decide_all_rest:
            submit_decision(s, run_id=out.run_id, item_type="EXCEPTION", decision="REJECT",
                            reviewer="Asha", exception_id=item["exception_id"])  # fmt: skip
    done = go_resume(ctx, dsn, out.run_id)
    assert not done.interrupted and done.status in {"COMPLETED", "COMPLETED_WITH_OPEN_ITEMS"}
    with pytest.raises(ValueError):  # a finished run cannot be resumed
        go_resume(ctx, dsn, out.run_id)


def test_abort_fails_the_run_and_writes_no_report(fresh, engine, dsn):
    ctx = fresh()
    out = go(ctx, dsn)
    item = out.pending_items[0]
    with session_scope(engine) as s:
        submit_decision(s, run_id=out.run_id, item_type="EXCEPTION", decision="ABORT",
                        reviewer="Asha", exception_id=item["exception_id"])  # fmt: skip
    done = go_resume(ctx, dsn, out.run_id)
    assert done.status == "FAILED" and not done.interrupted
    with session_scope(engine) as s:
        assert s.execute(select(ReportArtifact)).scalars().all() == []


def test_request_more_evidence_runs_one_investigation_then_gates_again(fresh, engine, dsn):
    ctx = fresh()
    out = go(ctx, dsn)
    decide_all(engine, out, decision="REQUEST_MORE_EVIDENCE")
    again = go_resume(ctx, dsn, out.run_id)
    assert again.interrupted  # findings re-queued; the allowance is now spent
    with open_checkpointer(dsn) as saver:
        state = build_graph(ctx, saver).get_state(
            {"configurable": {"thread_id": str(out.run_id)}}).values  # fmt: skip
    assert state["reviewer_investigations"] == 1
    assert state["reconciliation_attempts"] == 2  # one extra attempt, not an identical rerun
    with session_scope(engine) as s:  # attempt 2 changed the inputs: window 15, similarity 0.80
        from app.models import ReconciliationRun

        runs = (
            s.execute(select(ReconciliationRun).order_by(ReconciliationRun.attempt_no))
            .scalars()
            .all()
        )
        assert [r.attempt_no for r in runs] == [0, 1, 2]
        assert runs[2].parameters["date_window_days"] == 15
        assert runs[2].parameters["fuzzy_min_similarity"] == "0.80"
    decide_all(engine, again, decision="REQUEST_MORE_EVIDENCE")  # allowance spent: goes to report
    done = go_resume(ctx, dsn, out.run_id)
    assert not done.interrupted and done.status.startswith("COMPLETED")
    with open_checkpointer(dsn) as saver:
        final = build_graph(ctx, saver).get_state(
            {"configurable": {"thread_id": str(out.run_id)}}).values  # fmt: skip
    assert final["reviewer_investigations"] == 1 and final["reconciliation_attempts"] == 2


def test_clean_fixture_completes_without_a_review_gate(fresh, engine, dsn, tmp_path):
    ctx = fresh(accounting_entries=(), vendor_master=())
    out = go(ctx, dsn, statement=statement_pdf(tmp_path / "s.pdf"),
             invoices=invoice_pdf(tmp_path / "i.pdf"))  # fmt: skip
    assert out.status == "COMPLETED" and not out.interrupted
    with session_scope(engine) as s:
        assert s.execute(select(AuditException)).scalars().all() == []
        assert len(s.execute(select(ReportArtifact)).scalars().all()) == 2
    with session_scope(engine) as s:
        run = run_repo.get_run(s, out.run_id)
        assert run.completed_at is not None


def test_repair_cycle_then_human_review_then_correction(fresh, engine, dsn, tmp_path):
    """Repair part of T-25: bad closing balance -> one repair, no progress -> human review."""
    ctx = fresh(accounting_entries=(), vendor_master=())
    bad = statement_pdf(tmp_path / "bad.pdf", closing="1.00")
    good = invoice_pdf(tmp_path / "i.pdf")
    out = go(ctx, dsn, statement=bad, invoices=good)
    assert out.interrupted
    with open_checkpointer(dsn) as saver:
        state = build_graph(ctx, saver).get_state(
            {"configurable": {"thread_id": str(out.run_id)}}).values  # fmt: skip
    assert state["repair_attempts"] == 1 and state["validation_errors"] >= 1
    assert [e["strategy"] for e in state["extraction_strategy_log"]] == ["pymupdf", "pdfplumber"]
    assert out.pending_items[0]["item_type"] == "EXTRACTION_FAILURE"
    with session_scope(engine) as s:  # the reviewer supplies corrected records
        fixed = extract_document(statement_pdf(tmp_path / "ok.pdf"), DocType.BANK_STATEMENT)
        submit_decision(s, run_id=out.run_id, item_type="EXTRACTION_FAILURE", decision="CORRECT",
                        reviewer="Asha", payload={"statement": {
                            "header": fixed.header.model_dump(mode="json"),
                            "transactions": [t.model_dump(mode="json") for t in fixed.transactions],
                        }})  # fmt: skip
    done = go_resume(ctx, dsn, out.run_id)
    assert done.status == "COMPLETED" and not done.interrupted  # clean after the correction


def test_invalid_correction_is_never_stored(fresh, engine, dsn, tmp_path):
    ctx = fresh()
    out = go(ctx, dsn, statement=statement_pdf(tmp_path / "bad.pdf", closing="1.00"),
             invoices=invoice_pdf(tmp_path / "i.pdf"))  # fmt: skip
    with session_scope(engine) as s:
        with pytest.raises(ValueError):
            submit_decision(s, run_id=out.run_id, item_type="EXTRACTION_FAILURE",
                            decision="CORRECT", reviewer="Asha",
                            payload={"statement": {"header": {"bad": 1}, "transactions": []}})  # fmt: skip
        with pytest.raises(ValueError):
            submit_decision(s, run_id=out.run_id, item_type="EXTRACTION_FAILURE",
                            decision="APPROVE", reviewer="Asha")  # fmt: skip
        assert review_repo.list_decisions(s, out.run_id) == []


def test_extraction_abort_fails_the_run(fresh, engine, dsn, tmp_path):
    ctx = fresh()
    out = go(ctx, dsn, statement=statement_pdf(tmp_path / "bad.pdf", closing="1.00"),
             invoices=invoice_pdf(tmp_path / "i.pdf"))  # fmt: skip
    with session_scope(engine) as s:
        submit_decision(s, run_id=out.run_id, item_type="EXTRACTION_FAILURE", decision="ABORT",
                        reviewer="Asha")  # fmt: skip
    assert go_resume(ctx, dsn, out.run_id).status == "FAILED"


def test_a_bad_file_is_rejected_before_any_run_exists(fresh, engine, dsn, tmp_path):
    from app.extraction.errors import ExtractionError
    from app.models import AuditRun

    junk = tmp_path / "junk.pdf"
    junk.write_bytes(b"not a pdf")
    with pytest.raises(ExtractionError):
        go(fresh(), dsn, statement=junk)
    with session_scope(engine) as s:
        assert s.execute(select(AuditRun)).scalars().all() == []


def test_a_node_failure_marks_the_run_failed_and_logs_the_event(fresh, engine, dsn, tmp_path):
    """The file passes intake in start_run's check, then disappears: intake_node fails."""
    ctx = fresh()
    s_pdf, i_pdf = statement_pdf(tmp_path / "s.pdf"), invoice_pdf(tmp_path / "i.pdf")
    from app.graph import nodes as nodes_mod

    real = nodes_mod.validate_upload

    def boom(path, limit):
        raise nodes_mod.ExtractionError("FILE_INVALID", "gone")

    nodes_mod.validate_upload = boom
    try:
        out = go(ctx, dsn, statement=s_pdf, invoices=i_pdf)
    finally:
        nodes_mod.validate_upload = real
    assert out.status == "FAILED" and not out.interrupted
    assert any(n == "intake_node" and st == "FAILED" for n, st, _ in events(engine, out.run_id))


def test_same_inputs_reuse_the_finished_run_and_force_new_adds_no_duplicates(
    fresh, engine, dsn, tmp_path
):
    ctx = fresh(accounting_entries=(), vendor_master=())
    s_pdf, i_pdf = statement_pdf(tmp_path / "s.pdf"), invoice_pdf(tmp_path / "i.pdf")
    first = go(ctx, dsn, statement=s_pdf, invoices=i_pdf)
    again = go(ctx, dsn, statement=s_pdf, invoices=i_pdf)
    assert again.reused and again.run_id == first.run_id
    third = go(ctx, dsn, statement=s_pdf, invoices=i_pdf, force_new=True)
    assert third.run_id != first.run_id and third.status == "COMPLETED"
    with session_scope(engine) as s:
        from app.models import BankTransaction, Invoice

        assert len(s.execute(select(Invoice)).scalars().all()) == 2
        assert len(s.execute(select(BankTransaction)).scalars().all()) == 4


def test_run_status_reports_the_waiting_run(fresh, engine, dsn):
    ctx = fresh()
    out = go(ctx, dsn)
    with open_checkpointer(dsn) as saver:
        status = run_status(ctx, saver, out.run_id)
    assert status.interrupted and status.status == "WAITING_FOR_REVIEW"
    assert status.pending_items == out.pending_items


def test_a_decision_at_the_wrong_gate_is_ignored_and_foreign_exceptions_refused(
    fresh, engine, dsn, tmp_path
):
    ctx = fresh()
    out = go(ctx, dsn)  # waiting at the AUDIT gate
    fixed = extract_document(statement_pdf(tmp_path / "ok.pdf"), DocType.BANK_STATEMENT)
    payload = {"statement": {"header": fixed.header.model_dump(mode="json"),
                             "transactions": [t.model_dump(mode="json") for t in fixed.transactions]}}  # fmt: skip
    with session_scope(engine) as s:
        submit_decision(s, run_id=out.run_id, item_type="EXTRACTION_FAILURE", decision="CORRECT",
                        reviewer="Asha", payload=payload)  # fmt: skip
    still = go_resume(ctx, dsn, out.run_id)
    assert still.interrupted and still.status == "WAITING_FOR_REVIEW"  # the correction did nothing
    with session_scope(engine) as s:
        assert len(s.execute(select(AuditException)).scalars().all()) == 8
        with pytest.raises(ValueError):  # exception id that this run never saw
            submit_decision(s, run_id=out.run_id, item_type="EXCEPTION", decision="APPROVE",
                            reviewer="Asha", exception_id=10**9)  # fmt: skip


def test_abort_reason_is_recorded(fresh, engine, dsn):
    ctx = fresh()
    out = go(ctx, dsn)
    with session_scope(engine) as s:
        submit_decision(s, run_id=out.run_id, item_type="EXCEPTION", decision="ABORT",
                        reviewer="Asha", exception_id=out.pending_items[0]["exception_id"])  # fmt: skip
    go_resume(ctx, dsn, out.run_id)
    done = [d for n, st, d in events(engine, out.run_id) if n == "completion_node"]
    assert done == [{"status": "FAILED", "reason": "REVIEWER_ABORT"}]


def test_different_reference_data_is_a_different_run(fresh, engine, dsn, tmp_path):
    s_pdf, i_pdf = statement_pdf(tmp_path / "s.pdf"), invoice_pdf(tmp_path / "i.pdf")
    first = go(fresh(accounting_entries=(), vendor_master=()), dsn, statement=s_pdf, invoices=i_pdf)
    same = go(fresh(accounting_entries=(), vendor_master=()), dsn, statement=s_pdf, invoices=i_pdf)
    other = go(fresh(accounting_entries=(), vendor_master=("SOME VENDOR",)), dsn,
               statement=s_pdf, invoices=i_pdf)  # fmt: skip
    assert same.reused and same.run_id == first.run_id
    assert not other.reused and other.run_id != first.run_id
