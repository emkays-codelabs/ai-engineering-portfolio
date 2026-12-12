"""PDF report (ReportLab). `invariant=1` fixes metadata so equal data gives equal bytes."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.reporting.data import ReportData

DISCLAIMER = (
    "Findings are candidates for human review. Duplicate-payment candidates are not confirmed "
    "fraud. This report moves no money and changes no ledger data."
)


def write_pdf(data: ReportData, path: Path) -> Path:
    styles = getSampleStyleSheet()
    body = styles["BodyText"]
    story = [
        Paragraph("LedgerLens AI - Audit report", styles["Title"]),
        Paragraph(
            f"Run {escape(data.run_id)}<br/>Period {data.period_start} to {data.period_end}", body
        ),
        Spacer(1, 4 * mm),
        Paragraph(
            "Findings: "
            + (", ".join(f"{n} {k}" for k, n in sorted(data.counts_by_severity.items())) or "none"),
            body,
        ),
        Paragraph(escape(DISCLAIMER), body),
        Spacer(1, 4 * mm),
    ]
    for f in data.findings:
        story.append(
            Paragraph(
                f"#{f.exception_id} {escape(f.exception_type)} - {escape(f.severity)} "
                f"- {escape(f.status)}" + (f" - INR {escape(f.amount)}" if f.amount else ""),
                styles["Heading3"],
            )
        )
        story.append(
            Paragraph(
                escape(f.narrative)
                + (" <i>(validated AI wording)</i>" if f.narrative_source == "LLM" else ""),
                body,
            )
        )
        story.append(
            Paragraph("<b>Evidence:</b> " + escape("; ".join(s.label for s in f.sources)), body)
        )
        if not f.evidence_complete:
            story.append(Paragraph("<b>Evidence incomplete.</b>", body))
        if f.decisions:
            story.append(Paragraph("<b>Decisions:</b> " + escape("; ".join(f.decisions)), body))
        story.append(Paragraph("<b>Follow-up:</b> " + escape(f.follow_up), body))
        story.append(Spacer(1, 3 * mm))
    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(
        str(path), pagesize=A4, title="LedgerLens AI audit report", author="LedgerLens AI",
        invariant=1,
    ).build(story)  # fmt: skip
    return path
