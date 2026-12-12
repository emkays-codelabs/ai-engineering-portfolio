"""Phase 07 on PostgreSQL: AUDITRA review, human decisions, reports (T-27)."""

from __future__ import annotations

import csv
import io
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import select
from supplied_load import load_supplied_pdfs

from app.agents import auditra
from app.agents.reconex import reconcile
from app.agents.sentrix import analyze
from app.agents.taxora import analyze as tax_analyze
from app.domain.idempotency import sha256_hex
from app.models import AuditException, ExceptionHistory, ReportArtifact, ReviewDecision
from app.repositories import exceptions as exc_repo
from app.repositories import matches as match_repo
from app.repositories import runs as run_repo
from app.services.review import submit_decision
from app.tools.audit_report import generate_audit_report

pytestmark = pytest.mark.integration
PERIOD = (date(2026, 4, 1), date(2026, 4, 30))


@pytest.fixture(scope="module")
def loaded(engine):
    return load_supplied_pdfs(engine)


@pytest.fixture
def run_id(bare_session, loaded):
    rid = run_repo.create_run(
        bare_session,
        period_start=PERIOD[0],
        period_end=PERIOD[1],
        input_fingerprint=sha256_hex("auditra"),
        config_hash=sha256_hex("t"),
    ).run_id
    reconcile(bare_session, rid)
    analyze(bare_session, rid, *PERIOD)
    # decisions are accepted only while the run waits at the review gate
    run_repo.set_status(bare_session, rid, "WAITING_FOR_REVIEW")
    return rid


def by_type(session, t, invoice=None):
    rows = [e for e in session.execute(select(AuditException)).scalars() if e.exception_type == t]
    return [e for e in rows if invoice is None or e.related_invoice_id == invoice][0]


def test_review_ranks_queues_and_requires_the_gate(bare_session, run_id):
    result = auditra.review(bare_session, run_id)
    assert len(result.findings) == 7 and result.gaps == []
    assert result.requires_gate is True  # a HIGH duplicate exists
    sev = [f.severity for f in result.findings]
    assert sev == sorted(sev, key=["HIGH", "MEDIUM", "LOW"].index)
    assert all(f.status == "UNDER_REVIEW" for f in result.findings)
    assert len(result.queued) == 7
    again = auditra.review(bare_session, run_id)  # replay queues nothing twice
    assert again.queued == []


def test_a_finding_cannot_be_resolved_without_a_recorded_human_decision(bare_session, run_id):
    auditra.review(bare_session, run_id)
    exc = by_type(bare_session, "UNPAID_INVOICE")
    assert exc.status == "UNDER_REVIEW"
    other = ReviewDecision(decision="CORRECT", reviewer="x", run_id=run_id,
                           exception_id=exc.exception_id, review_item_type="EXCEPTION")  # fmt: skip
    assert exc_repo.apply_decision(bare_session, other) is None  # CORRECT never moves a finding
    assert exc.status == "UNDER_REVIEW"
    open_exc = by_type(bare_session, "OVERPAYMENT", "INV-102")
    open_exc.status = "OPEN"
    forged = ReviewDecision(decision="APPROVE", reviewer="x", run_id=run_id,
                            exception_id=open_exc.exception_id, review_item_type="EXCEPTION")  # fmt: skip
    with pytest.raises(ValueError):  # only an UNDER_REVIEW finding can be decided
        exc_repo.apply_decision(bare_session, forged)
    assert open_exc.status == "OPEN"
    submit_decision(bare_session, run_id=run_id, item_type="EXCEPTION", decision="APPROVE",
                    reviewer="Asha", exception_id=exc.exception_id, comment="paid late")  # fmt: skip
    assert exc.status == "RESOLVED"
    events = [h.event_type for h in bare_session.execute(select(ExceptionHistory)).scalars()
              if h.exception_id == exc.exception_id]  # fmt: skip
    assert "DECISION_RECORDED" in events and "STATUS_CHANGED" in events


