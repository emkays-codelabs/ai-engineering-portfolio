"""XLSX audit workbook (openpyxl), ADR-15: six sheets sharing the PDF's colours and wording.

Money is written as numbers (from `Decimal`, never float) in an INR format. Text that came from
documents is neutralised against spreadsheet formulas. Charts are native Excel charts reading
the data blocks on the dashboard sheet. Unrecorded owners, statuses and dates stay blank or read
"Not assigned" / "Not recorded"; nothing is invented.
"""

from __future__ import annotations

import io
import re
import zipfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

from app.reporting import labels
from app.reporting.csv_report import safe_text
from app.reporting.data import FindingRow, ReportData
from app.repositories.actions import STATUSES

INR = '"INR "#,##0.00'
_THIN = Side(style="thin", color="CBD5E1")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
_HEAD_FILL = PatternFill("solid", fgColor=labels.BLUE)
_PALETTE = ["123B63", "00A88F", "D97706", "7C3AED", "2563EB", "DB2777", "65A30D", "0891B2"]


def _fill(hex6: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex6)


def _num(value: str) -> Decimal | str:
    return Decimal(value) if value else ""


def _text(value: object) -> str:
    return safe_text(str(value))


def _header(ws: Worksheet, row: int, names: list[str], widths: list[int]) -> None:
    for i, (name, width) in enumerate(zip(names, widths, strict=True), start=1):
        c = ws.cell(row=row, column=i, value=name)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = _HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.border = _BORDER
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.row_dimensions[row].height = 30


def _body(ws: Worksheet, first: int, rows: list[list[object]], money_cols: set[int]) -> int:
    """Write rows with wrapped text, borders and light banding; return the last row used."""
    for r, values in enumerate(rows, start=first):
        for c, value in enumerate(values, start=1):
            # Every text cell is document-derived or typed by a person: a leading = + - @ must
            # never become a live formula. Already-neutralised text starts with ' and is left alone.
            cell = ws.cell(
                row=r, column=c, value=safe_text(value) if isinstance(value, str) else value
            )
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = _BORDER
            if c in money_cols and isinstance(value, Decimal):
                cell.number_format = INR
            if (r - first) % 2:
                cell.fill = _fill("F5F8FC")
    return first + len(rows) - 1


def _colour_rules(
    ws: Worksheet, col: str, last: int, first: int, mapping: dict[str, tuple[str, str]]
) -> None:
    rng = f"{col}{first}:{col}{max(last, first)}"
    for key, (fg, bg) in mapping.items():
        ws.conditional_formatting.add(
            rng,
            CellIsRule(
                operator="equal",
                formula=[f'"{key}"'],
                fill=_fill(bg),
                font=Font(color=fg, bold=True),
            ),  # fmt: skip
        )


def _sheet_title(ws: Worksheet, title: str, data: ReportData, width: int) -> None:
    ws["A1"] = title
    ws["A1"].font = Font(size=16, bold=True, color="FFFFFF")
    ws["A2"] = (f"LedgerLens AI | By Saffronyx.in | Run {data.run_id} | "
                f"{data.period_start} to {data.period_end} | {data.classification}")  # fmt: skip
    ws["A2"].font = Font(size=9, color="CFE9E4")
    for r in (1, 2):
        for c in range(1, width + 1):
            ws.cell(row=r, column=c).fill = _fill(labels.NAVY)
    ws.row_dimensions[1].height = 26


def _legend_status(f: FindingRow) -> str:
    return labels.status_label(f.status).upper()


