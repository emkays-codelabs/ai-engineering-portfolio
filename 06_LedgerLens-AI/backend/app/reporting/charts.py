"""ReportLab drawings for the PDF. Display only: sizes come from the report's own figures, and
no chart is produced when its data would mislead (fewer than two distinct values).

Bars are drawn as plain rectangles scaled with `Decimal`, so no float ever touches an amount.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib.colors import HexColor

from app.reporting import labels

INK, MUTED = HexColor("#0B1F3A"), HexColor("#566579")
PALETTE = ["123B63", "00A88F", "D97706", "7C3AED", "2563EB", "DB2777", "65A30D", "0891B2"]
_LABEL_W, _ROW_H = 190, 22


def has_signal(series: Sequence[tuple[str, int | Decimal]]) -> bool:
    """A chart needs at least two categories to say anything."""
    return len(series) >= 2


def _scale(value: int | Decimal, top: int | Decimal, span: int) -> int:
    return 0 if not top else int(Decimal(span) * Decimal(value) / Decimal(top))


def hbar(
    series: Sequence[tuple[str, int | Decimal]], *, width: int = 480, money: bool = False,
    colors: Sequence[str] | None = None,
) -> Drawing:  # fmt: skip
    rows = list(series)
    height = len(rows) * _ROW_H + 8
    d = Drawing(width, height)
    top = max((v for _, v in rows), default=0)
    span = width - _LABEL_W - 80
    for i, (name, value) in enumerate(rows):
        y = height - (i + 1) * _ROW_H
        color = HexColor("#" + (colors[i] if colors else PALETTE[i % len(PALETTE)]))
        d.add(String(0, y + 6, name[:42], fontName="Helvetica", fontSize=8, fillColor=INK))
        d.add(Rect(_LABEL_W, y + 2, max(_scale(value, top, span), 2), 14, fillColor=color,
                   strokeColor=None))  # fmt: skip
        text = labels.inr(f"{value:.2f}") if money else str(value)
        d.add(String(_LABEL_W + max(_scale(value, top, span), 2) + 5, y + 6, text,
                     fontName="Helvetica-Bold", fontSize=8.5, fillColor=INK))  # fmt: skip
    return d


def donut(series: Sequence[tuple[str, int]], colors: Sequence[str], width: int = 480) -> Drawing:
    rows = [(n, v) for n, v in series if v]
    d = Drawing(width, 130)
    pie = Pie()
    pie.x, pie.y, pie.width, pie.height = 10, 10, 110, 110
    pie.data = [v for _, v in rows]
    pie.labels = None
    pie.innerRadiusFraction = 0.58
    pie.slices.strokeColor = HexColor("#FFFFFF")
    pie.slices.strokeWidth = 1.5
    for i, c in enumerate(colors[: len(rows)]):
        pie.slices[i].fillColor = HexColor("#" + c)
    d.add(pie)
    total = sum(v for _, v in rows)
    d.add(String(65, 62, str(total), textAnchor="middle", fontName="Helvetica-Bold",
                 fontSize=16, fillColor=INK))  # fmt: skip
    d.add(String(65, 50, "findings", textAnchor="middle", fontName="Helvetica", fontSize=7,
                 fillColor=MUTED))  # fmt: skip
    for i, (name, value) in enumerate(rows):
        y = 100 - i * 20
        d.add(Rect(150, y, 10, 10, fillColor=HexColor("#" + colors[i]), strokeColor=None))
        d.add(String(168, y + 1, f"{name}: {value}", fontName="Helvetica", fontSize=9,
                     fillColor=INK))  # fmt: skip
    return d


def stacked(
    rows: Sequence[tuple[str, dict[str, int]]], *, width: int = 480
) -> Drawing:  # fmt: skip
    """One bar per finding type, split by review status (colour plus a legend)."""
    legend = [s for s in labels.STATUS_LABEL if any(r[1].get(s) for r in rows)]
    height = len(rows) * _ROW_H + 40
    d = Drawing(width, height)
    top = max((sum(r[1].values()) for r in rows), default=0)
    span = width - _LABEL_W - 40
    for i, (name, parts) in enumerate(rows):
        y = height - 34 - (i + 1) * _ROW_H + 4
        d.add(String(0, y + 4, name[:42], fontName="Helvetica", fontSize=8, fillColor=INK))
        x = _LABEL_W
        for s in legend:
            n = parts.get(s, 0)
            if not n:
                continue
            w = max(_scale(n, top, span), 3)
            text_colour = labels.STATUS_COLOR[s][0]
            d.add(Rect(x, y, w, 14, fillColor=HexColor("#" + labels.STATUS_COLOR[s][1]),
                       strokeColor=HexColor("#FFFFFF")))  # fmt: skip
            d.add(String(x + w / 2, y + 4, str(n), textAnchor="middle", fontName="Helvetica-Bold",
                         fontSize=8, fillColor=HexColor("#" + text_colour)))  # fmt: skip
            x += w
    lx = _LABEL_W
    for s in legend:
        d.add(Rect(lx, height - 12, 9, 9, fillColor=HexColor("#" + labels.STATUS_COLOR[s][1]),
                   strokeColor=None))  # fmt: skip
        d.add(String(lx + 13, height - 11, labels.status_label(s), fontName="Helvetica",
                     fontSize=8, fillColor=INK))  # fmt: skip
        lx += 80
    return d