def test_decision_rules(bare_session, run_id):
    auditra.review(bare_session, run_id)
    exc = by_type(bare_session, "OVERPAYMENT", "INV-101")
    kw = dict(run_id=run_id, item_type="EXCEPTION", exception_id=exc.exception_id)
    with pytest.raises(ValueError):
        submit_decision(bare_session, decision="APPROVE", reviewer="  ", **kw)
    with pytest.raises(ValueError):
        submit_decision(bare_session, decision="CORRECT", reviewer="Asha", **kw)
    assert exc.status == "UNDER_REVIEW"
    submit_decision(bare_session, decision="REQUEST_MORE_EVIDENCE", reviewer="Asha", **kw)
    assert exc.status == "OPEN"
    with pytest.raises(ValueError):  # OPEN is not under review: a decision is refused
        submit_decision(bare_session, decision="APPROVE", reviewer="Asha", **kw)
    exc_repo.queue_for_review(bare_session, exc.exception_id, run_id)
    submit_decision(bare_session, decision="REJECT", reviewer="Asha", **kw)
    assert exc.status == "DISMISSED"


def test_match_candidate_decision_sets_review_status(bare_session, run_id):
    m = match_repo.latest_matches(bare_session, run_id)[0]
    m.review_status = "PENDING"  # stands in for a stage-4 candidate
    bare_session.flush()
    assert [x.match_id for x in match_repo.pending_matches(bare_session, run_id)] == [m.match_id]
    # isolate the pending-match branch: close every HIGH finding first
    for e in bare_session.execute(select(AuditException)).scalars():
        e.severity = "LOW"
    bare_session.flush()
    assert auditra.review(bare_session, run_id).requires_gate is True
    with pytest.raises(ValueError):  # a match decision needs the match id
        submit_decision(bare_session, run_id=run_id, item_type="MATCH_CANDIDATE",
                        decision="APPROVE", reviewer="Asha")  # fmt: skip
    submit_decision(bare_session, run_id=run_id, item_type="MATCH_CANDIDATE", decision="APPROVE",
                    reviewer="Asha", match_id=m.match_id)  # fmt: skip
    assert m.review_status == "ACCEPTED"
    with pytest.raises(ValueError):
        match_repo.set_review_status(bare_session, m.match_id, "REJECTED")


def test_reports_exist_and_every_finding_lists_its_sources(bare_session, run_id, tmp_path):
    """T-27."""
    auditra.review(bare_session, run_id)
    arts = generate_audit_report(bare_session, run_id, out_dir=tmp_path)
    assert {a.format for a in arts} == {"CSV", "PDF"}
    csv_path = next((tmp_path / str(run_id)).glob("audit_report_*.csv"))
    pdf_path = next((tmp_path / str(run_id)).glob("audit_report_*.pdf"))
    assert pdf_path.read_bytes().startswith(b"%PDF-")
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert len(rows) == 7
    assert all(r["source_ids"] and r["sources"] and r["evidence_complete"] == "yes" for r in rows)
    inv101 = [
        r
        for r in rows
        if r["exception_type"] == "OVERPAYMENT" and r["related_invoice"] == "INV-101"
    ][0]  # noqa: E501
    assert inv101["amount_inr"] == "118000.00" and "INV-101" in inv101["source_ids"]
    assert "page" in inv101["sources"]
    assert not any("e+" in r["amount_inr"].lower() for r in rows)


def test_report_is_deterministic_and_rerun_registers_no_duplicates(bare_session, run_id, tmp_path):
    first = generate_audit_report(bare_session, run_id, out_dir=tmp_path)
    second = generate_audit_report(bare_session, run_id, out_dir=tmp_path)
    assert [a.sha256 for a in first] == [a.sha256 for a in second]
    assert len(bare_session.execute(select(ReportArtifact)).scalars().all()) == 2