def _dashboard(wb: Workbook, data: ReportData) -> None:
    ws = wb.active
    ws.title = "Executive Dashboard"
    _sheet_title(ws, "LedgerLens AI - Executive Dashboard", data, 14)
    k = data.kpis
    cards = [("Total findings", k.total, "0B1F3A"), ("High", k.by_severity.get("HIGH", 0), "DC2626"),
             ("Medium", k.by_severity.get("MEDIUM", 0), "B45309"), ("Open", k.open, "DC2626"),
             ("Under review", k.by_status.get("UNDER_REVIEW", 0), "B45309"),
             ("Resolved", k.resolved, "15803D"), ("Affected transactions", k.affected_transactions, "123B63"),
             ("Distinct invoices", k.affected_invoices, "123B63")]  # fmt: skip
    for i, (name, n, colour) in enumerate(cards):
        col = 1 + (i % 4) * 2
        row = 4 + (i // 4) * 3
        ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=col + 1)
        ws.merge_cells(start_row=row + 1, start_column=col, end_row=row + 1, end_column=col + 1)
        a, b = (
            ws.cell(row=row, column=col, value=n),
            ws.cell(row=row + 1, column=col, value=name.upper()),
        )
        a.font, a.alignment = Font(size=22, bold=True, color=colour), Alignment(horizontal="center")
        b.font, b.alignment = Font(size=8, color="566579"), Alignment(horizontal="center")
        for rr in (row, row + 1):
            for cc in (col, col + 1):
                ws.cell(row=rr, column=cc).border = _BORDER
                ws.cell(row=rr, column=cc).fill = _fill("FFFFFF")
    for i in range(1, 9):
        ws.column_dimensions[get_column_letter(i)].width = 14
    ex = data.exposure
    r = 11
    ws.cell(row=r, column=1, value="Financial exposure (not added into one total)").font = Font(
        bold=True, size=12, color=labels.NAVY
    )
    _header(ws, r + 1, ["Category", "", "Amount", "Basis", "", "", "Evidence", ""], [14] * 8)
    row = r + 2
    for c in ex.categories if ex else ():
        ws.cell(row=row, column=1, value=c.label)
        ws.cell(row=row, column=3, value=c.amount).number_format = INR
        ws.cell(row=row, column=4, value=c.basis)
        ws.cell(row=row, column=7, value=_text(", ".join(c.invoice_ids + c.transaction_ids) or "-"))
        for cc in (1, 4, 7):
            ws.cell(row=row, column=cc).alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
        ws.merge_cells(start_row=row, start_column=4, end_row=row, end_column=6)
        ws.merge_cells(start_row=row, start_column=7, end_row=row, end_column=8)
        ws.row_dimensions[row].height = 30
        row += 1
    if ex:
        ws.cell(
            row=row,
            column=1,
            value="Sum of finding amounts (a count of reported amounts, not an exposure)",
        )
        ws.cell(row=row, column=3, value=ex.gross_finding_amount).number_format = INR
        ws.cell(row=row + 1, column=1, value="Payment-side exposure")
        ws.cell(row=row + 1, column=3, value=ex.payment_side).number_format = INR
        ws.cell(row=row + 1, column=4, value=ex.payment_side_basis).alignment = Alignment(
            wrap_text=True
        )
        ws.merge_cells(start_row=row + 1, start_column=4, end_row=row + 1, end_column=8)
        ws.row_dimensions[row + 1].height = 42
        row += 2
    ws.cell(
        row=row + 1,
        column=1,
        value="AI Audit Intelligence (AI-generated; not a verified audit conclusion)",
    ).font = Font(bold=True, size=12, color=labels.NAVY)
    ip = data.interpretation
    texts = (
        [ip.overview]
        + [f"{o.title}: {o.text}" for o in ip.observations[:3]]
        + list(ip.priorities[:3])
    )
    r2 = row + 2
    for t in texts:
        cell = ws.cell(row=r2, column=1, value=_text(t))
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        cell.fill = _fill(labels.AI_FILL)
        ws.merge_cells(start_row=r2, start_column=1, end_row=r2, end_column=8)
        ws.row_dimensions[r2].height = max(30, 15 * (len(t) // 95 + 1))
        r2 += 1
    # Chart data blocks (columns Z:AA, clear of the page content); the charts read from here.
    s = data.chart_series()
    blocks = [("Severity", s["severity"]), ("Exception type", s["type"]),
              ("Review status", [(labels.status_label(n), v) for n, v in s["status"]]),
              ("Exposure (INR)", s.get("exposure", []))]  # fmt: skip
    top = 4
    anchors = ["A", "I", "A", "I"]
    placed: list[tuple[str, int, int]] = []
    for name, series in blocks:
        ws.cell(row=top, column=26, value=name).font = Font(bold=True)
        ws.cell(row=top, column=27, value="Value").font = Font(bold=True)
        for j, (label, value) in enumerate(series, start=1):
            ws.cell(row=top + j, column=26, value=_text(label))
            ws.cell(row=top + j, column=27, value=value).number_format = (
                INR if "INR" in name else "0"
            )
        placed.append((name, top, top + len(series)))
        top += len(series) + 3
    ws.column_dimensions["Z"].width = 30
    ws.column_dimensions["AA"].width = 14
    base = r2 + 2
    for i, ((name, first, last), anchor) in enumerate(zip(placed, anchors, strict=True)):
        if last <= first:
            continue
        chart: Any = PieChart() if name == "Severity" else BarChart()
        chart.title = {
            "Severity": "Findings by severity",
            "Exception type": "Findings by exception type",
            "Review status": "Findings by review status",
            "Exposure (INR)": "Financial exposure by category (INR)",
        }[name]
        data_ref = Reference(ws, min_col=27, min_row=first, max_row=last)
        cats = Reference(ws, min_col=26, min_row=first + 1, max_row=last)
        chart.add_data(
            Reference(ws, min_col=27, min_row=first, max_row=last), titles_from_data=True
        )
        chart.set_categories(cats)
        del data_ref
        series = chart.series[0]
        for idx in range(last - first):
            pt = DataPoint(idx=idx)
            if name == "Severity":
                sev = ws.cell(row=first + 1 + idx, column=26).value
                pt.graphicalProperties.solidFill = labels.SEVERITY_COLOR.get(
                    str(sev), ("", _PALETTE[idx % 8])
                )[1]
            else:
                pt.graphicalProperties.solidFill = _PALETTE[idx % len(_PALETTE)]
            series.dPt.append(pt)
        if isinstance(chart, BarChart):
            chart.type = "bar"
            chart.legend = None
            chart.y_axis.numFmt = INR if "INR" in name else "0"
            chart.x_axis.delete = False
            chart.y_axis.delete = False
        chart.height, chart.width = 7.5, 13.5
        ws.add_chart(chart, f"{anchor}{base + (i // 2) * 16}")
    ws.sheet_view.showGridLines = False


def _register(wb: Workbook, data: ReportData) -> None:
    ws = wb.create_sheet("Findings Register")
    names = ["Finding ID", "Exception type", "Finding title", "Severity", "Financial amount",
             "Currency", "Related invoice IDs", "Related transaction IDs", "Review status",
             "Reviewer decision", "Reviewer", "Reviewer comments", "AI interpretation",
             "Recommended remedy", "Pending action", "Action owner", "Action status"]  # fmt: skip
    _header(ws, 1, names, [9, 24, 24, 11, 18, 9, 16, 22, 15, 18, 14, 28, 50, 44, 40, 16, 18])
    rows: list[list[object]] = []
    for f in data.findings:
        last = f.decision_rows[-1] if f.decision_rows else None
        acts = f.actions
        rows.append([
            f.exception_id, f.exception_type, _text(f.title), f.severity, _num(f.amount), "INR",
            f.related_invoice, ", ".join(f.transaction_ids), f.status,
            last.decision if last else "", _text(last.reviewer) if last else "",
            _text(last.comment) if last else "",
            _text(f.narrative + (f" [validated wording by {f.narrative_model}]" if f.narrative_source == "LLM" else "")),
            f.remedy,
            "; ".join(_text(a.description) for a in acts) if acts else f"Recommended (not recorded): {f.remedy}",
            "; ".join(a.owner for a in acts) if acts else labels.NOT_ASSIGNED,
            "; ".join(a.status for a in acts) if acts else "",
        ])  # fmt: skip
    last_row = _body(ws, 2, rows, {5}) if rows else 1
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(names))}{max(last_row, 2)}"
    _colour_rules(ws, "D", last_row, 2, {"HIGH": labels.SEVERITY_COLOR["HIGH"], "MEDIUM": labels.SEVERITY_COLOR["MEDIUM"],
                                          "LOW": labels.SEVERITY_COLOR["LOW"], "CRITICAL": labels.SEVERITY_COLOR["CRITICAL"]})  # fmt: skip
    _colour_rules(ws, "I", last_row, 2, labels.STATUS_COLOR)
    for r in range(2, last_row + 1):
        ws.cell(row=r, column=13).fill = _fill(labels.AI_FILL)
        ws.cell(row=r, column=8).fill = _fill(labels.EVIDENCE_FILL)
        ws.row_dimensions[r].height = 90


