"""Tiny interrupt/resume graph used only by the T-26 dependency smoke test.

Run as `python smoke_graph.py <dsn> <thread_id> start` to stop at the interrupt, in a separate
process from the test that later resumes the same thread from the PostgreSQL checkpoint.
"""

from __future__ import annotations

import sys
from typing import TypedDict

import psycopg
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

SCHEMA = "langgraph"


class State(TypedDict, total=False):
    decision: str


def review(state: State) -> State:
    return {"decision": interrupt("need human decision")}


def build(saver: PostgresSaver):
    g = StateGraph(State)
    g.add_node("human_review_node", review)
    g.add_edge(START, "human_review_node")
    g.add_edge("human_review_node", END)
    return g.compile(checkpointer=saver)


def connect(dsn: str) -> psycopg.Connection:
    return psycopg.connect(dsn, autocommit=True, options=f"-c search_path={SCHEMA}")


def main(dsn: str, thread_id: str, action: str) -> None:
    cfg = {"configurable": {"thread_id": thread_id}}
    with connect(dsn) as conn:
        saver = PostgresSaver(conn)
        graph = build(saver)
        if action == "start":
            graph.invoke({}, cfg)
        else:
            print(graph.invoke(Command(resume="APPROVE"), cfg)["decision"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
