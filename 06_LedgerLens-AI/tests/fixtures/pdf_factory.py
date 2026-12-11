"""Generates statement and invoice PDFs for tests (clean and malformed). Nothing is committed.

Rows are written one per line, so PyMuPDF and pdfplumber both extract them; the real supplied
PDFs (cell per line in PyMuPDF) are covered by tests that read `material/` directly.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

HEADER = "Txn ID Date Mode Description / Payee Ref Type Amount (INR) Bank Ref"
ROWS = [
    ("TXN-001", "2026-04-02", "NEFT", "ACME OFFICE SYSTEMS", "INV-101", "DR", "118000.00", "N101"),
    ("TXN-002", "2026-04-03", "UPI", "PAPER & PENS CO", "INV-102", "DR", "23600.00", "U202"),
    ("TXN-004", "2026-04-05", "NEFT", "CLIENT RECEIPT - ORBIT", "ORBIT-APR", "CR", "59000.00", "C405"),
    ("TXN-009", "2026-04-15", "BANK CHG", "BANK SERVICE CHARGE", "CHG-APR", "DR", "590.00", "B415"),
]  # fmt: skip
# 500,000 + 59,000 - (118,000 + 23,600 + 590) = 416,810
CLEAN_CLOSING = "416,810.00"


def _write(path: Path, pages: list[list[str]]) -> Path:
    c = canvas.Canvas(str(path), pagesize=A4)
    for lines in pages:
        y = 800
        for line in lines:
            c.setFont("Helvetica", 8)
            c.drawString(30, y, line)
            y -= 14
        c.showPage()
    c.save()
    return path


def statement_pdf(
    path: Path,
    rows: list[tuple[str, ...]] | None = None,
    closing: str = CLEAN_CLOSING,
    extra_lines: list[str] | None = None,
    drop_amount_of: str | None = None,
) -> Path:
    lines = [
        "SYNTHETIC BUSINESS BANK STATEMENT - TRAINING DATA ONLY",
        "Fictional Bank: Example National Bank | Account: XXXX-TRAINING-0042 | "
        "Statement period: 01-Apr-2026 to 30-Apr-2026 | Currency: INR",
        f"Opening balance: INR 500,000.00 Closing balance: INR {closing}",
        HEADER,
    ]
    for row in rows if rows is not None else ROWS:
        cells = list(row)
        if drop_amount_of == row[0]:
            del cells[6]
        lines.append(" ".join(cells))
    lines += extra_lines or []
    return _write(path, [lines])


def invoice_pdf(
    path: Path,
    invoices: list[dict[str, str]] | None = None,
    extra_lines: list[str] | None = None,
) -> Path:
    default = [
        {"seller": "ACME OFFICE SYSTEMS", "number": "INV-101", "date": "2026-04-01",
         "taxable": "100000.00", "cgst": "9000.00", "sgst": "9000.00", "total": "118000.00"},
        {"seller": "PAPER & PENS CO", "number": "INV-102", "date": "2026-04-02",
         "taxable": "20000.00", "cgst": "1800.00", "sgst": "1800.00", "total": "23600.00"},
    ]  # fmt: skip
    pages = []
    for inv in invoices if invoices is not None else default:
        lines = ["TAX INVOICE", f"Seller: {inv['seller']} Seller address: 12 Demo Park, Pune"]
        if inv.get("number"):
            lines.append(f"Invoice number: {inv['number']}")
        lines += [
            f"Invoice date: {inv['date']}",
            "Description Taxable value (INR) CGST (INR) SGST (INR) Total (INR)",
            f"Professional services {inv['taxable']} {inv['cgst']} {inv['sgst']} {inv['total']}",
            "Payment / reconciliation note: PAID?. Authorized signatory: ____",
            *(extra_lines or []),
        ]
        pages.append(lines)
    return _write(path, pages)
