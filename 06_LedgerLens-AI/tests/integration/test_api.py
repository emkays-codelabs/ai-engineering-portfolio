"""Phase 11: the REST API over the services (T-28, T-29, T-30)."""

from __future__ import annotations

import csv
import io
import json
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pdf_factory import invoice_pdf, statement_pdf
from supplied_load import INVOICE_PDF, STATEMENT_PDF

from app.api.main import create_app
from app.config import Settings

pytestmark = pytest.mark.integration
ORIGIN = "http://127.0.0.1:8080"
REFERENCE = Path(__file__).resolve().parents[2] / "backend" / "app" / "seed_data" / "reference.json"


@pytest.fixture
def api(fresh, url, dsn, tmp_path):
    def build(**ctx_kw):
        settings = Settings(
            database_url=url, data_dir=tmp_path / "data", reports_dir=tmp_path / "r"
        )
        ctx = fresh(**ctx_kw)
        return TestClient(create_app(settings, ctx, dsn))

    return build


def post_run(client, statement=STATEMENT_PDF, invoices=INVOICE_PDF, **form):
    data = {"period_start": "2026-04-01", "period_end": "2026-04-30", **form}
    with Path(statement).open("rb") as s, Path(invoices).open("rb") as i:
        return client.post(
            "/api/v1/runs", data=data,
            files={"statement": (Path(statement).name, s, "application/pdf"),
                   "invoices": (Path(invoices).name, i, "application/pdf")},
        )  # fmt: skip


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def test_t28_openapi_is_valid_and_money_is_never_a_number(api):
    client = api()
    spec = client.get("/openapi.json").json()
    assert spec["openapi"].startswith("3.") and spec["info"]["title"] == "LedgerLens AI API"
    paths = set(spec["paths"])
    assert {"/health", "/api/v1/runs", "/api/v1/runs/{run_id}/findings",
            "/api/v1/runs/{run_id}/review-decisions", "/api/v1/runs/{run_id}/resume",
            "/api/v1/reports/{artifact_id}/download"} <= paths  # fmt: skip
    assert all(p == "/health" or p.startswith("/api/v1/") for p in paths)
    assert not any(n.get("type") == "number" for n in walk(spec))  # no float anywhere
    props = spec["components"]["schemas"]
    for model, names in {
        "TransactionView": ["amount"], "MatchView": ["matched_amount"], "FindingView": ["amount"],
        "TaxView": ["invoice_tax", "booked_tax", "difference", "total_difference"],
    }.items():  # fmt: skip
        for name in names:
            assert props[model]["properties"][name]["type"] == "string", (model, name)
    json.dumps(spec)  # serialisable


def test_defaults_are_loopback_only():
    from app.config import Settings

    s = Settings(database_url="postgresql://u:p@127.0.0.1:5433/x")
    assert s.api_host == "127.0.0.1"
    assert "*" not in s.api_cors_origins


def test_health_settings_and_unknown_run(api):
    client = api()
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}
    cfg = client.get("/api/v1/settings").json()
    assert cfg["llm_enabled"] is False and cfg["thresholds"]["tax_tolerance_inr"] == "0.01"
    bad = client.get("/api/v1/runs/not-a-uuid")
    assert bad.status_code == 404 and bad.json()["error"]["code"] == "NOT_FOUND"
    other = client.get("/api/v1/runs/00000000-0000-0000-0000-000000000000")
    assert other.status_code == 404 and "error" in other.json()
    assert client.get("/nope").json()["error"]["code"] == "HTTP_ERROR"
    assert client.get("/health").headers["x-content-type-options"] == "nosniff"


