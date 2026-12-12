"""T-35: the whole journey over real HTTP against a real uvicorn process.

`TestClient` runs background tasks inline; this test does not. It proves the threaded execution,
the upload parsing, the decision flow, resume and the downloads exactly as a browser would use them.
"""

from __future__ import annotations

import csv
import io
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from graph_support import reset_db
from supplied_load import INVOICE_PDF, STATEMENT_PDF

from app.graph.checkpointing import setup_checkpoint_schema

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.integration
ORACLE_TYPES = {
    "OVERPAYMENT": 2, "DUPLICATE_PAYMENT_CANDIDATE": 2, "PARTIAL_PAYMENT": 1,
    "UNMATCHED_BANK_DEBIT": 1, "UNPAID_INVOICE": 1, "TAX_MISMATCH": 1,
}  # fmt: skip


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def server(engine, url, dsn, tmp_path):
    reset_db(engine)
    setup_checkpoint_schema(dsn)
    port = _free_port()
    log = tmp_path / "server.log"
    env = {
        **os.environ,
        "DATABASE_URL": url, "DATA_DIR": str(tmp_path / "data"), "REPORTS_DIR": str(tmp_path / "reports"),
        "REFERENCE_FILE": str(ROOT / "backend" / "app" / "seed_data" / "reference.json"),
        "LLM_ENABLED": "false", "LOG_LEVEL": "WARNING",
    }  # fmt: skip
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.api.main:create_app", "--factory",
         "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=ROOT, env=env, stdout=log.open("wb"), stderr=subprocess.STDOUT,
    )  # fmt: skip
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                if httpx.get(f"{base}/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.5)
        else:
            raise AssertionError("server did not start: " + log.read_text(errors="replace")[-2000:])
        yield base
    finally:
        proc.terminate()  # the process this fixture started
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def _wait(client: httpx.Client, run_id: str, until: set[str]) -> dict:
    for _ in range(60):
        run = client.get(f"/api/v1/runs/{run_id}").json()
        if run["status"] in until:
            return run
        time.sleep(0.5)
    raise AssertionError(f"run stuck in {run['status']}")


def test_upload_review_resume_and_download_over_real_http(server):
    with httpx.Client(base_url=server, timeout=30) as c:
        with STATEMENT_PDF.open("rb") as s, INVOICE_PDF.open("rb") as i:
            created = c.post(
                "/api/v1/runs", data={"period_start": "2026-04-01", "period_end": "2026-04-30"},
                files={"statement": (STATEMENT_PDF.name, s, "application/pdf"),
                       "invoices": (INVOICE_PDF.name, i, "application/pdf")},
            )  # fmt: skip
        assert created.status_code == 202
        run_id = created.json()["run_id"]

        run = _wait(c, run_id, {"WAITING_FOR_REVIEW", "COMPLETED", "FAILED"})
        assert run["status"] == "WAITING_FOR_REVIEW"
        assert run["counts"]["transactions"] == 12 and run["counts"]["findings"] == 8

        findings = c.get(f"/api/v1/runs/{run_id}/findings").json()
        got: dict[str, int] = {}
        for f in findings:
            got[f["exception_type"]] = got.get(f["exception_type"], 0) + 1
            assert f["sources"] and f["evidence_complete"]
        assert got == ORACLE_TYPES
        tax = [
            t for t in c.get(f"/api/v1/runs/{run_id}/tax-differences").json() if t["is_mismatch"]
        ]
        assert [(t["invoice_id"], t["difference"]) for t in tax] == [("INV-106", "1000.00")]
        unmatched = next(t for t in c.get(f"/api/v1/runs/{run_id}/transactions").json()
                         if t["transaction_id"] == "TXN-008")  # fmt: skip
        assert unmatched["matches"][0]["match_type"] == "UNMATCHED"

        # a blank reviewer is refused; a real one is recorded
        items = c.get(f"/api/v1/runs/{run_id}/review-items").json()
        assert len(items) == 8
        bad = c.post(f"/api/v1/runs/{run_id}/review-decisions",
                     json={"item": items[0]["item"], "decision": "APPROVE", "reviewer": " "})  # fmt: skip
        assert bad.status_code == 422
        for it in items:
            ok = c.post(f"/api/v1/runs/{run_id}/review-decisions",
                        json={"item": it["item"], "decision": "APPROVE", "reviewer": "E2E Reviewer"})  # fmt: skip
            assert ok.status_code == 201, ok.text

        assert c.post(f"/api/v1/runs/{run_id}/resume").status_code == 202
        done = _wait(c, run_id, {"COMPLETED", "COMPLETED_WITH_OPEN_ITEMS", "FAILED"})
        assert done["status"] == "COMPLETED" and done["counts"]["open_findings"] == 0

        decisions = c.get(f"/api/v1/runs/{run_id}/review-decisions").json()
        assert {d["reviewer"] for d in decisions} == {"E2E Reviewer"} and len(decisions) == 8

        reports = c.get(f"/api/v1/runs/{run_id}/reports").json()
        assert {r["format"] for r in reports} == {"CSV", "PDF"}
        for r in reports:
            body = c.get(r["download_url"])
            assert body.status_code == 200
            if r["format"] == "CSV":
                rows = list(csv.DictReader(io.StringIO(body.text)))
                assert len(rows) == 8 and all(x["source_ids"] for x in rows)
                assert json.dumps(rows)  # parseable
            else:
                assert body.content.startswith(b"%PDF-")
        # the same inputs again reuse the finished run instead of duplicating findings
        with STATEMENT_PDF.open("rb") as s, INVOICE_PDF.open("rb") as i:
            again = c.post(
                "/api/v1/runs", data={"period_start": "2026-04-01", "period_end": "2026-04-30"},
                files={"statement": (STATEMENT_PDF.name, s, "application/pdf"),
                       "invoices": (INVOICE_PDF.name, i, "application/pdf")},
            )  # fmt: skip
        assert again.json()["reused"] is True and again.json()["run_id"] == run_id
