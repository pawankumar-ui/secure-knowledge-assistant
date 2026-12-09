"""LangGraph agent for company-app questions.

route -> retrieve -> grade -> answer
                      |  \\-> rewrite (once) -> retrieve
                      \\-> refuse ("I don't know.")

The authenticated team is an input to the graph. The question text is not
consulted for permissions.
"""

from __future__ import annotations

import re
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.config import UNKNOWN_ANSWER
from app.retrieve import citation, ranked_hits, render_answer
from app.rewrite import rewrite_query


class AgentState(TypedDict, total=False):
    question: str
    team: str
    query: str
    rewrites: int
    in_scope: bool
    chunks: list[dict]
    relevant_ok: bool
    answer: str
    citations: list[dict]
    outcome: str


def route_node(state: AgentState) -> dict:
    question = state.get("question", "").strip()
    return {
        "query": question,
        "rewrites": 0,
        "in_scope": bool(re.search(r"[a-z0-9]", question, re.IGNORECASE)),
        "chunks": [],
        "relevant_ok": False,
    }


def route_next(state: AgentState) -> Literal["retrieve", "refuse"]:
    if state.get("in_scope"):
        return "retrieve"
    return "refuse"


def _clauses(question: str) -> list[str]:
    parts = [part.strip() for part in re.split(r",?\s+\band\b\s+", question, flags=re.IGNORECASE)]
    parts = [part for part in parts if part]
    if len(parts) == 2 and all(len(part) >= 12 for part in parts):
        return parts
    return []


def retrieve_node(state: AgentState) -> dict:
    """Retrieve the full question, and each half when the question asks two things."""
    query = state.get("query", "")
    team = state.get("team", "")
    queries = [query, *_clauses(query)]
    merged: dict[tuple[str, str], dict] = {}
    for one in queries:
        for hit in ranked_hits(one, team, limit=8):
            if not hit.get("relevant"):
                continue
            key = (hit["document_id"], hit["section"])
            current = merged.get(key)
            if current is None or hit["overlap"] > current["overlap"]:
                merged[key] = hit
    ordered = sorted(
        merged.values(),
        key=lambda hit: (hit["overlap"], hit["rerank"], hit["cosine"]),
        reverse=True,
    )
    public = [{key: value for key, value in hit.items() if key != "team"} for hit in ordered[:3]]
    return {"chunks": public}


def grade_node(state: AgentState) -> dict:
    """Keep a hit only when the section itself clears the relevance check."""
    chunks = state.get("chunks") or []
    if not chunks or not chunks[0].get("relevant") or not str(chunks[0].get("text", "")).strip():
        return {"relevant_ok": False, "chunks": []}
    kept = [chunk for chunk in chunks if chunk.get("relevant") and str(chunk.get("text", "")).strip()]
    return {"relevant_ok": True, "chunks": kept}


def grade_next(state: AgentState) -> Literal["answer", "rewrite", "refuse"]:
    if state.get("relevant_ok"):
        return "answer"
    query = state.get("query", "")
    if int(state.get("rewrites", 0)) == 0 and rewrite_query(query) != query:
        return "rewrite"
    return "refuse"


def rewrite_node(state: AgentState) -> dict:
    return {
        "query": rewrite_query(state.get("query", "")),
        "rewrites": int(state.get("rewrites", 0)) + 1,
    }


def answer_node(state: AgentState) -> dict:
    hits = state["chunks"]
    return {
        "answer": "\n\n".join(render_answer(hit) for hit in hits),
        "citations": [citation(hit) for hit in hits],
        "outcome": "answered",
    }


def refuse_node(state: AgentState) -> dict:
    return {"answer": UNKNOWN_ANSWER, "citations": [], "outcome": "unknown"}


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("route", route_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("grade", grade_node)
    graph.add_node("rewrite", rewrite_node)
    graph.add_node("answer", answer_node)
    graph.add_node("refuse", refuse_node)
    graph.add_edge(START, "route")
    graph.add_conditional_edges("route", route_next, {"retrieve": "retrieve", "refuse": "refuse"})
    graph.add_edge("retrieve", "grade")
    graph.add_conditional_edges(
        "grade",
        grade_next,
        {"answer": "answer", "rewrite": "rewrite", "refuse": "refuse"},
    )
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("answer", END)
    graph.add_edge("refuse", END)
    return graph.compile()


GRAPH = build_graph()


def run_agent(question: str, team: str) -> dict:
    """Answer ``question`` for an already authenticated ``team``."""
    final = GRAPH.invoke({"question": question, "team": team, "rewrites": 0})
    outcome = final.get("outcome") or "unknown"
    if outcome != "answered":
        return {
            "answer": UNKNOWN_ANSWER,
            "citations": [],
            "outcome": "unknown",
            "rewrites": int(final.get("rewrites", 0)),
        }
    return {
        "answer": final.get("answer") or UNKNOWN_ANSWER,
        "citations": final.get("citations") or [],
        "outcome": "answered",
        "rewrites": int(final.get("rewrites", 0)),
    }
