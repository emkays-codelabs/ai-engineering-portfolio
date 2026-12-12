"""Compile the canonical graph (docs/LLD.md section 4): 14 nodes, the listed edges, no others."""

from __future__ import annotations

from functools import partial

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph

from app.graph import edges
from app.graph.nodes import GraphContext, build_nodes
from app.graph.state import RunState

CANONICAL_NODES = (
    "intake_node", "extraction_node", "validation_node", "repair_node", "database_load_node",
    "reconciliation_node", "retry_decision_node", "investigation_node", "tax_analysis_node",
    "anomaly_analysis_node", "audit_review_node", "human_review_node", "report_generation_node",
    "completion_node",
)  # fmt: skip

# Every edge that may exist, including the terminal-error edge from each node to completion_node.
CANONICAL_EDGES = frozenset(
    {
        ("__start__", "intake_node"),
        ("intake_node", "extraction_node"),
        ("extraction_node", "validation_node"),
        ("validation_node", "database_load_node"),
        ("validation_node", "repair_node"),
        ("validation_node", "human_review_node"),
        ("repair_node", "extraction_node"),
        ("database_load_node", "reconciliation_node"),
        ("reconciliation_node", "retry_decision_node"),
        ("retry_decision_node", "investigation_node"),
        ("retry_decision_node", "tax_analysis_node"),
        ("investigation_node", "reconciliation_node"),
        ("tax_analysis_node", "anomaly_analysis_node"),
        ("anomaly_analysis_node", "audit_review_node"),
        ("audit_review_node", "human_review_node"),
        ("audit_review_node", "report_generation_node"),
        ("human_review_node", "report_generation_node"),
        ("human_review_node", "validation_node"),
        ("human_review_node", "investigation_node"),
        ("human_review_node", "completion_node"),
        ("report_generation_node", "completion_node"),
        ("completion_node", "__end__"),
    }
    | {(n, "completion_node") for n in CANONICAL_NODES if n != "completion_node"}
)


def build_graph(ctx: GraphContext, checkpointer: PostgresSaver):
    nodes = build_nodes(ctx)
    g = StateGraph(RunState)
    for name in CANONICAL_NODES:
        g.add_node(name, nodes[name])
    g.add_edge(START, "intake_node")

    def link(src: str, dst: str) -> None:
        g.add_conditional_edges(src, edges.after(dst), [dst, edges.COMPLETION])

    link("intake_node", "extraction_node")
    link("extraction_node", "validation_node")
    link("repair_node", "extraction_node")
    link("database_load_node", "reconciliation_node")
    link("reconciliation_node", "retry_decision_node")
    link("investigation_node", "reconciliation_node")
    link("tax_analysis_node", "anomaly_analysis_node")
    link("anomaly_analysis_node", "audit_review_node")
    link("report_generation_node", "completion_node")
    g.add_conditional_edges(
        "validation_node",
        partial(edges.route_after_validation, max_repairs=ctx.max_extraction_repairs),
        ["database_load_node", "repair_node", "human_review_node", edges.COMPLETION],
    )
    g.add_conditional_edges(
        "retry_decision_node",
        edges.route_after_retry_decision,
        ["investigation_node", "tax_analysis_node", edges.COMPLETION],
    )
    g.add_conditional_edges(
        "audit_review_node",
        edges.route_after_audit_review,
        ["human_review_node", "report_generation_node", edges.COMPLETION],
    )
    g.add_conditional_edges(
        "human_review_node",
        edges.route_after_human_review,
        ["report_generation_node", "validation_node", "investigation_node", edges.COMPLETION],
    )
    g.add_edge("completion_node", END)
    return g.compile(checkpointer=checkpointer)
