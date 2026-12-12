"""Alert rules over collected metrics. Pure: a metric that is NOT_AVAILABLE gives state UNKNOWN,
never OK. Thresholds come from `Settings` and are uncalibrated defaults."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.config import Settings
from app.metrics.collector import AVAILABLE, MetricsReport

OK, FIRING, UNKNOWN = "OK", "FIRING", "UNKNOWN"


@dataclass(frozen=True)
class Alert:
    id: str
    metric_id: str
    severity: str  # LOW | MEDIUM | HIGH
    state: str
    message: str
    threshold: str


def evaluate(report: MetricsReport, s: Settings) -> tuple[Alert, ...]:
    m = report.by_id()

    def num(metric_id: str) -> Decimal | None:
        x = m[metric_id]
        return Decimal(x.value) if x.status == AVAILABLE and x.value is not None else None

    rules = [
        ("A-RUN-SUCCESS", "run.success_rate", "HIGH", "below", s.alert_min_run_success_rate,
         "Run success rate is below the threshold."),
        ("A-OPEN-HIGH", "find.open_high", "HIGH", "above", Decimal(s.alert_max_open_high_findings),
         "Open HIGH-severity findings exceed the threshold."),
        ("A-REVIEW-WAIT", "review.oldest_open_h", "MEDIUM", "above",
         Decimal(s.alert_max_review_wait_hours), "A finding has waited too long for review."),
        ("A-PROVENANCE", "find.provenance", "HIGH", "below", s.alert_min_provenance,
         "Some findings have no evidence source."),
        ("A-LLM-FAILURE", "llm.failure_rate", "LOW", "above", s.alert_max_llm_failure_rate,
         "Model calls are failing more often than the threshold."),
    ]  # fmt: skip
    out: list[Alert] = []
    for aid, mid, sev, direction, thr, msg in rules:
        v = num(mid)
        if v is None:
            state = UNKNOWN
        else:
            state = FIRING if (v < thr if direction == "below" else v > thr) else OK
        out.append(Alert(aid, mid, sev, state, msg, f"{direction} {thr}"))
    return tuple(out)
