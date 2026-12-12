"""T-24: the full run reproduces the eight expected findings of LLD section 14 (the oracle).

The oracle is the test's expected value only; production code discovers these findings and never
hardcodes the ids. A failing assertion here means the product is wrong, not the oracle.
"""

from __future__ import annotations

import csv
import io
import json
from decimal import Decimal
from pathlib import Path

import pytest
import supplied_data as sd
from graph_support import decide_all, events, go, go_resume
from sqlalchemy import select
from supplied_load import INVOICE_PDF, STATEMENT_PDF

from app.agents.reconex import latest_decisions, positions_for_run
from app.database import session_scope
from app.models import AuditException, ExceptionSource, ReviewDecision
from app.repositories import exceptions as exc_repo
from app.schemas.records import AccountingEntry

pytestmark = pytest.mark.integration
REFERENCE = Path(__file__).resolve().parents[2] / "backend" / "app" / "seed_data" / "reference.json"

# (type, subject, amount, severity, sources)
ORACLE = {
    ("OVERPAYMENT", "INV-101"): ("118000.00", "HIGH", {"TXN-001", "TXN-010", "INV-101"}),
    ("DUPLICATE_PAYMENT_CANDIDATE", "INV-101"): ("118000.00", "MEDIUM", {"TXN-001", "TXN-010"}),
    ("OVERPAYMENT", "INV-102"): ("23600.00", "HIGH", {"TXN-002", "TXN-003", "INV-102"}),
    ("DUPLICATE_PAYMENT_CANDIDATE", "INV-102"): ("23600.00", "HIGH", {"TXN-002", "TXN-003"}),
    ("PARTIAL_PAYMENT", "INV-103"): ("59000.00", "MEDIUM", {"TXN-005", "INV-103"}),
    ("UNMATCHED_BANK_DEBIT", "TXN-008"): ("35400.00", "HIGH", {"TXN-008"}),
    ("UNPAID_INVOICE", "INV-107"): ("29500.00", "MEDIUM", {"INV-107"}),
    ("TAX_MISMATCH", "INV-106"): ("1000.00", "MEDIUM", {"INV-106", "ACC:INV-106:2026-04-20"}),
}


def reference_context(fresh):
    data = json.loads(REFERENCE.read_text(encoding="utf-8"))
    return fresh(
        vendor_master=data["vendor_master"],
        accounting_entries=[AccountingEntry.model_validate(e) for e in data["accounting_entries"]],
    )


def snapshot(engine):
    with session_scope(engine) as s:
        out = {}
        for e in s.execute(select(AuditException)).scalars():
            sources = {
                x.source_id
                for x in s.execute(
                    select(ExceptionSource).where(ExceptionSource.exception_id == e.exception_id)
                ).scalars()
            }
            subject = e.related_invoice_id or e.related_transaction_id
            out[(e.exception_type, subject)] = (f"{e.amount:.2f}", e.severity, sources, e.evidence)
        return out


def test_reference_file_equals_the_supplied_seed_values():
    data = json.loads(REFERENCE.read_text(encoding="utf-8"))
    assert data["vendor_master"] == ["UNKNOWN CONSULTING"]
    assert [AccountingEntry.model_validate(e) for e in data["accounting_entries"]] == sd.ACCOUNTING


def test_t24_the_run_produces_exactly_the_eight_expected_findings(fresh, engine, dsn):
    out = go(reference_context(fresh), dsn)
    found = snapshot(engine)
    assert set(found) == set(ORACLE), sorted(set(found) ^ set(ORACLE))
    for key, (amount, severity, sources) in ORACLE.items():
        got = found[key]
        assert (got[0], got[1], got[2]) == (amount, severity, sources), key
    flags = set(found[("UNMATCHED_BANK_DEBIT", "TXN-008")][3].get("flags", []))
    assert {
        "MISSING_REFERENCE",
        "VENDOR_WITHOUT_INVOICES",
        "AMOUNT_EQUALS_UNRELATED_INVOICE",
    } <= flags
    # expected absences
    subjects = {k[1] for k in found}
    assert not subjects & {"TXN-004", "TXN-006", "TXN-009", "INV-104", "INV-105"}
    assert out.interrupted  # HIGH findings stop at the review gate