def _transactions(wb: Workbook, data: ReportData) -> None:
    ws = wb.create_sheet("Transaction Evidence")
    names = [
        "Transaction ID",
        "Date",
        "Description",
        "Debit (INR)",
        "Credit (INR)",
        "Reference",
        "Matched invoice(s)",
        "Match type",
        "Finding IDs",
        "Source file",
        "Page",
    ]
    _header(ws, 1, names, [14, 12, 40, 16, 16, 16, 18, 22, 14, 30, 7])
    rows = [[t.transaction_id, t.date, _text(t.description), _num(t.debit), _num(t.credit),
             _text(t.reference), ", ".join(t.invoice_ids), ", ".join(t.match_types),
             ", ".join(str(i) for i in t.findings), _text(t.source_file), t.source_page or ""]
            for t in data.transactions]  # fmt: skip
    last = _body(ws, 2, rows, {4, 5}) if rows else 1
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:K{max(last, 2)}"


def _invoices(wb: Workbook, data: ReportData) -> None:
    ws = wb.create_sheet("Invoice Reconciliation")
    names = ["Invoice ID", "Vendor", "Invoice date", "Invoice amount", "Amount paid",
             "Outstanding amount", "Surplus paid", "Payment status", "Related findings",
             "Tax amount", "Accounting tax amount", "Tax variance", "Source file", "Page"]  # fmt: skip
    _header(ws, 1, names, [12, 26, 12, 17, 17, 17, 15, 14, 14, 15, 17, 14, 30, 7])
    rows = [[i.invoice_id, _text(i.vendor), i.invoice_date, _num(i.total), _num(i.paid),
             _num(i.outstanding), _num(i.surplus), i.state,
             ", ".join(str(n) for n in i.findings), _num(i.tax), _num(i.booked_tax),
             _num(i.tax_variance), _text(i.source_file), i.source_page or ""]
            for i in data.invoices]  # fmt: skip
    last = _body(ws, 2, rows, {4, 5, 6, 7, 10, 11, 12}) if rows else 1
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:N{max(last, 2)}"
    amber = ("422006", "FDE68A")
    _colour_rules(ws, "H", last, 2, {"OVERPAID": labels.SEVERITY_COLOR["HIGH"], "PARTIAL": amber,
                                      "UNPAID": amber, "SETTLED": ("FFFFFF", "15803D")})  # fmt: skip


