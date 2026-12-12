"""CSV report (Pandas). Every cell is text, so money never becomes a float."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.reporting.data import ReportData

_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _safe(value: str) -> str:
    """Neutralise spreadsheet formulas in document-derived text (untrusted input)."""
    return "'" + value if value.startswith(_FORMULA_START) else value


safe_text = _safe
COLUMNS = [
    "exception_id", "exception_type", "severity", "status", "amount_inr", "related_invoice",
    "related_transaction", "source_ids", "sources", "evidence_complete", "decisions", "narrative",
    "narrative_source", "narrative_model", "follow_up",
]  # fmt: skip


def write_csv(data: ReportData, path: Path) -> Path:
    rows = [
        {
            "exception_id": str(f.exception_id),
            "exception_type": f.exception_type,
            "severity": f.severity,
            "status": f.status,
            "amount_inr": f.amount,
            "related_invoice": f.related_invoice,
            "related_transaction": f.related_transaction,
            "source_ids": ";".join(f.source_ids),
            "sources": " | ".join(s.label for s in f.sources),
            "evidence_complete": "yes" if f.evidence_complete else "no",
            "decisions": " | ".join(f.decisions),
            "narrative": f.narrative,
            "narrative_source": f.narrative_source,
            "narrative_model": f.narrative_model,
            "follow_up": f.follow_up,
        }
        for f in data.findings
    ]
    rows = [{k: _safe(v) for k, v in r.items()} for r in rows]
    frame = pd.DataFrame(rows, columns=COLUMNS, dtype=str)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, lineterminator="\n", encoding="utf-8")
    return path
