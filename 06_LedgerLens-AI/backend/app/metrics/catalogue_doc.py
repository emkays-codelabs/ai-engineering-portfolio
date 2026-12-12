"""Render `docs/METRIC_CATALOGUE.md` from the definitions, so the document cannot drift."""

from __future__ import annotations

from pathlib import Path

from app.metrics import definitions as d

TITLES = {
    "workflow": "Workflow", "reconciliation": "Reconciliation",
    "documents": "Documents and validation", "findings": "Findings and review",
    "actions": "Follow-up actions", "exposure": "Exposure", "llm": "AI model use",
    "quality": "Quality and accuracy",
}  # fmt: skip
KINDS = {
    "DB": "Computed from PostgreSQL",
    "PROCESS": "In-process counters (since server start)",
    "UNAVAILABLE": "Not available: needs data the system does not capture",
    "EVAL": "Computed by the evaluation harness on a labelled synthetic set (not real data)",
    "PROPOSED": "Proposed: built in a later part",
}


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def render_markdown() -> str:
    out = [
        "# Metric catalogue", "",
        "Generated from `backend/app/metrics/definitions.py` (ADR-17); regenerate with "
        "`uv run python -m app.metrics.catalogue_doc`. `tests/unit/test_metrics_docs.py` fails "
        "if this file and the code differ. The same text is shown on the Metrics & Observability "
        'page under "What this means".', "",
        "Reading rules: a ratio with a zero denominator, and any metric without data, is reported "
        "as **NOT_AVAILABLE** (a dash in the UI), never as zero. Percentages are shares of stored "
        "rows, not accuracy. Money is a decimal string.", "",
        "Kinds: " + "; ".join(f"**{k}** = {v}" for k, v in KINDS.items()), "",
    ]  # fmt: skip
    for c in d.CATEGORIES:
        out += [f"## {TITLES[c]}", "",
                "| Id | Metric | Kind | Unit | How it is worked out | Source | Note |",
                "|---|---|---|---|---|---|---|"]  # fmt: skip
        out += [
            f"| `{m.id}` | {_cell(m.name)} | {m.kind} | {m.unit} | {_cell(m.formula)} | "
            f"{_cell(m.source)} | {_cell(m.note)} |"
            for m in d.CATALOGUE if m.category == c
        ]  # fmt: skip
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[3] / "docs" / "METRIC_CATALOGUE.md"
    path.write_text(render_markdown(), encoding="utf-8", newline="\n")
    print(f"wrote {path}")
