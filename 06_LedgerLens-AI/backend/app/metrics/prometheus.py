"""Prometheus text exposition, hand-formatted (no client library). Only numeric, AVAILABLE
metrics are emitted; ids become `ledgerlens_<id>`. Off unless METRICS_PROMETHEUS_ENABLED."""

from __future__ import annotations

import re

from app.metrics.collector import AVAILABLE, MetricsReport


def render(report: MetricsReport) -> str:
    lines: list[str] = []
    for m in report.metrics:
        if m.status != AVAILABLE or m.value is None or m.unit in ("text",):
            continue
        name = "ledgerlens_" + re.sub(r"[^a-z0-9]+", "_", m.id.lower())
        lines.append(f"# HELP {name} {m.name} ({m.unit})")
        lines.append(f"# TYPE {name} gauge")
        lines.append(f"{name} {m.value}")
        for label, v in m.breakdown:
            if re.fullmatch(r"-?\d+(\.\d+)?", v):
                safe = re.sub(r"[^A-Za-z0-9_.\- ]", "", label)
                lines.append(f'{name}{{item="{safe}"}} {v}')
    return "\n".join(lines) + "\n"