def _interpretation(wb: Workbook, data: ReportData) -> None:
    ws = wb.create_sheet("AI Audit Interpretation")
    ip = data.interpretation
    _sheet_title(ws, "AI Audit Intelligence - what the results tell us", data, 9)
    ws["A3"] = ("AI-generated interpretation of computed facts. It is not a verified audit conclusion "
                "and cannot change any figure." + (f" Overview wording by {ip.overview_model} (validated)."
                                                   if ip.overview_source == "LLM" else ""))  # fmt: skip
    ws["A3"].fill = _fill(labels.AI_FILL)
    ws.merge_cells("A3:I3")
    ws["A3"].alignment = Alignment(wrap_text=True)
    ws.row_dimensions[3].height = 32
    _header(ws, 5, ["Observation", "Kind", "Detail", "Finding IDs", "Transaction IDs",
                    "Invoice IDs", "Amount", "Calculation basis", "Uncertainty"],
            [26, 20, 60, 14, 22, 16, 18, 34, 34])  # fmt: skip
    rows: list[list[object]] = [["Overview", "AI-generated" if ip.overview_source == "LLM" else "Computed",
                                 _text(ip.overview), "", "", "", "", "", ""]]  # fmt: skip
    for o in ip.observations:
        rows.append([_text(o.title), "Observed fact" if o.kind == "FACT" else "AI interpretation",
                     _text(o.text), ", ".join(f"#{i}" for i in o.finding_ids),
                     ", ".join(o.transaction_ids), ", ".join(o.invoice_ids), _num(o.amount),
                     _text(o.basis), _text(o.uncertainty)])  # fmt: skip
    rows += [
        ["Priority", "Recommendation", _text(t), "", "", "", "", "", ""] for t in ip.priorities
    ]
    rows += [["Risk", "Open risk", _text(t), "", "", "", "", "", ""] for t in ip.risks]
    for name, fs in data.management_groups:
        rows.append(["Management action", "Recommendation", _text(f"{name}: " + ", ".join(f"#{f.exception_id}" for f in fs)),
                     ", ".join(f"#{f.exception_id}" for f in fs), "", "", "", "", ""])  # fmt: skip
    last = _body(ws, 6, rows, {7})
    for r in range(6, last + 1):
        if str(ws.cell(row=r, column=2).value) in ("AI interpretation", "AI-generated"):
            for c in range(1, 10):
                ws.cell(row=r, column=c).fill = _fill(labels.AI_FILL)
    ws.freeze_panes = "A6"


