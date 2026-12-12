"""The metric catalogue document, the code and the API must list the same metrics."""

from __future__ import annotations

import re
from pathlib import Path

from app.metrics import definitions as defs
from app.metrics.catalogue_doc import render_markdown

DOC = Path(__file__).resolve().parents[2] / "docs" / "METRIC_CATALOGUE.md"


def test_catalogue_document_lists_exactly_the_coded_metrics_and_formulas():
    text = DOC.read_text(encoding="utf-8")
    documented = set(re.findall(r"^\| `([a-z_.]+)` \|", text, flags=re.M))
    assert documented == {d.id for d in defs.CATALOGUE}
    for d in defs.CATALOGUE:
        assert d.formula.replace("|", "\\|") in text, d.id  # the stated formula is the coded one


def test_every_metric_has_an_explanation_users_can_read():
    for d in defs.CATALOGUE:
        assert d.formula and d.source and d.name and d.unit, d.id
        if d.kind in (defs.UNAVAILABLE, defs.PROPOSED):
            assert d.note, f"{d.id} must say why it has no value"


def test_catalogue_document_is_exactly_what_the_code_renders():
    assert DOC.read_text(encoding="utf-8").replace("\r\n", "\n") == render_markdown()