def test_cors_allows_the_frontend_origin_only(api):
    client = api()
    ok = client.get("/health", headers={"Origin": ORIGIN})
    assert ok.headers["access-control-allow-origin"] == ORIGIN
    no = client.get("/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in no.headers


def test_t29_upload_rejects_wrong_type_oversize_and_malformed_pdf(api, tmp_path):
    client = api(max_upload_bytes=200_000)
    txt = tmp_path / "a.txt"
    txt.write_text("hello")
    r = post_run(client, statement=txt)
    assert r.status_code == 415 and r.json()["error"]["code"] == "FILE_INVALID"
    # right extension, wrong MIME type
    with STATEMENT_PDF.open("rb") as s, INVOICE_PDF.open("rb") as i:
        r = client.post("/api/v1/runs", data={"period_start": "2026-04-01", "period_end": "2026-04-30"},
                        files={"statement": ("a.pdf", s, "text/plain"),
                               "invoices": ("b.pdf", i, "application/pdf")})  # fmt: skip
    assert r.status_code == 415
    # oversize
    big = tmp_path / "big.pdf"
    big.write_bytes(b"%PDF-1.4\n" + b"0" * 300_000)
    r = post_run(client, statement=big)
    assert r.status_code == 413 and r.json()["error"]["code"] == "FILE_TOO_LARGE"
    # not a PDF although named like one
    fake = tmp_path / "fake.pdf"
    fake.write_bytes(b"this is not a pdf at all")
    r = post_run(client, statement=fake)
    assert r.status_code == 422 and r.json()["error"]["code"] == "FILE_INVALID"
    # starts like a PDF but cannot be opened
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"%PDF-1.4\nthis is not a real pdf body\n%%EOF\n")
    r = post_run(client, statement=broken)
    assert r.status_code == 422 and r.json()["error"]["code"] == "PDF_PARSE_FAILED"
    # no run was created by any of these
    assert client.get("/api/v1/runs").json() == []


def test_upload_validates_the_period_and_distinct_names(api):
    client = api()
    r = post_run(client, period_start="2026-05-01", period_end="2026-04-01")
    assert r.status_code == 422
    r = post_run(client, period_start="not-a-date")
    assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    r = post_run(client, invoices=STATEMENT_PDF)  # same file name twice
    assert r.status_code == 422


