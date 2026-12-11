"""Bank statement parser: page text -> typed header and transactions (docs/LLD.md section 9).

Works on flattened page text, so PyMuPDF (cell per line) and pdfplumber (row per line) give the
same records. A row that does not parse is reported, never guessed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from pydantic import ValidationError

from app.domain.money import to_money
from app.extraction.pages import PageText
from app.schemas.enums import Direction
from app.schemas.findings import ValidationIssue
from app.schemas.records import BankTransaction, SourceRef, StatementHeader

_NUM = r"[\d,]+\.\d{2}"
# The rupee sign is printed as a private glyph (extracted as "I", "n" or a replacement
# character); accept any run of non-digits before the number.
# An optional leading "-" or "(" makes the balance negative (overdrawn); it is never dropped.
_BAL = rf"\s*(?P<neg>[-(])?\s*[^\d\s\-()]*\s*(?P<n>{_NUM})"
_OPENING = re.compile(rf"Opening balance:{_BAL}", re.IGNORECASE)
_CLOSING = re.compile(rf"Closing balance:{_BAL}", re.IGNORECASE)
_ACCOUNT = re.compile(r"Account:\s*(\S+)")
_PERIOD = re.compile(r"Statement period:\s*(\d{2}-\w{3}-\d{4})\s+to\s+(\d{2}-\w{3}-\d{4})")
# A reference holds a hyphen or a digit (INV-101, NO-REF, INV101). A blank Ref cell would otherwise
# shift the description into it; such a row is reported, not guessed.
_REF = r"(?=\S*[-\d])\S+"
_ROW = re.compile(
    rf"(?P<id>TXN-\d+) (?P<date>\d{{4}}-\d{{2}}-\d{{2}}) (?P<mode>BANK CHG|[A-Z]+) "
    rf"(?P<desc>(?:(?!TXN-\d+ ).)+?) (?P<ref>{_REF}) (?P<dir>DR|CR) "
    rf"(?P<amt>{_NUM}) (?P<bref>(?!TXN-\d)\S+)"
)
_ID = re.compile(r"TXN-\d+")


@dataclass
class ParsedStatement:
    header: StatementHeader | None
    transactions: list[BankTransaction]
    issues: list[ValidationIssue] = field(default_factory=list)


def _money(text: str) -> Decimal:
    return to_money(text.replace(",", ""))


def _signed(match: re.Match[str]) -> Decimal:
    amount = _money(match["n"])
    return -amount if match["neg"] else amount


def _date(text: str) -> datetime:
    return datetime.strptime(text, "%d-%b-%Y")


def parse_statement(pages: list[PageText], source_file: str) -> ParsedStatement:
    issues: list[ValidationIssue] = []
    header: StatementHeader | None = None
    txns: list[BankTransaction] = []

    first = pages[0].flat if pages else ""
    acct, period = _ACCOUNT.search(first), _PERIOD.search(first)
    opening, closing = _OPENING.search(first), _CLOSING.search(first)
    if acct and period and opening and closing:
        try:
            if _date(period.group(2)) < _date(period.group(1)):
                raise ValueError("period ends before it starts")
            header = StatementHeader(
                account_ref=acct.group(1),
                period_start=_date(period.group(1)).date(),
                period_end=_date(period.group(2)).date(),
                opening_balance=_signed(opening),
                closing_balance=_signed(closing),
                source=SourceRef(
                    source_file=source_file, source_page=1, record_key=f"STMT:{acct.group(1)}"
                ),
            )
        except (ValueError, ValidationError):
            issues.append(
                ValidationIssue(code="EXTRACTION_INCOMPLETE", message="statement header is invalid")
            )
    else:
        missing = [
            n
            for n, m in (
                ("account", acct),
                ("period", period),
                ("opening", opening),
                ("closing", closing),
            )
            if not m
        ]
        issues.append(
            ValidationIssue(
                code="EXTRACTION_INCOMPLETE",
                message=f"statement header fields not found: {', '.join(missing)}",
            )
        )

    for page in pages:
        flat = page.flat
        seen_ids = set(_ID.findall(flat))
        parsed_ids: set[str] = set()
        for m in _ROW.finditer(flat):
            tid = m["id"]
            try:
                txns.append(
                    BankTransaction(
                        transaction_id=tid,
                        transaction_date=datetime.strptime(m["date"], "%Y-%m-%d").date(),
                        mode=m["mode"],
                        description=m["desc"].strip(),
                        invoice_reference=m["ref"],
                        direction=Direction(m["dir"]),
                        amount=_money(m["amt"]),
                        bank_reference=m["bref"],
                        source=SourceRef(
                            source_file=source_file,
                            source_page=page.page,
                            record_key=f"BANK:{tid}:{m['bref']}",
                        ),
                    )
                )
                parsed_ids.add(tid)
            except (ValueError, ValidationError):
                issues.append(
                    ValidationIssue(
                        code="VALIDATION_FAILED",
                        message=f"{tid} has an invalid field",
                        record_ref=tid,
                    )
                )
                parsed_ids.add(tid)
        for tid in sorted(seen_ids - parsed_ids):
            issues.append(
                ValidationIssue(
                    code="EXTRACTION_INCOMPLETE",
                    message=f"{tid} on page {page.page} could not be read completely",
                    record_ref=tid,
                )
            )
    seen: set[str] = set()
    for t in txns:
        if t.source.record_key in seen:
            issues.append(
                ValidationIssue(
                    code="DUPLICATE_RECORD_KEY",
                    message=f"{t.transaction_id} appears more than once with the same key",
                    record_ref=t.transaction_id,
                )
            )
        seen.add(t.source.record_key)
    if not txns:
        issues.append(
            ValidationIssue(code="EXTRACTION_INCOMPLETE", message="no transactions were extracted")
        )
    return ParsedStatement(header, txns, issues)