def test_report_shows_decisions_and_does_not_change_status(bare_session, run_id, tmp_path):
    auditra.review(bare_session, run_id)
    exc = by_type(bare_session, "UNPAID_INVOICE")
    submit_decision(bare_session, run_id=run_id, item_type="EXCEPTION", decision="APPROVE",
                    reviewer="Asha", exception_id=exc.exception_id, comment="ok")  # fmt: skip
    before = {
        e.exception_id: e.status for e in bare_session.execute(select(AuditException)).scalars()
    }  # noqa: E501
    generate_audit_report(bare_session, run_id, formats=("csv",), out_dir=tmp_path)
    after = {
        e.exception_id: e.status for e in bare_session.execute(select(AuditException)).scalars()
    }  # noqa: E501
    assert before == after
    text = next((tmp_path / str(run_id)).glob("audit_report_*.csv")).read_text(encoding="utf-8")
    assert "APPROVE by Asha: ok" in text
    with pytest.raises(ValueError):
        generate_audit_report(bare_session, run_id, formats=("docx",), out_dir=tmp_path)


def test_taxora_finding_is_in_the_report(bare_session, run_id, tmp_path):
    tax_analyze(bare_session, run_id, *PERIOD)
    arts = generate_audit_report(bare_session, run_id, formats=("csv",), out_dir=tmp_path)
    rows = list(csv.DictReader(io.StringIO(Path(arts[0].file_path).read_text(encoding="utf-8"))))
    assert len(rows) == 8 and any(
        r["exception_type"] == "TAX_MISMATCH" and r["amount_inr"] == "1000.00" for r in rows
    )  # noqa: E501


def test_gate_is_false_with_no_high_pending_or_gap(bare_session, run_id):
    for e in bare_session.execute(select(AuditException)).scalars():
        e.severity = "LOW"
    bare_session.flush()
    result = auditra.review(bare_session, run_id)
    assert result.gaps == [] and result.pending_match_ids == []
    assert result.requires_gate is False


def test_evidence_gaps_are_reported_and_force_the_gate(bare_session, run_id):
    for e in bare_session.execute(select(AuditException)).scalars():
        e.severity = "LOW"
    bare_session.flush()
    empty, _ = exc_repo.upsert_exception(
        bare_session, fingerprint="a" * 64, exception_type="SUSPICIOUS_TRANSACTION",
        severity="LOW", explanation="x", run_id=run_id, sources=[],
    )  # fmt: skip
    ghost, _ = exc_repo.upsert_exception(
        bare_session, fingerprint="b" * 64, exception_type="SUSPICIOUS_TRANSACTION",
        severity="LOW", explanation="y", run_id=run_id,
        sources=[("BANK_TRANSACTION", "TXN-999", "EVIDENCE"), ("ACCOUNTING_ENTRY", "NOPE", "EVIDENCE")],
    )  # fmt: skip
    result = auditra.review(bare_session, run_id)
    reasons = {(g.exception_id, g.reason) for g in result.gaps}
    assert (empty.exception_id, "finding has no source records") in reasons
    assert (ghost.exception_id, "record not found") in reasons
    assert len([g for g in result.gaps if g.exception_id == ghost.exception_id]) == 2
    assert result.requires_gate is True


def test_missing_page_is_a_gap(bare_session, run_id):
    from app.models import BankTransaction

    txn = bare_session.execute(select(BankTransaction)).scalars().first()
    txn.source_page = None
    bare_session.flush()
    exc = by_type(bare_session, "UNMATCHED_BANK_DEBIT")
    from app.tools.evidence import check_evidence

    exc_repo.upsert_exception(
        bare_session, fingerprint="c" * 64, exception_type="SUSPICIOUS_TRANSACTION",
        severity="LOW", explanation="z", run_id=run_id,
        sources=[("BANK_TRANSACTION", txn.transaction_id, "EVIDENCE")],
    )  # fmt: skip
    probe = exc_repo.get_by_fingerprint(bare_session, "c" * 64)
    assert [g.reason for g in check_evidence(bare_session, probe)] == ["file or page missing"]
    assert exc is not None


