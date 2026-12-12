"""ADR-15 on PostgreSQL: PDF, XLSX, CSV compatibility, exposure, AI fallback, actions."""

from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal

import pymupdf
import pytest
from openpyxl import load_workbook
from sqlalchemy import func, select, text
from supplied_load import load_supplied_pdfs

from app.agents.reconex import reconcile
from app.agents.sentrix import analyze
from app.agents.taxora import analyze as tax_analyze
from app.domain.errors import NotFound, RuleViolation
from app.domain.idempotency import sha256_hex
from app.llm.fake import FakeLLMClient
from app.models import AuditException, ExceptionHistory
from app.reporting.csv_report import COLUMNS
from app.reporting.data import FindingRow, ReportData, build_report_data
from app.reporting.pdf_report import write_pdf
from app.reporting.xlsx_report import write_xlsx
from app.repositories import runs as run_repo
from app.services import actions as action_service
from app.tools.audit_report import generate_audit_report

pytestmark = pytest.mark.integration
PERIOD = (date(2026, 4, 1), date(2026, 4, 30))
D = Decimal


@pytest.fixture(scope="module")
def loaded(engine):
    return load_supplied_pdfs(engine)


@pytest.fixture
def run_id(bare_session, loaded):
    rid = run_repo.create_run(
        bare_session, period_start=PERIOD[0], period_end=PERIOD[1],
        input_fingerprint=sha256_hex("reports-v2"), config_hash=sha256_hex("t"),
    ).run_id  # fmt: skip
    reconcile(bare_session, rid)
    analyze(bare_session, rid, *PERIOD)
    tax_analyze(bare_session, rid, *PERIOD)
    return rid


def pdf_text(path):
    with pymupdf.open(path) as doc:
        return "\n".join(page.get_text() for page in doc)


def test_exposure_and_kpis_match_the_oracle(bare_session, run_id):
    data = build_report_data(bare_session, run_id)
    assert len(data.findings) == 8
    k = data.kpis
    assert (k.total, k.affected_invoices, k.affected_transactions) == (8, 5, 6)
    ex = data.exposure
    assert ex.amount("OVERPAYMENT_SURPLUS") == D("141600.00")
    assert ex.amount("OUTSTANDING_INVOICE") == D("88500.00")
    assert ex.amount("UNMATCHED_DEBIT") == D("35400.00")
    assert ex.amount("TAX_VARIANCE") == D("1000.00")
    assert ex.payment_side == D("177000.00")
    assert ex.gross_finding_amount == D("408100.00")
    assert len(ex.overlaps) == 2
    assert data.classification.startswith("SYNTHETIC")


def test_chart_series_come_from_the_findings(bare_session, run_id):
    data = build_report_data(bare_session, run_id)
    s = data.chart_series()
    assert sum(n for _, n in s["severity"]) == 8
    assert sum(n for _, n in s["type"]) == 8
    assert sum(n for _, n in s["status"]) == 8
    assert dict(s["exposure"])["Overpayment surplus"] == D("141600.00")


def test_pdf_has_the_required_sections_and_no_invented_severity(bare_session, run_id, tmp_path):
    data = build_report_data(bare_session, run_id)
    out = write_pdf(data, tmp_path / "r.pdf")
    text_ = pdf_text(out)
    for needle in ("LedgerLens AI", "By Saffronyx.in", "Executive summary", "Graphical analysis",
                   "AI Audit Intelligence", "Detailed findings register",
                   "Management Decisions Required", "Final audit summary",
                   "SYNTHETIC SAMPLE DATA", "Not assigned", "does not initiate payments"):  # fmt: skip
        assert needle in text_, needle
    assert "CRITICAL" not in text_
    assert "confirmed fraud" in text_.lower()  # only as a disclaimer, never as a finding
    for f in data.findings:
        assert f"Finding #{f.exception_id}" in text_


def test_xlsx_has_seven_sheets_with_filters_freeze_validation_and_numbers(
    bare_session, run_id, tmp_path
):
    data = build_report_data(bare_session, run_id)
    wb = load_workbook(write_xlsx(data, tmp_path / "r.xlsx"))
    assert wb.sheetnames == ["Executive Dashboard", "Findings Register", "Transaction Evidence",
                             "Invoice Reconciliation", "AI Audit Interpretation",
                             "Action & Decision Tracker", "Run Metrics"]  # fmt: skip
    reg = wb["Findings Register"]
    assert reg.freeze_panes == "B2" and reg.auto_filter.ref
    assert reg.max_row == 1 + 8
    amounts = [reg.cell(row=r, column=5).value for r in range(2, 10)]
    assert all(isinstance(a, (int, float, Decimal)) for a in amounts)
    assert sum(D(str(a)) for a in amounts) == D("408100.00")
    assert {reg.cell(row=r, column=16).value for r in range(2, 10)} == {"Not assigned"}
    tracker = wb["Action & Decision Tracker"]
    assert tracker.data_validations.dataValidation
    assert tracker.cell(row=2, column=7).value in (None, "")  # unrecorded status stays blank
    assert len(wb["Executive Dashboard"]._charts) == 4
    inv = wb["Invoice Reconciliation"]
    assert {inv.cell(row=r, column=1).value for r in range(2, inv.max_row + 1)} >= {"INV-101"}