def test_t30_a_full_run_through_the_api(api):
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    from app.schemas.records import AccountingEntry

    client = api(vendor_master=ref["vendor_master"],
                 accounting_entries=[AccountingEntry.model_validate(e) for e in ref["accounting_entries"]])  # fmt: skip
    created = post_run(client)
    assert created.status_code == 202
    run_id = created.json()["run_id"]
    run = client.get(f"/api/v1/runs/{run_id}").json()
    assert run["status"] == "WAITING_FOR_REVIEW"
    assert run["counts"]["findings"] == 8 and run["counts"]["transactions"] == 12

    findings = client.get(f"/api/v1/runs/{run_id}/findings").json()
    assert len(findings) == 8 and all(f["sources"] and f["evidence_complete"] for f in findings)
    assert {f["exception_type"] for f in findings} == {
        "OVERPAYMENT", "DUPLICATE_PAYMENT_CANDIDATE", "PARTIAL_PAYMENT", "UNMATCHED_BANK_DEBIT",
        "UNPAID_INVOICE", "TAX_MISMATCH"}  # fmt: skip
    inv101 = next(f for f in findings if f["exception_type"] == "OVERPAYMENT"
                  and f["related_invoice"] == "INV-101")  # fmt: skip
    assert inv101["amount"] == "118000.00" and isinstance(inv101["amount"], str)
    assert {s["file"] for s in inv101["sources"]} >= {"02_Synthetic_Bank_Statement.pdf"}
    assert [f["severity"] for f in client.get(f"/api/v1/runs/{run_id}/findings",
            params={"severity": "HIGH"}).json()] == ["HIGH"] * 4  # fmt: skip

    txns = client.get(f"/api/v1/runs/{run_id}/transactions").json()
    t8 = next(t for t in txns if t["transaction_id"] == "TXN-008")
    assert t8["amount"] == "35400.00" and t8["matches"][0]["match_type"] == "UNMATCHED"
    tax = client.get(f"/api/v1/runs/{run_id}/tax-differences").json()
    assert [t for t in tax if t["is_mismatch"]][0]["difference"] == "1000.00"
    docs = client.get(f"/api/v1/runs/{run_id}/documents").json()
    assert len(docs["documents"]) == 2

    items = client.get(f"/api/v1/runs/{run_id}/review-items").json()
    assert items and all(i["item"].startswith("EXCEPTION:") for i in items)
    first = items[0]["item"]
    body = {"item": first, "decision": "APPROVE", "comment": "checked"}
    for bad in ({**body}, {**body, "reviewer": ""}, {**body, "reviewer": "   "}):
        r = client.post(f"/api/v1/runs/{run_id}/review-decisions", json=bad)
        assert r.status_code == 422 and r.json()["error"]["code"] == "VALIDATION_ERROR"
    assert client.get(f"/api/v1/runs/{run_id}/review-decisions").json() == []
    ok = client.post(f"/api/v1/runs/{run_id}/review-decisions", json={**body, "reviewer": "Asha"})
    assert ok.status_code == 201 and ok.json()["exception_status"] == "RESOLVED"
    again = client.post(f"/api/v1/runs/{run_id}/review-decisions", json={**body, "reviewer": "Ben"})
    assert again.status_code == 409 and again.json()["error"]["code"] == "RULE_VIOLATION"
    wrong = client.post(f"/api/v1/runs/{run_id}/review-decisions",
                        json={**body, "item": "EXCEPTION:999999", "reviewer": "Asha"})  # fmt: skip
    assert wrong.status_code == 409
    junk = client.post(f"/api/v1/runs/{run_id}/review-decisions",
                       json={**body, "item": "garbage", "reviewer": "Asha"})  # fmt: skip
    assert junk.status_code == 422

    early = client.post(f"/api/v1/runs/{run_id}/resume")  # not all gated items decided yet
    assert early.status_code == 202
    assert client.get(f"/api/v1/runs/{run_id}").json()["status"] == "WAITING_FOR_REVIEW"
    for item in items[1:]:
        client.post(f"/api/v1/runs/{run_id}/review-decisions",
                    json={"item": item["item"], "decision": "APPROVE", "reviewer": "Asha"})  # fmt: skip
    assert client.post(f"/api/v1/runs/{run_id}/resume").status_code == 202
    final = client.get(f"/api/v1/runs/{run_id}").json()
    assert final["status"] == "COMPLETED"  # every finding approved, so nothing stays open
    assert client.post(f"/api/v1/runs/{run_id}/resume").status_code == 409

    history = client.get(f"/api/v1/runs/{run_id}/review-decisions").json()
    assert {h["reviewer"] for h in history} == {"Asha"} and len(history) == len(items)

    reports = client.get(f"/api/v1/runs/{run_id}/reports").json()
    assert {r["format"] for r in reports} == {"CSV", "PDF"}
    csv_report = next(r for r in reports if r["format"] == "CSV")
    got = client.get(csv_report["download_url"])
    assert got.status_code == 200 and got.headers["content-type"].startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(got.text)))
    assert len(rows) == 8 and all(r["source_ids"] for r in rows)
    pdf = client.get(next(r for r in reports if r["format"] == "PDF")["download_url"])
    assert pdf.content.startswith(b"%PDF-")
    assert client.get("/api/v1/reports/999999/download").status_code == 404
    extra = client.post(f"/api/v1/runs/{run_id}/reports", json={"formats": ["csv"]})
    assert extra.status_code == 201
    assert (
        client.post(f"/api/v1/runs/{run_id}/reports", json={"formats": ["docx"]}).status_code == 422
    )


def test_a_clean_run_completes_through_the_api_and_is_reused(api, tmp_path):
    client = api(accounting_entries=(), vendor_master=())
    s_pdf, i_pdf = statement_pdf(tmp_path / "s.pdf"), invoice_pdf(tmp_path / "i.pdf")
    first = post_run(client, s_pdf, i_pdf)
    run_id = first.json()["run_id"]
    assert client.get(f"/api/v1/runs/{run_id}").json()["status"] == "COMPLETED"
    again = post_run(client, s_pdf, i_pdf)
    assert again.status_code == 202 and again.json()["reused"] is True
    assert again.json()["run_id"] == run_id
    forced = post_run(client, s_pdf, i_pdf, force_new="true")
    assert forced.json()["run_id"] != run_id and forced.json()["reused"] is False
    assert len(client.get("/api/v1/runs").json()) == 2


