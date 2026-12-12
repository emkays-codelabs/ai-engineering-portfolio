"""PDF audit report (ReportLab), ADR-15. `invariant=1` fixes metadata so equal data gives equal bytes.

Layout: cover and executive summary, exposure, charts, AI Audit Intelligence, findings register,
one card per finding, management decisions, final summary. Colour always comes with a text
label. The report is read-only evidence for human review; it moves no money.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.reporting import charts, labels
from app.reporting.data import FindingRow, ReportData

DISCLAIMER = (
    "Findings are candidates for human review. Duplicate-payment candidates are not confirmed "
    "fraud. This report moves no money and changes no ledger data."
)
HUMAN_REVIEW = (
    "LedgerLens AI is decision support. Every finding needs a human reviewer's judgement; a "
    "RESOLVED status records a review outcome and does not prove that the underlying financial "
    "issue was corrected. LedgerLens AI does not initiate payments or refunds and does not "
    "modify ledger records."
)
_W = 174 * mm
_base = getSampleStyleSheet()["BodyText"]


def _style(name: str, **kw: object) -> ParagraphStyle:
    return ParagraphStyle(name, parent=_base, **kw)


BODY = _style("b", fontSize=9, leading=12.5, textColor=HexColor("#1F2937"))
SMALL = _style("s", fontSize=8, leading=10.5, textColor=HexColor("#566579"))
CELL = _style("c", fontSize=8.5, leading=11)
CELLB = _style("cb", fontSize=8.5, leading=11, fontName="Helvetica-Bold")
H1 = _style("h1", fontSize=15, leading=19, fontName="Helvetica-Bold", textColor=HexColor("#0B1F3A"),
            spaceBefore=4, spaceAfter=6)  # fmt: skip
H2 = _style("h2", fontSize=11, leading=14, fontName="Helvetica-Bold", textColor=HexColor("#123B63"),
            spaceBefore=8, spaceAfter=3)  # fmt: skip
TITLE = _style("t", fontSize=24, leading=28, fontName="Helvetica-Bold", textColor=white)
SUB = _style("sub", fontSize=10, leading=14, textColor=HexColor("#CFE9E4"))


def _p(text: str, style: ParagraphStyle = BODY) -> Paragraph:
    return Paragraph(escape(text), style)


def _badge(text: str, colors: tuple[str, str]) -> Paragraph:
    return Paragraph(
        f'<font color="#{colors[0]}"><b>{escape(text)}</b></font>',
        _style("bd", fontSize=8, leading=10, alignment=1),
    )


def _stat(status: str) -> tuple[str, str]:
    return labels.STATUS_COLOR.get(status, ("1F2937", "D1D5DB"))


def _inr(value: str) -> str:
    return labels.inr(value) or "-"


def _grid(rows: list[list[object]], widths: list[float], header: bool = True) -> Table:
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, HexColor("#E2E8F0")),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]  # fmt: skip
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), HexColor("#123B63"))]
    t.setStyle(TableStyle(style))
    return t


def _head(text: str) -> Paragraph:
    return Paragraph(f'<font color="#FFFFFF"><b>{escape(text)}</b></font>', CELL)


def _kpi_cards(data: ReportData) -> Table:
    k = data.kpis
    cards = [
        ("Total findings", k.total, "0B1F3A"), ("High severity", k.by_severity.get("HIGH", 0), "DC2626"),
        ("Medium severity", k.by_severity.get("MEDIUM", 0), "B45309"),
        ("Open", k.open, "DC2626"), ("Under review", k.by_status.get("UNDER_REVIEW", 0), "B45309"),
        ("Resolved", k.resolved, "15803D"), ("Affected transactions", k.affected_transactions, "123B63"),
        ("Distinct invoices", k.affected_invoices, "123B63"),
    ]  # fmt: skip
    if k.by_severity.get("CRITICAL"):
        cards.insert(1, ("Critical", k.by_severity["CRITICAL"], "7F1D1D"))
    cells = [
        [Paragraph(f'<font size="20" color="#{c}"><b>{n}</b></font><br/><font size="7.5" '
                   f'color="#566579">{escape(t.upper())}</font>', _style("k", leading=22))
         for t, n, c in cards[i : i + 4]]
        for i in range(0, len(cards), 4)
    ]  # fmt: skip
    for row in cells:
        while len(row) < 4:
            row.append("")
    t = Table(cells, colWidths=[_W / 4] * 4, rowHeights=[20 * mm] * len(cells))
    t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, HexColor("#CBD5E1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#CBD5E1")),
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#FFFFFF")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))  # fmt: skip
    return t


def _exposure_block(data: ReportData) -> list[object]:
    ex = data.exposure
    if ex is None:
        return []
    rows: list[list[object]] = [[_head("Exposure category"), _head("Amount"), _head("Basis"),
                                 _head("Evidence")]]  # fmt: skip
    for c in ex.categories:
        ev = ", ".join(c.invoice_ids + c.transaction_ids) or "-"
        rows.append([_p(c.label, CELLB), _p(_inr(f"{c.amount:.2f}"), CELL), _p(c.basis, CELL),
                     _p(ev, CELL)])  # fmt: skip
    t = _grid(rows, [38 * mm, 28 * mm, 66 * mm, 42 * mm])
    out: list[object] = [t, Spacer(1, 2 * mm)]
    out.append(_p(f"Sum of finding amounts: {_inr(f'{ex.gross_finding_amount:.2f}')} - this is a "
                  "count of reported amounts, not an exposure; findings overlap.", SMALL))  # fmt: skip
    for o in ex.overlaps:
        out.append(_p(f"Overlap: finding #{o.covered_finding_id} is covered by finding "
                      f"#{o.covering_finding_id} ({o.invoice_id}; {', '.join(o.transaction_ids)}); "
                      f"{_inr(f'{o.shared_amount:.2f}')} counted once.", SMALL))  # fmt: skip
    out.append(_p(f"Payment-side exposure: {_inr(f'{ex.payment_side:.2f}')} = {ex.payment_side_basis}",
                  _style("ps", fontSize=8.5, leading=11.5, fontName="Helvetica-Bold",
                         textColor=HexColor("#0B1F3A"))))  # fmt: skip
    return out


def _chart_block(title: str, caption: str, drawing: object | None, why: str) -> list[object]:
    items: list[object] = [Paragraph(escape(title), H2)]
    items.append(drawing if drawing is not None else _p(f"Not shown: {why}", SMALL))
    items.append(_p(caption, SMALL))
    return [KeepTogether(items)]


def _charts(data: ReportData) -> list[object]:
    s = data.chart_series()
    out: list[object] = [Paragraph("Graphical analysis", H1)]
    sev_series = [(n, v) for n, v in s["severity"]]
    sev_colors = [labels.SEVERITY_COLOR[n][1] for n, _ in sev_series]
    out += _chart_block(
        "Findings by severity", "Share of findings at each severity assigned by the detection rules.",
        charts.donut(sev_series, sev_colors) if charts.has_signal(sev_series) else None,
        "all findings share one severity.",
    )  # fmt: skip
    out += _chart_block(
        "Findings by exception type", "Number of findings of each type.",
        charts.hbar(s["type"]) if charts.has_signal(s["type"]) else None,
        "only one exception type is present.",
    )  # fmt: skip
    by_type: dict[str, dict[str, int]] = {}
    for f in data.findings:
        by_type.setdefault(f.title, {})
        by_type[f.title][f.status] = by_type[f.title].get(f.status, 0) + 1
    out += _chart_block(
        "Findings by review status", "Each bar is one exception type, split by review status.",
        charts.stacked(sorted(by_type.items())) if len(by_type) >= 2 else None,
        "only one exception type is present.",
    )  # fmt: skip
    out += _chart_block(
        "Financial exposure by category (INR)",
        "Each category is computed from underlying records and is not added to the others; the "
        "duplicate-payment amount overlaps the overpayment surplus.",
        charts.hbar(s.get("exposure", []), money=True) if charts.has_signal(s.get("exposure", [])) else None,
        "fewer than two exposure categories have an amount.",
    )  # fmt: skip
    out += _chart_block(
        "Findings by vendor", "Findings linked to an invoice, grouped by that invoice's vendor.",
        charts.hbar(s["vendor"]) if charts.has_signal(s["vendor"]) else None,
        "fewer than two vendors are involved.",
    )  # fmt: skip
    return out


def _intelligence(data: ReportData) -> list[object]:
    ip = data.interpretation
    ai = labels.AI_FILL
    box = Table([[_p("AI-generated interpretation of computed facts. It is not a verified audit "
                     "conclusion and cannot change any figure." + (
                         f" Overview wording by model {ip.overview_model} (validated)."
                         if ip.overview_source == "LLM" else " Overview is deterministic."),
                     CELL)]], colWidths=[_W])  # fmt: skip
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HexColor("#" + ai)),
                             ("BOX", (0, 0), (-1, -1), 0.6, HexColor("#93C5FD"))]))  # fmt: skip
    out: list[object] = [Paragraph("AI Audit Intelligence - What the Results Tell Us", H1), box,
                         Spacer(1, 2 * mm), _p(ip.overview)]  # fmt: skip
    for o in ip.observations:
        tag = "OBSERVED FACT" if o.kind == "FACT" else "AI INTERPRETATION"
        refs = []
        if o.finding_ids:
            refs.append("Findings " + ", ".join(f"#{i}" for i in o.finding_ids))
        if o.transaction_ids:
            refs.append("Transactions " + ", ".join(o.transaction_ids))
        if o.invoice_ids:
            refs.append("Invoices " + ", ".join(o.invoice_ids))
        lines = [Paragraph(f"<b>{escape(o.title)}</b> <font size=7 color='#123B63'>[{tag}]</font>", BODY),
                 _p(o.text)]  # fmt: skip
        if o.amount:
            lines.append(_p(f"Amount: {_inr(o.amount)}. Basis: {o.basis}.", SMALL))
        elif o.basis:
            lines.append(_p(f"Basis: {o.basis}.", SMALL))
        if refs:
            lines.append(_p("; ".join(refs), SMALL))
        if o.uncertainty:
            lines.append(_p("Uncertainty: " + o.uncertainty, SMALL))
        out.append(KeepTogether([*lines, Spacer(1, 2 * mm)]))
    if ip.priorities:
        out.append(Paragraph("What the finance team should investigate first", H2))
        out += [_p(f"{i}. {t}") for i, t in enumerate(ip.priorities, 1)]
    if ip.risks:
        out.append(Paragraph("Risks that remain unresolved", H2))
        out += [_p("- " + r) for r in ip.risks]
    return out


def _register(data: ReportData) -> list[object]:
    rows: list[list[object]] = [[_head(h) for h in (
        "ID", "Finding type", "Severity", "Amount", "Invoice", "Transactions", "Status", "Reviewer decision")]]  # fmt: skip
    style = []
    for n, f in enumerate(data.findings, start=1):
        colors = labels.SEVERITY_COLOR.get(f.severity, ("1F2937", "D1D5DB"))
        sc = _stat(f.status)
        style += [("BACKGROUND", (2, n), (2, n), HexColor("#" + colors[1])),
                  ("BACKGROUND", (6, n), (6, n), HexColor("#" + sc[1]))]  # fmt: skip
        rows.append([
            _p(f"#{f.exception_id}", CELLB), _p(f.title, CELL), _badge(f.severity, colors),
            _p(_inr(f.amount), CELL), _p(f.related_invoice or "-", CELL),
            _p(", ".join(f.transaction_ids) or "-", CELL),
            _badge(labels.status_label(f.status).upper(), sc),
            _p("; ".join(f.decisions) or "None recorded", CELL),
        ])  # fmt: skip
    t = _grid(rows, [11 * mm, 31 * mm, 17 * mm, 26 * mm, 17 * mm, 22 * mm, 22 * mm, 28 * mm])
    t.setStyle(TableStyle(style))
    return [Paragraph("Detailed findings register", H1), t]


def _kv(rows: list[tuple[str, str]]) -> Table:
    body = [[_p(k, CELLB), _p(v, CELL)] for k, v in rows]
    t = Table(body, colWidths=[38 * mm, 136 * mm], splitByRow=1)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LINEBELOW", (0, 0), (-1, -1), 0.3, HexColor("#E2E8F0")),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))  # fmt: skip
    return t


def _finding_card(f: FindingRow) -> list[object]:
    sev = labels.SEVERITY_COLOR.get(f.severity, ("1F2937", "D1D5DB"))
    st = _stat(f.status)
    head = Table([[
        Paragraph(f'<font color="#FFFFFF"><b>Finding #{f.exception_id} - {escape(f.title)}</b></font>', CELL),
        _badge(f.severity, sev), _badge(labels.status_label(f.status).upper(), st),
        Paragraph(f'<font color="#FFFFFF"><b>{escape(_inr(f.amount) or "No amount")}</b></font>', CELL),
    ]], colWidths=[80 * mm, 20 * mm, 30 * mm, 44 * mm])  # fmt: skip
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), HexColor("#0B1F3A")),
                              ("BACKGROUND", (1, 0), (1, 0), HexColor("#" + sev[1])),
                              ("BACKGROUND", (2, 0), (2, 0), HexColor("#" + st[1])),
                              ("BACKGROUND", (3, 0), (3, 0), HexColor("#123B63")),
                              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                              ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))  # fmt: skip
    evidence = "; ".join(s.label for s in f.sources) or "None recorded"
    ref = [f"Invoice {f.related_invoice}"] if f.related_invoice else []
    if f.transaction_ids:
        ref.append("Transactions " + ", ".join(f.transaction_ids))
    dec = [f"{d.decision} by {d.reviewer} on {d.at}" + (f" - {d.comment}" if d.comment else "")
           for d in f.decision_rows]  # fmt: skip
    ai = f.narrative + (
        f" (validated wording by {f.narrative_model})" if f.narrative_source == "LLM" else ""
    )
    if f.actions:
        pend = [
            (f"Action #{a.action_id}", f"{a.description}. Owner: {a.owner}. Role: {a.owner_role}. "
             f"Evidence required: {a.required_evidence}. Status: {labels.ACTION_LABEL.get(a.status, a.status)}. "
             f"Due: {a.due_date}.") for a in f.actions
        ]  # fmt: skip
    else:
        pend = [("Required action", f.remedy + " (recommendation; no action is recorded)"),
                ("Responsible role", f"{f.usual_role} (suggested). Owner: {labels.NOT_ASSIGNED}"),
                ("Evidence required", f.evidence_needed),
                ("Current action status", labels.NOT_RECORDED)]  # fmt: skip
    pend.append(("Next recommended step", f.follow_up))
    rows = [("B. What happened", f.explanation or f.narrative)]
    if f.impact:
        rows.append(("C. Financial impact", "; ".join(f"{k}: {v}" for k, v in f.impact)))
    rows += [
        ("D. Evidence", f"{'; '.join(ref) or 'No related records'}. Sources: {evidence}."
         + ("" if f.evidence_complete else " Evidence is incomplete.")),
        ("E. AI interpretation", ai),
        ("F. Decision history", ("; ".join(dec) + ". A reviewer decision records a review outcome; "
                                  "it does not by itself correct the financial issue.") if dec
         else "No reviewer decision recorded. Status: " + labels.status_label(f.status) + "."),
        ("G. Recommended remedy", f.remedy + " These are recommendations, not executed actions."),
    ]  # fmt: skip
    rows += [(f"H. {k}" if i == 0 else k, v) for i, (k, v) in enumerate(pend)]
    return [KeepTogether([head, _kv(rows)]), Spacer(1, 4 * mm)]


def _management(data: ReportData) -> list[object]:
    out: list[object] = [Paragraph("Management Decisions Required", H1)]
    for group, rows in data.management_groups:
        pending = group != "No further action recommended"
        ids = ", ".join(f"#{f.exception_id}" for f in rows)
        listed = sum((Decimal(f.amount) for f in rows if f.amount), Decimal("0.00"))
        step = rows[0].follow_up if pending else "Keep the recorded decision on file."
        # Only short facts sit in the table; the id list is a plain paragraph so a group of
        # hundreds of findings can flow across pages instead of overflowing one cell.
        box = Table([[Paragraph(f"<b>{escape(group)}</b> ({len(rows)})", CELL),
                      _p(_inr(f"{listed:.2f}") + " (listed amounts; may overlap)" if listed else "-", CELL),
                      _p(step, CELL)]],
                    colWidths=[50 * mm, 52 * mm, 72 * mm])  # fmt: skip
        box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), HexColor("#FDE68A" if pending else "#E2E8F0")),
            ("BOX", (0, 0), (-1, -1), 0.6, HexColor("#D97706" if pending else "#94A3B8")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))  # fmt: skip
        out += [box, _p("Findings: " + ids, SMALL), Spacer(1, 2 * mm)]
    review = [f for f in data.findings if f.status in ("OPEN", "UNDER_REVIEW")]
    out.append(_p("Findings that still need human review: "
                  + (", ".join(f"#{f.exception_id}" for f in review) or "none") + ".",
                  _style("rv", fontSize=9, leading=12, fontName="Helvetica-Bold",
                         textColor=HexColor("#B45309"))))  # fmt: skip
    return out


def _summary(data: ReportData) -> list[object]:
    ip = data.interpretation
    out: list[object] = [Paragraph("Final audit summary", H1), Paragraph("Key observations", H2)]
    out += [_p("- " + f"{o.title}: {o.text}") for o in ip.observations[:4]]
    high = [f for f in data.findings if f.severity == "HIGH"]
    out += [Paragraph("High-priority risks", H2)]
    out += [_p(f"- #{f.exception_id} {f.title} {_inr(f.amount)}".strip()) for f in high] or [
        _p("- None.")
    ]
    live = [f for f in data.findings if f.status in ("OPEN", "UNDER_REVIEW")]
    out += [Paragraph("Outstanding financial questions and pending decisions", H2)]
    out += [_p(f"- #{f.exception_id}: {f.decision_needed}") for f in live] or [_p("- None open.")]
    out += [Paragraph("Recommended next steps", H2)]
    out += [_p(f"{i}. {t}") for i, t in enumerate(ip.priorities, 1)] or [_p("- None.")]
    out += [Paragraph("Audit limitations", H2)] + [_p("- " + t) for t in data.limitations]
    out += [Spacer(1, 3 * mm), _p(HUMAN_REVIEW, SMALL)]
    return out


def _metrics_block(data: ReportData) -> list[object]:
    rows: list[list[object]] = [
        [_p("Metric", CELLB), _p("Value", CELLB), _p("How it is worked out", CELLB)]
    ]
    rows += [[_p(n), _p(v, CELLB), _p(how, SMALL)] for n, v, how in data.metrics]
    note = (
        "Computed from the stored records of this run. A percentage is a share of rows, not an "
        "accuracy score; Not available means there is no data, never zero."
    )
    return [Paragraph("Audit run metrics", H1), _p(note, SMALL), Spacer(1, 2 * mm),
            _grid(rows, [52 * mm, 28 * mm, 94 * mm])]  # fmt: skip


def _footer(canvas: object, doc: object) -> None:
    c = canvas  # type: ignore[assignment]
    c.saveState()
    c.setFillColor(HexColor("#566579"))
    c.setFont("Helvetica", 7.5)
    c.drawString(
        18 * mm,
        10 * mm,
        "LedgerLens AI  |  By Saffronyx.in  |  Designing Intelligent Systems That Last.",
    )
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")  # type: ignore[attr-defined]
    c.setStrokeColor(HexColor("#00A88F"))
    c.setLineWidth(1.2)
    c.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
    c.restoreState()


def write_pdf(data: ReportData, path: Path) -> Path:
    cover = Table([[Paragraph("LedgerLens AI", TITLE)],
                   [Paragraph("Audit Report - Autonomous Financial Intelligence &amp; Audit", SUB)],
                   [Paragraph("By Saffronyx.in &nbsp;|&nbsp; Designing Intelligent Systems That Last.", SUB)]],
                  colWidths=[_W])  # fmt: skip
    cover.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), HexColor("#0B1F3A")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (0, 0), 14),
                               ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
                               ("LINEBELOW", (0, -1), (-1, -1), 3, HexColor("#00A88F"))]))  # fmt: skip
    meta = _grid([[_p("Reporting period", CELLB), _p(f"{data.period_start} to {data.period_end}", CELL),
                   _p("Audit run ID", CELLB), _p(data.run_id, CELL)],
                  [_p("Report date", CELLB), _p(str(data.generated_on), CELL),
                   _p("Data classification", CELLB), _p(data.classification, CELL)]],
                 [30 * mm, 50 * mm, 30 * mm, 64 * mm], header=False)  # fmt: skip
    story: list[object] = [cover, Spacer(1, 4 * mm), meta, Spacer(1, 4 * mm),
                           Paragraph("Executive summary", H1), _kpi_cards(data), Spacer(1, 4 * mm),
                           Paragraph("Financial exposure", H2)]  # fmt: skip
    story += _exposure_block(data)
    story += [Spacer(1, 3 * mm), _p(data.interpretation.overview), Spacer(1, 2 * mm),
              _p(DISCLAIMER, SMALL), PageBreak()]  # fmt: skip
    story += _charts(data) + [PageBreak()]
    story += _intelligence(data) + [PageBreak()]
    story += _register(data) + [PageBreak()]
    story.append(Paragraph("Individual finding details", H1))
    for f in data.findings:
        story += _finding_card(f)
    story += [PageBreak()] + _management(data) + [Spacer(1, 6 * mm)]
    if data.metrics:
        story += _metrics_block(data) + [Spacer(1, 6 * mm)]
    story += _summary(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(
        str(path), pagesize=A4, title="LedgerLens AI audit report", author="LedgerLens AI",
        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=20 * mm,
        invariant=1,
    ).build(story, onFirstPage=_footer, onLaterPages=_footer)  # fmt: skip
    return path