def test_csv_columns_are_unchanged_and_xlsx_is_deterministic(bare_session, run_id, tmp_path):
    arts = generate_audit_report(bare_session, run_id, formats=("csv", "xlsx"), out_dir=tmp_path)
    csv_path = next(a.file_path for a in arts if a.format == "CSV")
    with open(csv_path, encoding="utf-8") as fh:
        assert list(csv.DictReader(fh).fieldnames) == COLUMNS
    again = generate_audit_report(bare_session, run_id, formats=("xlsx",), out_dir=tmp_path)
    assert [a.artifact_id for a in again] == [a.artifact_id for a in arts if a.format == "XLSX"]


def test_ai_disabled_failing_and_invalid_all_keep_a_complete_report(bare_session, run_id):
    plain = build_report_data(bare_session, run_id)
    assert plain.interpretation.overview_source == "DETERMINISTIC"

    class Boom:
        def explain(self, *a, **k):
            raise RuntimeError("gateway down")

    for client in (Boom(), FakeLLMClient("invalid_json"), FakeLLMClient("invented_number")):
        data = build_report_data(bare_session, run_id, client)
        assert data.interpretation.overview_source == "DETERMINISTIC"
        assert data.interpretation.observations == plain.interpretation.observations
        assert data.exposure == plain.exposure  # a model never touches a figure


def test_every_observation_cites_only_known_ids(bare_session, run_id):
    data = build_report_data(bare_session, run_id)
    known_f = {f.exception_id for f in data.findings}
    known_t = {t for f in data.findings for t in f.transaction_ids}
    for o in data.interpretation.observations:
        assert set(o.finding_ids) <= known_f
        assert set(o.transaction_ids) <= known_t
    kinds = {o.kind for o in data.interpretation.observations}
    assert kinds <= {"FACT", "AI_INTERPRETATION"}


def test_report_generation_changes_no_finding_or_history(bare_session, run_id, tmp_path):
    before = (
        [
            (e.exception_id, e.status)
            for e in bare_session.execute(select(AuditException)).scalars()
        ],
        bare_session.execute(select(func.count()).select_from(ExceptionHistory)).scalar_one(),
    )
    generate_audit_report(bare_session, run_id, formats=("csv", "pdf", "xlsx"), out_dir=tmp_path)
    after = (
        [
            (e.exception_id, e.status)
            for e in bare_session.execute(select(AuditException)).scalars()
        ],
        bare_session.execute(select(func.count()).select_from(ExceptionHistory)).scalar_one(),
    )
    assert before == after
    assert run_repo.get_run(bare_session, run_id).status == "CREATED"


def test_a_run_with_no_findings_still_produces_all_reports(bare_session, loaded, tmp_path):
    rid = run_repo.create_run(
        bare_session, period_start=PERIOD[0], period_end=PERIOD[1],
        input_fingerprint=sha256_hex("empty-v2"), config_hash=sha256_hex("t"),
    ).run_id  # fmt: skip
    arts = generate_audit_report(
        bare_session, rid, formats=("csv", "pdf", "xlsx"), out_dir=tmp_path
    )
    assert {a.format for a in arts} == {"CSV", "PDF", "XLSX"}
    data = build_report_data(bare_session, rid)
    assert data.kpis.total == 0 and data.interpretation.observations[0].title == "No findings"
    assert "Not shown" in pdf_text(next(a.file_path for a in arts if a.format == "PDF"))


def _row(i: int) -> FindingRow:
    return FindingRow(
        exception_id=i, exception_type="OVERPAYMENT", severity="HIGH", status="OPEN",
        amount="10.00", related_invoice=f"INV-{i}", related_transaction="", narrative="n",
        narrative_source="TEMPLATE", narrative_model="", follow_up="f", sources=(), decisions=(),
        evidence_complete=True, transaction_ids=(f"TXN-{i}",), explanation="e",
        remedy="r", evidence_needed="x", decision_needed="d", group="Immediate investigation",
        usual_role="Accounts payable",
    )  # fmt: skip


def test_five_hundred_findings_render_without_error(tmp_path):
    data = ReportData("r", PERIOD[0], PERIOD[1], tuple(_row(i) for i in range(500)),
                      classification="UNSPECIFIED")  # fmt: skip
    assert write_pdf(data, tmp_path / "big.pdf").stat().st_size > 10_000
    wb = load_workbook(write_xlsx(data, tmp_path / "big.xlsx"))
    assert wb["Findings Register"].max_row == 501


