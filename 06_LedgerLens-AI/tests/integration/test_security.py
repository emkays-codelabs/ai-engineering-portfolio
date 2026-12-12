"""T-36: the security checklist as executable checks (no secrets, loopback only, safe errors)."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.config import Settings

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.integration


def _tracked_text_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    skip = {".png", ".jpg", ".pdf", ".lock", ".ico", ".woff2", ".svg"}
    return [ROOT / f for f in out if Path(f).suffix.lower() not in skip and (ROOT / f).is_file()]


def test_no_secret_looking_values_are_tracked():
    patterns = [
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
        re.compile(r"\bsk-[A-Za-z0-9]{20,}"),
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        re.compile(r"(?i)euri_api_key\s*=\s*(?!replace-with|\s*$|\$\{)[^\s#]{12,}"),
        re.compile(
            r"(?i)postgres(?:ql)?(?:\+psycopg)?://[^:\s/]+:(?!replace-with|\$\{|p@|pw@|u:p@|topsecret@)[^@\s/]{6,}@"
        ),
    ]
    hits = []
    for path in _tracked_text_files():
        if path.name == "test_security.py":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        hits += [f"{path.relative_to(ROOT)}: {p.pattern[:30]}" for p in patterns if p.search(text)]
    assert hits == []


def test_real_env_files_are_ignored_and_untracked():
    for name in (".env", ".env.local", "secrets.json", "x.pem", "x.key"):
        assert subprocess.run(["git", "check-ignore", "-q", name], cwd=ROOT).returncode == 0, name
    tracked = subprocess.run(
        ["git", "ls-files", ".env"], cwd=ROOT, capture_output=True, text=True
    ).stdout.split()
    assert tracked == []


def test_every_published_port_is_bound_to_loopback():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    ports = [p for svc in compose["services"].values() for p in svc.get("ports", [])]
    assert ports, "expected published ports"
    assert all(str(p).startswith("127.0.0.1:") for p in ports), ports


def test_api_defaults_are_loopback_and_have_no_wildcard_cors():
    s = Settings(database_url="postgresql+psycopg://u:p@127.0.0.1:5433/x")
    assert s.api_host == "127.0.0.1"
    assert all(
        o.startswith("http://127.0.0.1") or o.startswith("http://localhost")
        for o in s.api_cors_origins
    )


def test_no_payment_or_money_movement_surface_exists():
    words = re.compile(
        r"(?i)\b(initiate_payment|make_payment|execute_payment|issue_refund|transfer_funds|payout)\b"
    )
    offenders = [
        str(p.relative_to(ROOT))
        for p in (ROOT / "backend").rglob("*.py")
        if words.search(p.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_unexpected_errors_return_a_generic_body_and_no_internals(fresh, url, dsn, tmp_path):
    settings = Settings(database_url=url, data_dir=tmp_path / "d", reports_dir=tmp_path / "r")
    app = create_app(settings, fresh(), dsn)

    @app.get("/boom")
    def boom():  # a route that fails with a message that must never reach the client
        raise RuntimeError("password=hunter2 in /srv/secret/path")

    resp = TestClient(app, raise_server_exceptions=False).get("/boom")
    assert resp.status_code == 500
    assert resp.json() == {"error": {"code": "INTERNAL_ERROR", "message": "unexpected error"}}
    assert "hunter2" not in resp.text and "/srv/" not in resp.text


def test_upload_filenames_cannot_escape_the_upload_folder(fresh, url, dsn, tmp_path):
    from pdf_factory import invoice_pdf, statement_pdf

    settings = Settings(database_url=url, data_dir=tmp_path / "d", reports_dir=tmp_path / "r")
    client = TestClient(create_app(settings, fresh(accounting_entries=(), vendor_master=()), dsn))
    s, i = statement_pdf(tmp_path / "s.pdf"), invoice_pdf(tmp_path / "i.pdf")
    with s.open("rb") as a, i.open("rb") as b:
        r = client.post(
            "/api/v1/runs", data={"period_start": "2026-04-01", "period_end": "2026-04-30"},
            files={"statement": ("..\\..\\evil.pdf", a, "application/pdf"),
                   "invoices": ("../../evil2.pdf", b, "application/pdf")},
        )  # fmt: skip
    assert r.status_code == 202
    stored = [p for p in (tmp_path / "d").rglob("*.pdf")]
    assert stored and all((tmp_path / "d" / "uploads") in p.parents for p in stored)
    assert not (tmp_path / "evil.pdf").exists() and not (tmp_path.parent / "evil.pdf").exists()