def test_abort_is_accepted_on_an_open_finding(bare_session, run_id):
    exc = by_type(bare_session, "UNPAID_INVOICE")
    assert exc.status == "OPEN"
    submit_decision(bare_session, run_id=run_id, item_type="EXCEPTION", decision="ABORT",
                    reviewer="Asha", exception_id=exc.exception_id)  # fmt: skip
    assert exc.status == "OPEN"  # abort ends the run; it does not close the finding


def test_invalid_match_decisions_are_never_stored(bare_session, run_id):
    from app.models import ReviewDecision

    before = len(bare_session.execute(select(ReviewDecision)).scalars().all())
    with pytest.raises(ValueError):  # not a match of this run's latest attempt
        submit_decision(bare_session, run_id=run_id, item_type="MATCH_CANDIDATE",
                        decision="APPROVE", reviewer="Asha", match_id=10**9)  # fmt: skip
    m = match_repo.latest_matches(bare_session, run_id)[0]
    with pytest.raises(ValueError):  # not PENDING
        submit_decision(bare_session, run_id=run_id, item_type="MATCH_CANDIDATE",
                        decision="APPROVE", reviewer="Asha", match_id=m.match_id)  # fmt: skip
    assert len(bare_session.execute(select(ReviewDecision)).scalars().all()) == before


def test_second_decision_refused_and_rerun_keeps_a_resolved_finding(bare_session, run_id):
    auditra.review(bare_session, run_id)
    exc = by_type(bare_session, "UNPAID_INVOICE")
    kw = dict(run_id=run_id, item_type="EXCEPTION", exception_id=exc.exception_id)
    submit_decision(bare_session, decision="APPROVE", reviewer="Asha", **kw)
    with pytest.raises(ValueError):
        submit_decision(bare_session, decision="REJECT", reviewer="Ben", **kw)
    assert exc.status == "RESOLVED"
    later = run_repo.create_run(
        bare_session, period_start=PERIOD[0], period_end=PERIOD[1],
        input_fingerprint=sha256_hex("later"), config_hash=sha256_hex("t"),
    ).run_id  # fmt: skip
    reconcile(bare_session, later)
    analyze(bare_session, later, *PERIOD)
    auditra.review(bare_session, later)
    assert exc.status == "RESOLVED"
    events = [h.event_type for h in bare_session.execute(select(ExceptionHistory)).scalars()
              if h.exception_id == exc.exception_id]  # fmt: skip
    assert "RECURRENCE_FLAGGED" in events
    order = [e for e in events if e in {"DECISION_RECORDED", "STATUS_CHANGED"}]
    assert order.index("DECISION_RECORDED") < order.index("STATUS_CHANGED", 1)


def test_csv_neutralises_formulas_and_reports_are_never_overwritten(bare_session, run_id, tmp_path):
    from app.reporting.csv_report import _safe

    assert _safe("=HYPERLINK(1)") == "'=HYPERLINK(1)" and _safe("@x") == "'@x"
    assert _safe("-1") == "'-1" and _safe("INV-1") == "INV-1"
    first = generate_audit_report(bare_session, run_id, formats=("csv",), out_dir=tmp_path)
    submit_decision(bare_session, run_id=run_id, item_type="EXCEPTION", decision="ABORT",
                    reviewer="Asha", exception_id=by_type(bare_session, "UNPAID_INVOICE").exception_id,
                    comment="changes the report")  # fmt: skip
    second = generate_audit_report(bare_session, run_id, formats=("csv",), out_dir=tmp_path)
    assert first[0].sha256 != second[0].sha256 and first[0].file_path != second[0].file_path
    import hashlib
    from pathlib import Path

    for a in (first[0], second[0]):
        assert hashlib.sha256(Path(a.file_path).read_bytes()).hexdigest() == a.sha256