def test_actions_are_recorded_separately_from_finding_status(bare_session, run_id, tmp_path):
    exc = bare_session.execute(select(AuditException)).scalars().first()
    status = exc.status
    a = action_service.create_action(
        bare_session, exception_id=exc.exception_id, description="  Call the vendor ",
        actor="Asha", owner="  ", owner_role="Accounts payable",
    )  # fmt: skip
    assert a.action_description == "Call the vendor" and a.owner is None  # blank is not recorded
    action_service.update_action(bare_session, a.action_id, actor="Asha", status="COMPLETED")
    assert exc.status == status  # completing an action never resolves the finding
    data = build_report_data(bare_session, run_id)
    row = next(f for f in data.findings if f.exception_id == exc.exception_id)
    assert row.actions[0].owner == "Not assigned" and row.actions[0].status == "COMPLETED"
    wb = load_workbook(write_xlsx(data, tmp_path / "a.xlsx"))
    statuses = {c.value for c in wb["Action & Decision Tracker"]["G"]}
    assert "COMPLETED" in statuses


def test_action_rules_and_append_only_history(bare_session, run_id):
    exc = bare_session.execute(select(AuditException)).scalars().first()
    with pytest.raises(NotFound):
        action_service.create_action(bare_session, exception_id=10**9, description="x", actor="A")
    with pytest.raises(RuleViolation):
        action_service.create_action(bare_session, exception_id=exc.exception_id,
                                     description=" ", actor="A")  # fmt: skip
    with pytest.raises(RuleViolation):
        action_service.create_action(bare_session, exception_id=exc.exception_id,
                                     description="x", actor=" ")  # fmt: skip
    a = action_service.create_action(bare_session, exception_id=exc.exception_id,
                                     description="x", actor="A")  # fmt: skip
    with pytest.raises(RuleViolation):
        action_service.update_action(bare_session, a.action_id, actor="A", status="DONE")
    action_service.update_action(bare_session, a.action_id, actor="A", status="IN_PROGRESS")
    with pytest.raises(Exception, match="append-only"):
        bare_session.execute(text("UPDATE finding_action_events SET actor = 'x'"))


def test_report_metrics_match_the_metrics_api_in_pdf_and_xlsx(bare_session, run_id, tmp_path):
    from app.metrics.calculations import display
    from app.metrics.collector import collect_metrics

    data = build_report_data(bare_session, run_id)
    by_id = collect_metrics(bare_session, run_id).by_id()
    expected = {by_id[i].name: display(by_id[i].unit, by_id[i].value) for i in
                ("find.total", "find.open_high", "find.provenance", "match.auto_rate")}  # fmt: skip
    shown = {n: v for n, v, _ in data.metrics}
    assert {k: shown[k] for k in expected} == expected  # one calculation feeds API, PDF and XLSX
    assert shown["Findings"] == "8" and shown["Evidence provenance completeness"] == "100.00%"
    sheet = load_workbook(write_xlsx(data, tmp_path / "m.xlsx"))["Run Metrics"]
    assert {sheet.cell(row=r, column=1).value: sheet.cell(row=r, column=2).value
            for r in range(6, sheet.max_row + 1)} == shown  # fmt: skip
    doc = pymupdf.open(write_pdf(data, tmp_path / "m.pdf"))
    text = " ".join(" ".join(p.get_text() for p in doc).split())  # cells wrap
    assert "Audit run metrics" in text and "Evidence provenance completeness" in text
    assert "time" not in {n.lower() for n in shown}  # nothing clock-based leaks into a report


def test_xlsx_never_turns_document_text_into_a_formula(bare_session, run_id, tmp_path):
    from dataclasses import replace

    data = build_report_data(bare_session, run_id)
    evil = '=HYPERLINK("http://x","y")'
    f0 = replace(data.findings[0], related_invoice=evil, transaction_ids=("+SUM(A1)",))
    t0 = replace(data.transactions[0], transaction_id="@cmd", invoice_ids=("-1+1",))
    i0 = replace(data.invoices[0], invoice_id=evil)
    data = replace(data, findings=(f0, *data.findings[1:]), transactions=(t0, *data.transactions[1:]),
                   invoices=(i0, *data.invoices[1:]))  # fmt: skip
    wb = load_workbook(write_xlsx(data, tmp_path / "x.xlsx"))
    formulas = [(ws.title, c.coordinate) for ws in wb for row in ws.iter_rows() for c in row
                if c.data_type == "f"]  # fmt: skip
    assert formulas == []  # nothing in the workbook is a live formula
    texts = [str(c.value) for ws in wb for row in ws.iter_rows() for c in row if c.value]
    assert any(t.startswith("'=HYPERLINK") for t in texts)  # the text is kept, neutralised
    assert any(t == "'@cmd" for t in texts) and any(t.startswith("'+SUM") for t in texts)