def test_t24_matches_and_invoice_positions_equal_the_oracle_tables(fresh, engine, dsn):
    out = go(reference_context(fresh), dsn)
    with session_scope(engine) as s:
        decisions = {d.transaction_id: d for d in latest_decisions(s, out.run_id)}
        positions = {p.invoice_id: p for p in positions_for_run(s, out.run_id)}
    types = {t: d.match_type.value for t, d in decisions.items()}
    assert types == {
        "TXN-001": "EXACT_REF_AMOUNT", "TXN-002": "EXACT_REF_AMOUNT", "TXN-003": "REF_SURPLUS",
        "TXN-004": "NON_INVOICE", "TXN-005": "PARTIAL_REF", "TXN-006": "NON_INVOICE",
        "TXN-007": "EXACT_REF_AMOUNT", "TXN-008": "UNMATCHED", "TXN-009": "NON_INVOICE",
        "TXN-010": "REF_SURPLUS", "TXN-011": "EXACT_REF_AMOUNT", "TXN-012": "EXACT_REF_AMOUNT",
    }  # fmt: skip
    assert decisions["TXN-004"].invoice_id is None and decisions["TXN-008"].invoice_id is None
    d = Decimal
    assert (positions["INV-101"].paid, positions["INV-101"].surplus) == (
        d("236000.00"),
        d("118000.00"),
    )
    assert (positions["INV-102"].paid, positions["INV-102"].surplus) == (
        d("47200.00"),
        d("23600.00"),
    )
    assert (positions["INV-103"].paid, positions["INV-103"].outstanding) == (
        d("59000.00"),
        d("59000.00"),
    )
    assert positions["INV-104"].outstanding == d("0.00") and positions["INV-104"].surplus == d(
        "0.00"
    )
    assert (positions["INV-107"].paid, positions["INV-107"].outstanding) == (
        d("0.00"),
        d("29500.00"),
    )


def test_force_new_rerun_still_has_eight_findings_and_no_duplicate_sources(fresh, engine, dsn):
    ctx = reference_context(fresh)
    go(ctx, dsn)
    before = snapshot(engine)
    again = go(ctx, dsn, force_new=True)
    assert not again.reused
    after = snapshot(engine)
    assert len(after) == 8 and {k: v[:3] for k, v in after.items()} == {
        k: v[:3] for k, v in before.items()
    }
    with session_scope(engine) as s:
        assert len(s.execute(select(ExceptionSource)).scalars().all()) == sum(
            len(v[2]) for v in after.values()
        )


def test_demonstration_ingestion_to_human_reviewed_findings_and_reports(fresh, engine, dsn):
    ctx = reference_context(fresh)
    out = go(ctx, dsn)
    gated = {i["exception_id"] for i in out.pending_items}
    decide_all(engine, out, reviewer="Asha")
    done = go_resume(ctx, dsn, out.run_id)
    assert done.status == "COMPLETED_WITH_OPEN_ITEMS" and not done.interrupted
    from app.models import ReportArtifact

    with session_scope(engine) as s:
        rows = list(s.execute(select(ReviewDecision)).scalars())
        assert {r.exception_id for r in rows} == gated and {r.reviewer for r in rows} == {"Asha"}
        art = next(a for a in s.execute(select(ReportArtifact)).scalars() if a.format == "CSV")
        text = Path(art.file_path).read_text(encoding="utf-8")
        statuses = {e.exception_id: e.status for e in s.execute(select(AuditException)).scalars()}
    report = list(csv.DictReader(io.StringIO(text)))
    assert len(report) == 8 and all(r["source_ids"] for r in report)
    assert {i for i, st in statuses.items() if st == "RESOLVED"} == gated
    assert all(st == "UNDER_REVIEW" for i, st in statuses.items() if i not in gated)
    assert any("APPROVE by Asha" in r["decisions"] for r in report)


def test_malformed_pdf_goes_to_human_review_not_a_crash(fresh, engine, dsn, tmp_path):
    bad = tmp_path / "broken.pdf"
    bad.write_bytes(b"%PDF-1.4\nthis is not a real pdf body\n%%EOF\n")
    out = go(fresh(), dsn, statement=bad, invoices=INVOICE_PDF)
    assert out.interrupted and out.pending_items[0]["item_type"] == "EXTRACTION_FAILURE"
    with session_scope(engine) as s:
        assert s.execute(select(AuditException)).scalars().all() == []  # nothing was loaded


def test_the_supplied_pdfs_are_the_inputs():
    assert STATEMENT_PDF.name == "02_Synthetic_Bank_Statement.pdf"
    assert INVOICE_PDF.name == "03_Synthetic_Vendor_Invoices.pdf"
    assert exc_repo is not None and events is not None
