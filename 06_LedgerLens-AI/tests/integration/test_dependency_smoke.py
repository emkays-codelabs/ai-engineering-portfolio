"""T-26: Python 3.12.x dependency smoke test (stack, driver, Alembic, checkpointer, PDF).

Traces to BR-017. Needs the PostgreSQL test database from `docker compose up -d`.
"""

from __future__ import annotations

import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest

pytestmark = pytest.mark.integration

HERE = Path(__file__).parent


def test_python_version_is_3_12() -> None:
    assert sys.version_info[:2] == (3, 12)


def test_core_imports() -> None:
    import alembic  # noqa: F401
    import langchain  # noqa: F401
    import langgraph  # noqa: F401
    import openai  # noqa: F401
    import pandas  # noqa: F401
    import pdfplumber  # noqa: F401
    import pydantic  # noqa: F401
    import pymupdf  # noqa: F401
    import reportlab  # noqa: F401
    import sqlalchemy  # noqa: F401
    import typer  # noqa: F401


def test_decimal_numeric_round_trip(test_dsn: str) -> None:
    value = Decimal("118000.00")
    with psycopg.connect(test_dsn) as conn, conn.cursor() as cur:
        cur.execute("CREATE TEMP TABLE t (amount NUMERIC(18,2))")
        cur.execute("INSERT INTO t VALUES (%s)", (value,))
        cur.execute("SELECT amount FROM t")
        got = cur.fetchone()[0]
    assert isinstance(got, Decimal)
    assert got == value


def test_alembic_operations_on_postgresql(test_dsn: str) -> None:
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import Column, Numeric, create_engine, inspect

    engine = create_engine(test_dsn.replace("postgresql://", "postgresql+psycopg://", 1))
    with engine.begin() as conn:
        ops = Operations(MigrationContext.configure(conn))
        ops.create_table("smoke_alembic", Column("amount", Numeric(18, 2), nullable=False))
        try:
            cols = {c["name"]: c["type"] for c in inspect(conn).get_columns("smoke_alembic")}
            assert cols["amount"].precision == 18
            assert cols["amount"].scale == 2
        finally:
            ops.drop_table("smoke_alembic")
    engine.dispose()


def test_checkpointer_interrupt_and_cross_process_resume(test_dsn: str) -> None:
    from langgraph.checkpoint.postgres import PostgresSaver
    from smoke_graph import SCHEMA, connect

    thread = "t26-smoke-thread"
    with psycopg.connect(test_dsn, autocommit=True) as conn:
        conn.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")
        conn.execute(f"CREATE SCHEMA {SCHEMA}")
    try:
        with connect(test_dsn) as conn:
            PostgresSaver(conn).setup()
        script = str(HERE / "smoke_graph.py")
        first = subprocess.run(
            [sys.executable, script, test_dsn, thread, "start"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert first.returncode == 0, first.stderr
        second = subprocess.run(
            [sys.executable, script, test_dsn, thread, "resume"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert second.returncode == 0, second.stderr
        assert second.stdout.strip() == "APPROVE"
    finally:
        with psycopg.connect(test_dsn, autocommit=True) as conn:
            conn.execute(f"DROP SCHEMA IF EXISTS {SCHEMA} CASCADE")


def test_pdf_text_extraction(tmp_path: Path) -> None:
    import pymupdf
    from reportlab.pdfgen import canvas

    pdf = tmp_path / "smoke.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(72, 720, "INV-101 118000.00")
    c.save()
    with pymupdf.open(pdf) as doc:
        text = "".join(page.get_text() for page in doc.pages())
    assert "INV-101" in text
