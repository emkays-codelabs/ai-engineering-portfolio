"""ADR-17 metric arithmetic, alerts and exposition: pure, no database."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.config import Settings
from app.llm.stats import LlmStats
from app.metrics import calculations as calc
from app.metrics import definitions as defs
from app.metrics.alerts import FIRING, OK, UNKNOWN, evaluate
from app.metrics.collector import AVAILABLE, NOT_AVAILABLE, PROPOSED, MetricsReport, _build
from app.metrics.prometheus import render
from app.repositories.metrics import RawFacts

T0 = datetime(2026, 12, 12, 9, 0, tzinfo=UTC)


def facts(**kw) -> RawFacts:
    return RawFacts(now=T0, **kw)


def test_zero_denominator_is_not_available_never_zero():
    c = calc.ratio(0, 0)
    assert c.value is None and c.denominator == "0"
    assert calc.reconciliation(facts())["recon.retry_rate"].value is None
    assert calc.findings(facts())["find.provenance"].value is None
    assert calc.workflow(facts())["run.success_rate"].value is None


def test_success_rate_excludes_runs_still_in_progress():
    f = facts(
        run_status={"COMPLETED": 2, "COMPLETED_WITH_OPEN_ITEMS": 1, "FAILED": 1, "RUNNING": 5}
    )
    c = calc.workflow(f)["run.success_rate"]
    assert (c.numerator, c.denominator, c.value) == ("3", "4", "0.7500")
    assert calc.workflow(f)["run.total"].value == "9"


def test_node_duration_skips_the_human_wait_and_first_event():
    ev = [
        ("r", "intake_node", "SUCCEEDED", T0),
        ("r", "extraction_node", "SUCCEEDED", T0 + timedelta(seconds=4)),
        ("r", "human_review_node", "INTERRUPTED", T0 + timedelta(seconds=6)),
        ("r", "human_review_node", "RESUMED", T0 + timedelta(hours=5)),  # human wait: skipped
        ("r", "audit_node", "SUCCEEDED", T0 + timedelta(hours=5, seconds=2)),
    ]
    d = calc.node_durations(ev)
    assert d["extraction_node"] == [4.0] and "intake_node" not in d
    assert d["audit_node"] == [2.0]
    # a later run does not inherit the previous run's last event
    ev.append(("r2", "intake_node", "SUCCEEDED", T0 + timedelta(days=1)))
    assert "intake_node" not in calc.node_durations(ev)


def test_retry_rate_counts_runs_not_attempts():
    c = calc.reconciliation(facts(recon_attempts={"a": 1, "b": 3, "c": 2}))["recon.retry_rate"]
    assert (c.numerator, c.denominator, c.value) == ("2", "3", "0.6667")


def test_match_share_uses_counted_types_only():
    f = facts(
        match_types={"EXACT_REF_AMOUNT": 6, "PARTIAL_REF": 1, "UNMATCHED": 1, "NON_INVOICE": 2}
    )
    c = calc.reconciliation(f)["match.auto_rate"]
    assert (c.numerator, c.denominator) == ("7", "10")
    mix = calc.reconciliation(f)["match.mix"]
    assert mix.value == "10" and mix.breakdown[0] == ("EXACT_REF_AMOUNT", "6")


def test_action_completion_excludes_cancelled_and_not_applicable():
    f = facts(
        actions_by_status={"COMPLETED": 1, "IN_PROGRESS": 1, "CANCELLED": 5, "NOT_APPLICABLE": 2}
    )
    c = calc.actions(f)["action.completion_rate"]
    assert (c.numerator, c.denominator, c.value) == ("1", "2", "0.5000")


def test_llm_counters_never_invent_tokens_or_count_refusals():
    s = LlmStats()
    s.record("explain", "CAPABILITY_NOT_VERIFIED", 1)
    s.record("explain", "ok", 100)
    s.record("explain", "LLM_RESPONSE_INVALID", 300)
    out = calc.llm(s.snapshot())
    assert out["llm.calls"].value == "2" and "1 refused" in out["llm.calls"].note
    assert out["llm.failure_rate"].value == "0.5000"
    assert out["llm.latency_avg_ms"].value == "200.0"
    assert out["llm.tokens"].value is None  # the gateway never reported usage
    s.record(
        "explain", "ok", 10, usage=type("U", (), {"prompt_tokens": 5, "completion_tokens": 2})()
    )
    assert calc.llm(s.snapshot())["llm.tokens"].value == "7"
    assert calc.llm(LlmStats().snapshot())["llm.latency_avg_ms"].value is None


def test_catalogue_status_rules():
    d = defs.BY_ID
    assert _build(d["llm.cost"], calc.count(5), None).status == NOT_AVAILABLE  # never computed
    assert (
        _build(d["qual.vendor_similarity"], None, None).status == NOT_AVAILABLE
    )  # EVAL needs a result
    planned = defs.Definition(
        "x.y", "Planned", defs.QUALITY, defs.PROPOSED, "ratio", "f", "s", "later"
    )
    assert _build(planned, None, None).status == PROPOSED
    assert _build(d["run.total"], None, "collection failed").status == NOT_AVAILABLE
    assert _build(d["run.total"], calc.count(0), None).status == AVAILABLE  # a real zero stays zero
    assert {x.category for x in defs.CATALOGUE} <= set(defs.CATEGORIES)


def report(**values: str | None) -> MetricsReport:
    ms = []
    for dfn in defs.CATALOGUE:
        v = values.get(dfn.id)
        ms.append(_build(dfn, calc.Calc(v) if v is not None else None, None))
    return MetricsReport(T0, "all runs", tuple(ms))


def test_alerts_unknown_when_metric_missing_and_firing_past_threshold():
    s = Settings(database_url="postgresql://u:p@127.0.0.1:5433/x")
    unknown = {a.id: a.state for a in evaluate(report(), s)}
    assert set(unknown.values()) == {UNKNOWN}  # no data is never reported as healthy
    r = report(**{"run.success_rate": "0.5000", "find.open_high": "0", "find.provenance": "1.0000",
                  "review.oldest_open_h": "100.0", "llm.failure_rate": "0.0000"})  # fmt: skip
    got = {a.id: a.state for a in evaluate(r, s)}
    assert got["A-RUN-SUCCESS"] == FIRING and got["A-OPEN-HIGH"] == OK
    assert (
        got["A-REVIEW-WAIT"] == FIRING and got["A-PROVENANCE"] == OK and got["A-LLM-FAILURE"] == OK
    )


def test_prometheus_emits_only_available_numeric_metrics():
    r = report(**{"run.total": "3", "llm.cost": "9"})
    text = render(r)
    assert "ledgerlens_run_total 3" in text and "TYPE ledgerlens_run_total gauge" in text
    assert "llm_cost" not in text  # unavailable by definition
    assert "ledgerlens_run_success_rate" not in text  # no value
    assert Decimal("3") == Decimal("3.0")