def test_download_refuses_a_file_outside_the_reports_folder(api, tmp_path, url):
    from sqlalchemy import create_engine, text

    client = api(accounting_entries=(), vendor_master=())
    run_id = post_run(client, statement_pdf(tmp_path / "s.pdf"),
                      invoice_pdf(tmp_path / "i.pdf")).json()["run_id"]  # fmt: skip
    created = next(r for r in client.get(f"/api/v1/runs/{run_id}/reports").json()
                   if r["format"] == "CSV")  # fmt: skip
    assert client.get(created["download_url"]).status_code == 200
    outside = tmp_path / "secret.txt"
    outside.write_text("not a report")
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text("UPDATE report_artifacts SET file_path = :p"), {"p": str(outside)})
    engine.dispose()
    assert client.get(created["download_url"]).status_code == 404


def test_foreign_origin_and_host_cannot_drive_the_api(api):
    client = api()
    url = "/api/v1/runs/00000000-0000-0000-0000-000000000000/resume"
    evil = client.post(url, headers={"Origin": "http://evil.example"})
    assert evil.status_code == 403 and evil.json()["error"]["code"] == "FORBIDDEN"
    ok = client.post(url, headers={"Origin": ORIGIN})
    assert ok.status_code == 404  # allowed origin reaches the route (run does not exist)
    rebind = client.get("/health", headers={"Host": "evil.example"})
    assert rebind.status_code == 403
    assert client.get("/health", headers={"Host": "127.0.0.1:8000"}).status_code == 200


def test_decision_item_ids_must_be_plain_ascii_digits(api, tmp_path):
    client = api(accounting_entries=(), vendor_master=())
    run_id = post_run(client, statement_pdf(tmp_path / "s.pdf"),
                      invoice_pdf(tmp_path / "i.pdf")).json()["run_id"]  # fmt: skip
    for bad in ("EXCEPTION:²", "EXCEPTION:99999999999", "EXCEPTION:", "EXCEPTION:-1"):
        r = client.post(f"/api/v1/runs/{run_id}/review-decisions",
                        json={"item": bad, "decision": "APPROVE", "reviewer": "Asha"})  # fmt: skip
        assert r.status_code == 422, bad


def _ref_client(api):
    from app.schemas.records import AccountingEntry

    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    return api(
        vendor_master=ref["vendor_master"],
        accounting_entries=[AccountingEntry.model_validate(e) for e in ref["accounting_entries"]],
    )


def _status(client, run_id):
    return client.get(f"/api/v1/runs/{run_id}").json()["status"]


def _set_status(client, run_id, status):
    from app.database import session_scope
    from app.repositories import runs as run_repo

    with session_scope(client.app.state.ledgerlens.ctx.engine) as s:
        run_repo.set_status(s, uuid.UUID(run_id), status)


def test_a_second_resume_while_one_is_in_flight_is_refused(api):
    """The database claim is the lock: a run another process already claimed answers 409."""
    client = _ref_client(api)
    run_id = post_run(client).json()["run_id"]
    _set_status(client, run_id, "RUNNING")  # what a claim by another API process looks like
    r = client.post(f"/api/v1/runs/{run_id}/resume")
    assert r.status_code == 409
    _set_status(client, run_id, "WAITING_FOR_REVIEW")
    assert client.post(f"/api/v1/runs/{run_id}/resume").status_code == 202


def test_claim_is_won_by_exactly_one_caller(api):
    from app.database import session_scope
    from app.repositories import runs as run_repo

    client = _ref_client(api)
    run_id = uuid.UUID(post_run(client).json()["run_id"])
    engine = client.app.state.ledgerlens.ctx.engine
    wins = []
    for _ in range(2):  # two callers, one after the other; each commits its own claim attempt
        with session_scope(engine) as s:
            wins.append(run_repo.claim_for_resume(s, run_id))
    assert wins == [True, False]


