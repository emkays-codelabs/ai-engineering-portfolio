"""The Typer utility over the same services: review list/submit, report, resume errors."""

from __future__ import annotations

import json
import uuid
from datetime import date

import pytest
from supplied_load import load_supplied_pdfs
from typer.testing import CliRunner

from app import database
from app.agents import auditra
from app.agents.reconex import reconcile
from app.agents.sentrix import analyze
from app.cli import app
from app.config import get_settings
from app.domain.idempotency import sha256_hex
from app.models import AuditException
from app.repositories import runs as run_repo

pytestmark = pytest.mark.integration
runner = CliRunner()


@pytest.fixture
def dsn_for_cli(test_dsn):
    from app.graph.checkpointing import setup_checkpoint_schema

    setup_checkpoint_schema(test_dsn)
    return test_dsn


@pytest.fixture
def cli_env(engine, url, monkeypatch, tmp_path):
    load_supplied_pdfs(engine)
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path / "rep"))
    get_settings.cache_clear()
    with database.session_scope(engine) as s:
        rid = run_repo.create_run(
            s, period_start=date(2026, 4, 1), period_end=date(2026, 4, 30),
            input_fingerprint=sha256_hex(str(uuid.uuid4())), config_hash=sha256_hex("c"),
        ).run_id  # fmt: skip
        reconcile(s, rid)
        analyze(s, rid, date(2026, 4, 1), date(2026, 4, 30))
        auditra.review(s, rid)
    yield rid
    get_settings.cache_clear()


def test_review_list_submit_and_report(cli_env, engine):
    rid = str(cli_env)
    with database.session_scope(engine) as s:  # decisions need a run waiting at the review gate
        run_repo.set_status(s, cli_env, "WAITING_FOR_REVIEW")
    listed = runner.invoke(app, ["review", "list", rid])
    assert listed.exit_code == 0
    items = [json.loads(line) for line in listed.stdout.splitlines() if line.startswith("{")]
    assert len(items) == 7 and all(i["item"].startswith("EXCEPTION:") for i in items)
    target = items[0]["item"]
    ok = runner.invoke(app, ["review", "submit", rid, "--item", target, "--decision", "APPROVE",
                             "--reviewer", "Asha", "--comment", "checked"])  # fmt: skip
    assert ok.exit_code == 0 and "decision recorded" in ok.stdout
    with database.session_scope(engine) as s:
        exc = s.get(AuditException, int(target.split(":")[1]))
        assert exc.status == "RESOLVED"
    bad = runner.invoke(app, ["review", "submit", rid, "--item", target, "--decision", "REJECT",
                              "--reviewer", "Ben"])  # fmt: skip
    assert bad.exit_code == 1 and "not under review" in bad.output
    blank = runner.invoke(app, ["review", "submit", rid, "--item", items[1]["item"],
                                "--decision", "APPROVE", "--reviewer", " "])  # fmt: skip
    assert blank.exit_code == 1
    rep = runner.invoke(app, ["report", rid, "--format", "csv"])
    assert rep.exit_code == 0 and "CSV:" in rep.stdout and "APPROVE" not in rep.stdout
    again = runner.invoke(app, ["report", rid, "--format", "docx"])
    assert again.exit_code == 1


def test_resume_of_a_run_that_is_not_waiting_is_refused(cli_env, engine):
    result = runner.invoke(app, ["resume", str(cli_env)])
    assert result.exit_code == 1 and "only a waiting run" in result.output
    missing = runner.invoke(app, ["resume", str(uuid.uuid4())])
    assert missing.exit_code == 1 and "not found" in missing.output


def test_run_and_status_commands(engine, url, dsn_for_cli, monkeypatch, tmp_path):
    from pdf_factory import invoice_pdf, statement_pdf
    from sqlalchemy import text

    with database.session_scope(engine) as s:  # other tests in this module loaded other data
        names = s.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public'"
                               " AND tablename <> 'alembic_version'")).scalars().all()  # fmt: skip
        s.execute(text("TRUNCATE " + ", ".join(names) + " RESTART IDENTITY CASCADE"))
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path / "rep"))
    get_settings.cache_clear()
    args = ["run", "--statement", str(statement_pdf(tmp_path / "s.pdf")),
            "--invoices", str(invoice_pdf(tmp_path / "i.pdf")),
            "--period-start", "2026-04-01", "--period-end", "2026-04-30"]  # fmt: skip
    first = runner.invoke(app, args)
    assert first.exit_code == 0, first.output
    assert "status: COMPLETED" in first.stdout
    run_id = next(
        line.split(": ")[1] for line in first.stdout.splitlines() if line.startswith("run_id")
    )
    again = runner.invoke(app, args)
    assert "reused" in again.stdout and run_id in again.stdout
    shown = runner.invoke(app, ["status", run_id])
    assert shown.exit_code == 0 and "status: COMPLETED" in shown.stdout
    get_settings.cache_clear()
