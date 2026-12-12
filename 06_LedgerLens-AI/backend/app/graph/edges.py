"""Conditional edges: the complete list of docs/LLD.md section 4.2 and no others.

Every router sends a run that carries an `error` to `completion_node` (status FAILED), which is
the terminal-error edge of the canonical graph.
"""

from __future__ import annotations

from app.graph.retry_policy import can_repair
from app.graph.state import RunState

COMPLETION = "completion_node"


def after(next_node: str):
    """Unconditional edge that still honours the terminal-error edge."""

    def route(state: RunState) -> str:
        return COMPLETION if state.get("error") else next_node

    route.__name__ = f"to_{next_node}"
    return route


def route_after_validation(state: RunState, max_repairs: int) -> str:
    if state.get("error"):
        return COMPLETION
    if not state.get("validation_errors"):
        return "database_load_node"
    if can_repair(
        repair_attempts=state.get("repair_attempts", 0),
        max_repairs=max_repairs,
        progress=state.get("progress", True),
        corrected=state.get("corrected", False),
    ):
        return "repair_node"
    return "human_review_node"


def route_after_retry_decision(state: RunState) -> str:
    if state.get("error"):
        return COMPLETION
    return "investigation_node" if state.get("retry") else "tax_analysis_node"


def route_after_audit_review(state: RunState) -> str:
    if state.get("error"):
        return COMPLETION
    return "human_review_node" if state.get("requires_gate") else "report_generation_node"


def route_after_human_review(state: RunState) -> str:
    if state.get("error"):
        return COMPLETION
    return {
        "ABORT": COMPLETION,
        "CORRECT": "validation_node",
        "INVESTIGATE": "investigation_node",
    }.get(state.get("review_outcome") or "", "report_generation_node")