def test_a_transient_resume_fault_keeps_a_paused_run_waiting(api, monkeypatch):
    from app.services import audit_run

    client = _ref_client(api)
    run_id = post_run(client).json()["run_id"]
    assert _status(client, run_id) == "WAITING_FOR_REVIEW"

    def boom(*a, **k):
        raise ConnectionError("database restarted")

    monkeypatch.setattr(audit_run, "resume_run", boom)
    assert client.post(f"/api/v1/runs/{run_id}/resume").status_code == 202
    assert _status(client, run_id) == "WAITING_FOR_REVIEW"  # paused checkpoint: not FAILED


def test_a_resume_fault_settles_by_checkpoint_state_in_the_service(api, monkeypatch):
    """The CLI and the API share one recovery: paused or unreadable -> WAITING, ended -> FAILED."""
    from app.services import audit_run

    client = _ref_client(api)
    ctx = client.app.state.ledgerlens.ctx

    class Graph:
        def __init__(self, next_nodes, state_error=False):
            self.next_nodes, self.state_error = next_nodes, state_error

        def invoke(self, *a, **k):
            raise ConnectionError("database restarted")

        def get_state(self, config):
            if self.state_error:
                raise ConnectionError("checkpointer down")
            return type("S", (), {"next": self.next_nodes})()

    for graph, expected in [
        (Graph(("human_review_node",)), "WAITING_FOR_REVIEW"),
        (Graph((), state_error=True), "WAITING_FOR_REVIEW"),
        (Graph(()), "FAILED"),
    ]:
        run_id = post_run(client, force_new=True).json()["run_id"]
        with monkeypatch.context() as m, pytest.raises(ConnectionError):
            m.setattr(audit_run, "build_graph", lambda *a, _g=graph, **k: _g)
            audit_run.resume_run(ctx, None, uuid.UUID(run_id))
        assert _status(client, run_id) == expected


def test_startup_marks_runs_left_running_as_failed_and_keeps_waiting_ones(api):
    from app.api.main import create_app

    client = _ref_client(api)
    waiting = post_run(client).json()["run_id"]
    stuck = post_run(client, force_new=True).json()["run_id"]
    _set_status(client, stuck, "RUNNING")
    state = client.app.state.ledgerlens
    create_app(state.settings, state.ctx, state.dsn)  # a restart of the API process
    assert _status(client, stuck) == "FAILED"
    assert _status(client, waiting) == "WAITING_FOR_REVIEW"


def test_frontend_contract_snapshot_matches_the_live_api():
    """frontend/tests/openapi.json is what the frontend contract test checks its client against.
    If the API changes, regenerate it: uv run python tests/integration/openapi_snapshot.py"""
    from openapi_snapshot import TARGET, current_spec

    assert json.loads(TARGET.read_text(encoding="utf-8")) == json.loads(json.dumps(current_spec()))


