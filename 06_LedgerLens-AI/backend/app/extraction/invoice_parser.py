"""Invoice parser: one invoice per page (docs/LLD.md section 9). Reads fixed labelled fields."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime

from pydantic import ValidationError

from app.domain.money import to_money
from app.extraction.pages import PageText
from app.schemas.findings import ValidationIssue
from app.schemas.records import Invoice, SourceRef

_NUM = r"[\d,]+\.\d{2}"
_SELLER = re.compile(r"Seller: (.+?) Seller address:")
_NUMBER = re.compile(r"Invoice number: ([A-Za-z0-9._/-]{1,40})(?= |$)")
_DATE = re.compile(r"Invoice date: (\d{4}-\d{2}-\d{2})")
_AMOUNTS = re.compile(
    rf"Total \(INR\) (?:.*? )?({_NUM}) ({_NUM}) ({_NUM}) ({_NUM}) (?:Payment|Authorized|$)"
)
_FOUR = re.compile(rf"(?<![\d.,])({_NUM}) ({_NUM}) ({_NUM}) ({_NUM})(?![\d,]|\.\d)")
MAX_VENDOR_CHARS = 120


@dataclass
class ParsedInvoices:
    invoices: list[Invoice]
    vendors: dict[str, str] = field(default_factory=dict)  # invoice_id -> seller (evidence)
    issues: list[ValidationIssue] = field(default_factory=list)


def _m(text: str):
    return to_money(text.replace(",", ""))


def parse_invoices(pages: list[PageText], source_file: str) -> ParsedInvoices:
    out = ParsedInvoices(invoices=[])
    for page in pages:
        flat = page.flat
        where = f"{source_file}:{page.page}"
        seller, number = _SELLER.search(flat), _NUMBER.search(flat)
        date, amounts = _DATE.search(flat), _AMOUNTS.search(flat)
        found = (("seller", seller), ("invoice number", number), ("invoice date", date))
        found += (("amounts", amounts),)
        missing = [name for name, hit in found if not hit]
        if amounts and len(_FOUR.findall(flat[amounts.start() :])) > 1:
            out.issues.append(
                ValidationIssue(
                    code="VALIDATION_FAILED",
                    message=f"page {page.page}: several line items are not supported",
                    record_ref=where,
                )
            )
            continue
        if seller and len(seller.group(1)) > MAX_VENDOR_CHARS:
            out.issues.append(
                ValidationIssue(
                    code="VALIDATION_FAILED",
                    message=f"page {page.page}: seller name is too long",
                    record_ref=where,
                )
            )
            continue
        if missing:
            out.issues.append(
                ValidationIssue(
                    code="EXTRACTION_INCOMPLETE",
                    message=f"page {page.page}: not found: {', '.join(missing)}",
                    record_ref=where,
                )
            )
            continue
        try:
            invoice = Invoice(
                invoice_id=number.group(1),
                vendor_name=seller.group(1).strip(),
                invoice_date=datetime.strptime(date.group(1), "%Y-%m-%d").date(),
                taxable_value=_m(amounts.group(1)),
                cgst=_m(amounts.group(2)),
                sgst=_m(amounts.group(3)),
                total_amount=_m(amounts.group(4)),
                source=SourceRef(
                    source_file=source_file,
                    source_page=page.page,
                    record_key=f"INV:{number.group(1)}",
                ),
            )
        except (ValueError, ValidationError):
            out.issues.append(
                ValidationIssue(
                    code="VALIDATION_FAILED",
                    message=f"page {page.page}: invalid field",
                    record_ref=where,
                )
            )
            continue
        if invoice.invoice_id in out.vendors:
            out.issues.append(
                ValidationIssue(
                    code="DUPLICATE_RECORD_KEY",
                    message=f"{invoice.invoice_id} appears on more than one page",
                    record_ref=where,
                )
            )
            continue
        out.invoices.append(invoice)
        out.vendors[invoice.invoice_id] = invoice.vendor_name
    if not out.invoices:
        out.issues.append(
            ValidationIssue(code="EXTRACTION_INCOMPLETE", message="no invoices were extracted")
        )
    return out
