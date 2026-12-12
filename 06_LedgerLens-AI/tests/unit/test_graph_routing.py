"""Routing and bound rules as pure functions (no database): LLD 4.2 and 5."""

from __future__ import annotations

import pytest

from app.graph import edges
from app.graph.nodes import GraphContext, _belongs_to_gate, _consume_decisions
from app.graph.retry_policy import can_repair, extraction_strategy, has_progress, retry_verdict


def test_validation_routes():
    ok = {"validation_errors": 0}
    assert edges.route_after_validation(ok, 2) == "database_load_node"
    bad = {"validation_errors": 2, "repair_attempts": 0, "progress": True}
    assert edges.route_after_validation(bad, 2) == "repair_node"
    assert edges.route_after_validation({**bad, "progress": False}, 2) == "human_review_node"
    assert edges.route_after_validation({**bad, "repair_attempts": 1}, 2) == "human_review_node"
    assert edges.route_after_validation({**bad, "corrected": True}, 2) == "human_review_node"
    assert edges.route_after_validation({**bad, "error": {"code": "X"}}, 2) == "completion_node"


def test_repair_needs_an_untried_strategy_even_with_budget():
    assert can_repair(repair_attempts=0, max_repairs=5, progress=True, corrected=False)
    assert not can_repair(repair_attempts=1, max_repairs=5, progress=True, corrected=False)
    assert not can_repair(repair_attempts=0, max_repairs=0, progress=True, corrected=False)
    assert [extraction_strategy(n) for n in (0, 1, 7)] == ["pymupdf", "pdfplumber", "pdfplumber"]


def test_progress_is_a_changed_signature():
    assert has_progress([["A", "x"]], None)
    assert has_progress([["A", "x"]], [["B", "x"]])
    assert not has_progress([["A", "x"]], [["A", "x"]])


def test_retry_routes_and_verdicts():
    assert edges.route_after_retry_decision({"retry": True}) == "investigation_node"
    assert edges.route_after_retry_decision({"retry": False}) == "tax_analysis_node"
    assert (
        edges.route_after_retry_decision({"retry": True, "error": {"code": "X"}})
        == "completion_node"
    )
    v = retry_verdict(attempt_no=1, unresolved_count=2, max_retries=2, current_hash="h",
                      previous_hash="h")  # fmt: skip
    assert (v.retry, v.outcome) == (False, "NO_PROGRESS")
    v = retry_verdict(attempt_no=2, unresolved_count=2, max_retries=2, current_hash="b",
                      previous_hash="a")  # fmt: skip
    assert (v.retry, v.outcome) == (False, "EXHAUSTED")


def test_audit_and_human_routes():
    assert edges.route_after_audit_review({"requires_gate": True}) == "human_review_node"
    assert edges.route_after_audit_review({"requires_gate": False}) == "report_generation_node"
    for outcome, target in [
        ("ABORT", "completion_node"), ("CORRECT", "validation_node"),
        ("INVESTIGATE", "investigation_node"), ("REPORT", "report_generation_node"),
    ]:  # fmt: skip
        assert edges.route_after_human_review({"review_outcome": outcome}) == target


class D:
    def __init__(self, decision, item_type="EXCEPTION", payload=None):
        self.decision, self.review_item_type, self.payload = decision, item_type, payload


def test_decisions_count_only_at_their_own_gate():
    assert _belongs_to_gate(False, D("APPROVE"))
    assert not _belongs_to_gate(False, D("CORRECT", "EXTRACTION_FAILURE"))
    assert _belongs_to_gate(True, D("CORRECT", "EXTRACTION_FAILURE"))
    assert not _belongs_to_gate(True, D("APPROVE"))
    assert _belongs_to_gate(True, D("ABORT")) and _belongs_to_gate(False, D("ABORT"))


def test_reviewer_investigation_needs_unused_parameters_and_allowance():
    ctx = GraphContext(engine=None)  # type: ignore[arg-type]
    more = [D("REQUEST_MORE_EVIDENCE")]
    assert (
        _consume_decisions({"reconciliation_attempts": 1}, more, ctx)["review_outcome"]
        == "INVESTIGATE"
    )
    # the widest parameter set was already used: a further pass would repeat it
    assert (
        _consume_decisions({"reconciliation_attempts": 2}, more, ctx)["review_outcome"] == "REPORT"
    )
    spent = {"reconciliation_attempts": 1, "reviewer_investigations": 1}
    assert _consume_decisions(spent, more, ctx)["review_outcome"] == "REPORT"
    assert _consume_decisions({}, [D("ABORT"), *more], ctx)["review_outcome"] == "ABORT"


@pytest.mark.parametrize("fn", [edges.route_after_audit_review, edges.route_after_human_review])
def test_error_always_goes_to_completion(fn):
    assert (
        fn({"error": {"code": "X"}, "requires_gate": True, "review_outcome": "CORRECT"})
        == "completion_node"
    )