def test_reads_are_scoped_to_the_run_in_the_url(api, tmp_path):
    """Two runs with different invoice files must not see each other's invoices or tax rows."""
    from app.schemas.records import AccountingEntry

    entry = AccountingEntry.model_validate(
        {"entry_key": "ACC:INV-101:2026-04-02", "invoice_id": "INV-101", "vendor_name": "ACME OFFICE SYSTEMS",
         "booked_total": "118000.00", "booked_tax": "18000.00", "entry_date": "2026-04-02"}
    )  # fmt: skip
    client = api(accounting_entries=[entry], vendor_master=())
    stmt = statement_pdf(tmp_path / "s.pdf")
    other = [{"seller": "ACME OFFICE SYSTEMS", "number": "INV-103", "date": "2026-04-03",
              "taxable": "1000.00", "cgst": "90.00", "sgst": "90.00", "total": "1180.00"}]  # fmt: skip
    a = post_run(client, stmt, invoice_pdf(tmp_path / "a.pdf")).json()["run_id"]
    b = post_run(client, stmt, invoice_pdf(tmp_path / "b.pdf", invoices=other)).json()["run_id"]
    assert a != b
    tax_a = client.get(f"/api/v1/runs/{a}/tax-differences").json()
    tax_b = client.get(f"/api/v1/runs/{b}/tax-differences").json()
    assert [t["invoice_id"] for t in tax_a] == ["INV-101"]
    assert tax_b == []
    docs_a = {d["file_name"] for d in client.get(f"/api/v1/runs/{a}/documents").json()["documents"]}
    docs_b = {d["file_name"] for d in client.get(f"/api/v1/runs/{b}/documents").json()["documents"]}
    assert docs_a == {"s.pdf", "a.pdf"} and docs_b == {"s.pdf", "b.pdf"}
    # the shared statement belongs to both runs; counts agree with the rows listed
    for rid in (a, b):
        rows = client.get(f"/api/v1/runs/{rid}/transactions").json()
        assert rows and client.get(f"/api/v1/runs/{rid}").json()["counts"]["transactions"] == len(
            rows
        )
    from app.database import session_scope
    from app.repositories import invoices as invoice_repo

    with session_scope(client.app.state.ledgerlens.ctx.engine) as s:
        ids_a = {i.invoice_id for i, _ in invoice_repo.list_invoices_with_vendor(s, uuid.UUID(a))}
        ids_b = {i.invoice_id for i, _ in invoice_repo.list_invoices_with_vendor(s, uuid.UUID(b))}
    assert ids_a == {"INV-101", "INV-102"} and ids_b == {"INV-103"}


def test_same_file_name_in_two_runs_does_not_mix_records(api, tmp_path):
    """Scoping is by registered document id, so two uploads that share a file NAME stay apart."""
    from app.database import session_scope
    from app.repositories import invoices as invoice_repo

    client = api(accounting_entries=[], vendor_master=())
    stmt = statement_pdf(tmp_path / "s.pdf")
    (tmp_path / "x").mkdir()
    (tmp_path / "y").mkdir()
    first = invoice_pdf(tmp_path / "x" / "inv.pdf")
    other = [{"seller": "ACME OFFICE SYSTEMS", "number": "INV-103", "date": "2026-04-03",
              "taxable": "1000.00", "cgst": "90.00", "sgst": "90.00", "total": "1180.00"}]  # fmt: skip
    second = invoice_pdf(tmp_path / "y" / "inv.pdf", invoices=other)
    a = post_run(client, stmt, first).json()["run_id"]
    b = post_run(client, stmt, second).json()["run_id"]
    with session_scope(client.app.state.ledgerlens.ctx.engine) as s:
        ids_a = {i.invoice_id for i, _ in invoice_repo.list_invoices_with_vendor(s, uuid.UUID(a))}
        ids_b = {i.invoice_id for i, _ in invoice_repo.list_invoices_with_vendor(s, uuid.UUID(b))}
    assert ids_a == {"INV-101", "INV-102"} and ids_b == {"INV-103"}


def test_extraction_failure_is_reviewed_through_the_api(api, tmp_path):

    client = api(accounting_entries=[], vendor_master=())
    bad = statement_pdf(tmp_path / "bad.pdf", closing="1.00")
    run_id = post_run(client, bad, invoice_pdf(tmp_path / "i.pdf")).json()["run_id"]
    items = client.get(f"/api/v1/runs/{run_id}/review-items").json()
    assert [i["item"] for i in items] == ["EXTRACTION_FAILURE"]
    assert client.get(f"/api/v1/runs/{run_id}/documents").json()[
        "validation_issues"
    ]  # shown to the reviewer
    # a correction that fails the record schema is refused and never stored
    r = client.post(f"/api/v1/runs/{run_id}/review-decisions",
                    json={"item": "EXTRACTION_FAILURE", "decision": "CORRECT", "reviewer": "Asha",
                          "payload": {"statement": {"header": {"bad": 1}, "transactions": []}}})  # fmt: skip
    assert r.status_code == 409
    assert client.get(f"/api/v1/runs/{run_id}/review-decisions").json() == []
    r = client.post(f"/api/v1/runs/{run_id}/review-decisions",
                    json={"item": "EXTRACTION_FAILURE", "decision": "ABORT", "reviewer": "Asha"})  # fmt: skip
    assert r.status_code == 201
    assert client.get(f"/api/v1/runs/{run_id}/review-items").json() == []  # answered
    assert client.post(f"/api/v1/runs/{run_id}/resume").status_code == 202
    assert _status(client, run_id) == "FAILED"


