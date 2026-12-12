"""Deterministic quality routing, independent of payer adjudication."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from data_pipeline.claims import sample, validate


class State(TypedDict, total=False):
    row: dict[str, str]
    issues: list[str]
    queue: str


def build_graph():
    graph = StateGraph(State)
    graph.add_node("validate", lambda state: {"issues": validate(state["row"])})
    graph.add_edge(START, "validate")
    graph.add_conditional_edges(
        "validate",
        lambda state: "review" if state["issues"] else "ready",
        ["review", "ready"],
    )
    for queue in ("review", "ready"):
        graph.add_node(queue, lambda state, q=queue: {"queue": q})
        graph.add_edge(queue, END)
    return graph.compile()


router = build_graph()


def route(row):
    result = router.invoke({"row": row})
    return {"queue": result["queue"], "issues": result["issues"]}


if __name__ == "__main__":
    rows = sample()
    for row in (rows[0], rows[-1]):
        print(row["claim_id"], route(row))
