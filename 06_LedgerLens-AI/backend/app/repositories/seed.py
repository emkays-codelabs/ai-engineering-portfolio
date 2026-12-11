"""Load the supplied seed (docs/LLD.md Appendix B) exactly as written; reruns change nothing."""

from __future__ import annotations

import re
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

SEED_SQL = Path(__file__).resolve().parents[1] / "seed_data" / "seed.sql"
_TABLES = ("vendors", "invoices", "bank_statements", "bank_transactions", "accounting_entries")
_STATEMENT_ACCOUNT = "XXXX-TRAINING-0042"


class SeedError(RuntimeError):
    """The database cannot take the seed as written (its ids are hard-coded in Appendix B)."""


def _statements() -> list[str]:
    body = "\n".join(
        line
        for line in SEED_SQL.read_text(encoding="utf-8").splitlines()
        if not line.startswith("--")
    )
    return [s.strip() for s in body.split(";") if s.strip()]


def _check_vendor_ids(session: Session, vendors_sql: str) -> None:
    """Invoices reference vendor ids 1..n by position; refuse to attach them to the wrong vendor."""
    names = re.findall(r"\('([^']*)','[^']*'\)", vendors_sql)
    for vendor_id, name in enumerate(names, start=1):
        found = session.execute(
            text("SELECT vendor_name FROM vendors WHERE vendor_id = :i"), {"i": vendor_id}
        ).scalar_one_or_none()
        if found != name:
            raise SeedError(
                f"vendor id {vendor_id} is {found!r}, the seed needs {name!r}: "
                "load the seed into an empty database"
            )


def load_seed(session: Session) -> dict[str, int]:
    """Insert the supplied values; rows that already exist are skipped, never overwritten.

    The seed hard-codes `vendor_id` 1..7 and `statement_id` 1, so it needs an empty (or already
    seeded) database. It checks that and raises `SeedError` instead of linking rows to the wrong
    vendor or statement.
    """
    for statement in _statements():
        match = re.match(r"INSERT INTO (\w+)", statement)
        table = match.group(1) if match else ""
        if table == "bank_statements":
            exists = session.execute(
                text("SELECT statement_id FROM bank_statements WHERE account_ref = :a"),
                {"a": _STATEMENT_ACCOUNT},
            ).scalar_one_or_none()
            if exists is None:
                session.execute(text(statement))
                exists = session.execute(
                    text("SELECT statement_id FROM bank_statements WHERE account_ref = :a"),
                    {"a": _STATEMENT_ACCOUNT},
                ).scalar_one()
            if exists != 1:
                raise SeedError(
                    f"statement id is {exists}, the seed needs 1: use an empty database"
                )
            continue
        session.execute(text(statement + " ON CONFLICT DO NOTHING"))
        if table == "vendors":
            _check_vendor_ids(session, statement)
    return {t: session.execute(text(f"SELECT count(*) FROM {t}")).scalar_one() for t in _TABLES}