def _run_metrics(wb: Workbook, data: ReportData) -> None:
    ws = wb.create_sheet("Run Metrics")
    _sheet_title(ws, "Audit run metrics", data, 3)
    ws["A3"] = (
        "Computed from the stored records of this run. A percentage is a share of rows, not an "
        "accuracy score; Not available means there is no data, never zero."
    )
    ws.merge_cells("A3:C3")
    ws["A3"].alignment = Alignment(wrap_text=True)
    ws.row_dimensions[3].height = 32
    _header(ws, 5, ["Metric", "Value", "How it is worked out"], [38, 18, 80])
    _body(ws, 6, [[_text(n), _text(v), _text(how)] for n, v, how in data.metrics], set())
    ws.freeze_panes = "A6"


def _tracker(wb: Workbook, data: ReportData) -> None:
    ws = wb.create_sheet("Action & Decision Tracker")
    names = ["Finding ID", "Priority", "Required decision", "Recommended remedy",
             "Evidence required", "Responsible role", "Action status", "Reviewer comments",
             "Next step"]  # fmt: skip
    _header(ws, 1, names, [10, 12, 36, 50, 40, 22, 22, 36, 40])
    prio = {"HIGH": "1 - High", "MEDIUM": "2 - Medium", "LOW": "3 - Low"}
    rows: list[list[object]] = []
    for f in sorted(data.findings, key=lambda x: (prio.get(x.severity, "9"), x.exception_id)):
        comment = "; ".join(d.comment for d in f.decision_rows if d.comment)
        if f.actions:
            for a in f.actions:
                rows.append([f.exception_id, prio.get(f.severity, ""), f.decision_needed, f.remedy,
                             _text(a.required_evidence), _text(a.owner_role if a.owner_role != labels.NOT_RECORDED else f.usual_role),
                             a.status, _text(comment), f.follow_up])  # fmt: skip
        else:
            rows.append([f.exception_id, prio.get(f.severity, ""), f.decision_needed, f.remedy,
                         f.evidence_needed, f"{f.usual_role} (suggested)", "", _text(comment), f.follow_up])  # fmt: skip
    last = _body(ws, 2, rows, set()) if rows else 1
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:I{max(last, 2)}"
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUSES) + '"', allow_blank=True,
                        showErrorMessage=False)  # fmt: skip
    ws.add_data_validation(dv)
    dv.add(f"G2:G{max(last, 2) + 200}")
    ws.conditional_formatting.add(
        f"G2:G{max(last, 2) + 200}",
        CellIsRule(
            operator="equal",
            formula=['"COMPLETED"'],
            fill=_fill("15803D"),
            font=Font(color="FFFFFF", bold=True),
        ),
    )
    for st in (
        "NOT_STARTED",
        "IN_PROGRESS",
        "WAITING_FOR_EVIDENCE",
        "AWAITING_APPROVAL",
        "BLOCKED",
    ):
        ws.conditional_formatting.add(
            f"G2:G{max(last, 2) + 200}",
            CellIsRule(
                operator="equal",
                formula=[f'"{st}"'],
                fill=_fill(labels.PENDING_COLOR[1]),
                font=Font(color=labels.PENDING_COLOR[0], bold=True),
            ),  # fmt: skip
        )


def write_xlsx(data: ReportData, path: Path) -> Path:
    wb = Workbook()
    _dashboard(wb, data)
    _register(wb, data)
    _transactions(wb, data)
    _invoices(wb, data)
    _interpretation(wb, data)
    _tracker(wb, data)
    _run_metrics(wb, data)
    wb.properties.creator = "LedgerLens AI"
    wb.properties.title = "LedgerLens AI audit workbook"
    stamp = datetime(data.generated_on.year, data.generated_on.month, data.generated_on.day)
    wb.properties.created = wb.properties.modified = stamp
    buffer = io.BytesIO()
    wb.save(buffer)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Zip entries carry their write time; fixing it makes equal data give equal bytes, so a
    # repeated report is recognised by its content hash like the CSV and the PDF.
    with zipfile.ZipFile(buffer) as src, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
        for item in src.infolist():
            info = zipfile.ZipInfo(item.filename, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            payload = src.read(item.filename)
            if item.filename == "docProps/core.xml":  # openpyxl stamps "modified" at save time
                payload = re.sub(
                    rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)",
                    rb"\g<1>" + stamp.isoformat().encode() + rb"Z\g<2>",
                    payload,
                )
            out.writestr(info, payload)
    return path