def _upload(client, statement_name, content_type="application/pdf"):
    with STATEMENT_PDF.open("rb") as s, INVOICE_PDF.open("rb") as i:
        return client.post(
            "/api/v1/runs", data={"period_start": "2026-04-01", "period_end": "2026-04-30"},
            files={"statement": (statement_name, s, content_type),
                   "invoices": ("inv.pdf", i, "application/pdf")},
        )  # fmt: skip


def test_windows_device_names_are_refused_and_x_pdf_is_accepted(api):
    client = api(accounting_entries=[], vendor_master=())
    for name in ("CON.pdf", "nul.pdf", "Com1.pdf", "LPT9.PDF", "aux.tar.pdf"):
        r = _upload(client, name)
        assert r.status_code == 415 and r.json()["error"]["code"] == "FILE_INVALID", name
    assert client.get("/api/v1/runs").json() == []
    assert _upload(client, "statement.pdf", "application/x-pdf").status_code == 202


def test_an_oversized_body_is_refused_before_it_is_read(api):
    client = api(max_upload_bytes=100_000)  # body limit is 2 x 100 000 + 1 MiB
    body = b"x" * (2 * 1024 * 1024)
    r = client.post("/api/v1/runs", content=body,
                    headers={"Content-Type": "multipart/form-data; boundary=zz"})  # fmt: skip
    assert r.status_code == 413 and r.json()["error"]["code"] == "FILE_TOO_LARGE"

    def chunks():  # no Content-Length: counted while streaming
        for _ in range(40):
            yield b"y" * 65536

    r = client.post("/api/v1/runs", content=chunks(),
                    headers={"Content-Type": "multipart/form-data; boundary=zz"})  # fmt: skip
    assert r.status_code == 413


def test_settings_say_whether_reference_data_is_loaded(api):
    assert (
        api(vendor_master=(), accounting_entries=())
        .get("/api/v1/settings")
        .json()["reference_loaded"]
        is False
    )
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    assert _ref_client(api).get("/api/v1/settings").json()["reference_loaded"] is True
    assert ref  # the reference file itself is the source of that flag


def test_llm_narratives_are_cached_so_reads_do_not_call_the_model_again(api):
    from app.llm.fake import FakeLLMClient

    fake = FakeLLMClient()
    from app.schemas.records import AccountingEntry

    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    client = api(vendor_master=ref["vendor_master"], llm=fake,
                 accounting_entries=[AccountingEntry.model_validate(e) for e in ref["accounting_entries"]])  # fmt: skip
    run_id = post_run(client).json()["run_id"]
    first = client.get(f"/api/v1/runs/{run_id}/findings").json()
    calls = len(fake.calls)
    assert calls > 0 and any(f["narrative_source"] == "LLM" for f in first)
    again = client.get(f"/api/v1/runs/{run_id}/findings").json()
    # A report adds one validated overview call (ADR-15); a second report must add none.
    client.post(f"/api/v1/runs/{run_id}/reports", json={"formats": ["csv"]})
    after_first_report = len(fake.calls)
    assert after_first_report <= calls + 1 and again == first
    client.post(f"/api/v1/runs/{run_id}/reports", json={"formats": ["csv", "xlsx"]})
    assert len(fake.calls) == after_first_report


