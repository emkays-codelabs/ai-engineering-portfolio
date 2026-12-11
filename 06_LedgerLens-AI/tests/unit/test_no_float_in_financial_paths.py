"""T-23: no binary float in domain or schema code (money is Decimal). Only similarity may use it."""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "backend" / "app"
ALLOWED = {ROOT / "domain" / "similarity.py"}


def _violations(path: Path) -> list[str]:
    found: list[str] = []
    tree = ast.parse(path.read_text(encoding="utf-8"))
    # `isinstance(x, float)` is how money code REJECTS floats, so it is allowed.
    allowed = {
        id(n)
        for c in ast.walk(tree)
        if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "isinstance"
        for n in ast.walk(c)
    }
    for node in ast.walk(tree):
        if id(node) in allowed:
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, float):
            found.append(f"{path.name}:{node.lineno} float literal {node.value}")
        elif isinstance(node, ast.Name) and node.id == "float":
            found.append(f"{path.name}:{node.lineno} float type or call")
        elif isinstance(node, ast.Attribute) and node.attr == "float":
            found.append(f"{path.name}:{node.lineno} float attribute")
    return found


def test_no_float_in_domain_and_schemas():
    files = [p for d in ("domain", "schemas") for p in (ROOT / d).rglob("*.py")]
    assert files, "no files scanned"
    bad = [v for p in files if p not in ALLOWED for v in _violations(p)]
    assert bad == []


def test_guard_detects_a_float(tmp_path):
    sample = tmp_path / "x.py"
    sample.write_text("amount = 1.5\nother = float('2')\n", encoding="utf-8")
    assert len(_violations(sample)) == 2