def test_decisions_need_a_run_that_is_waiting_for_review(api):
    client = _ref_client(api)
    run_id = post_run(client).json()["run_id"]
    item = client.get(f"/api/v1/runs/{run_id}/review-items").json()[0]["item"]
    _set_status(client, run_id, "RUNNING")
    r = client.post(f"/api/v1/runs/{run_id}/review-decisions",
                    json={"item": item, "decision": "APPROVE", "reviewer": "Asha"})  # fmt: skip
    assert (
        r.status_code == 409 and client.get(f"/api/v1/runs/{run_id}/review-decisions").json() == []
    )


def test_an_unexpected_value_error_is_a_500_not_a_rule_violation(api, monkeypatch):
    from app.api import routes

    client = api()

    def boom(*a, **k):
        raise ValueError("a bug somewhere")

    monkeypatch.setattr(routes.queries, "list_runs", boom)
    r = TestClient(client.app, raise_server_exceptions=False).get("/api/v1/runs")
    assert r.status_code == 500 and r.json()["error"]["code"] == "INTERNAL_ERROR"


def _decide(client, run_id, item, decision, **extra):
    return client.post(f"/api/v1/runs/{run_id}/review-decisions",
                       json={"item": item, "decision": decision, "reviewer": "Asha", **extra})  # fmt: skip


def test_a_decision_must_belong_to_the_gate_the_run_waits_at(api, tmp_path):
    client = _ref_client(api)
    bad = statement_pdf(tmp_path / "bad.pdf", closing="1.00")
    extraction = post_run(client, bad, INVOICE_PDF).json()["run_id"]
    assert _decide(client, extraction, "EXCEPTION:1", "APPROVE").status_code == 409
    assert client.get(f"/api/v1/runs/{extraction}/review-decisions").json() == []
    good = post_run(client).json()["run_id"]
    assert _status(client, good) == "WAITING_FOR_REVIEW"
    r = _decide(client, good, "EXTRACTION_FAILURE", "CORRECT", payload={"invoices": []})
    assert r.status_code == 409 and "audit review" in r.json()["error"]["message"]
    assert client.get(f"/api/v1/runs/{good}/review-decisions").json() == []


def test_corrected_amounts_must_be_decimal_strings(api, tmp_path):
    client = api(accounting_entries=[], vendor_master=())
    bad = statement_pdf(tmp_path / "bad.pdf", closing="1.00")
    run_id = post_run(client, bad, invoice_pdf(tmp_path / "i.pdf")).json()["run_id"]
    r = _decide(client, run_id, "EXTRACTION_FAILURE", "CORRECT",
                payload={"invoices": [{"total_amount": 1180.5}]})  # fmt: skip
    assert r.status_code == 409 and "decimal strings" in r.json()["error"]["message"]
    assert client.get(f"/api/v1/runs/{run_id}/review-decisions").json() == []


def test_a_match_decision_needs_a_run_waiting_for_review(api):
    client = _ref_client(api)
    run_id = post_run(client).json()["run_id"]
    _set_status(client, run_id, "RUNNING")
    r = _decide(client, run_id, "MATCH_CANDIDATE:1", "APPROVE")
    assert r.status_code == 409 and "no review is pending" in r.json()["error"]["message"]


def test_a_resaved_copy_of_a_loaded_statement_stops_the_run_with_a_clear_issue(api, tmp_path):
    """Same records from a different document would leave the run with a fragment: stop instead."""
    import pymupdf as fitz

    client = _ref_client(api)
    first = post_run(client).json()["run_id"]
    assert _status(client, first) == "WAITING_FOR_REVIEW"
    doc = fitz.open(STATEMENT_PDF)
    doc.set_metadata({"title": "re-saved copy"})
    resaved = tmp_path / STATEMENT_PDF.name
    doc.save(resaved)
    doc.close()
    second = post_run(client, resaved, force_new=True).json()["run_id"]
    assert _status(client, second) == "FAILED"
    issues = client.get(f"/api/v1/runs/{second}/documents").json()["validation_issues"]
    assert "RECORD_CONFLICT" in [i["code"] for i in issues]
