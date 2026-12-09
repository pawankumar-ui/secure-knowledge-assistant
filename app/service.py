"""Tool and API operations. Callers pass the team they already authenticated."""

from __future__ import annotations

from typing import Any

from app.agent import run_agent
from app.audit import log_call
from app.config import UNKNOWN_ANSWER
from app.retrieve import get_section, list_sources, not_found, relevant_hits


def _public_hit(hit: dict[str, Any]) -> dict[str, Any]:
    return {
        "document_id": hit["document_id"],
        "document": hit["document"],
        "section": hit["section"],
        "date": hit["date"],
        "version": hit["version"],
        "text": hit["text"],
    }


def ask(question: str, team: str) -> dict[str, Any]:
    result = run_agent(question, team)
    return {
        "answer": result["answer"],
        "citations": result["citations"],
        "outcome": result["outcome"],
    }


def ask_for_eval(question: str, team: str) -> dict[str, Any]:
    return run_agent(question, team)


def search_knowledge(query: str, team: str) -> dict[str, Any]:
    hits = relevant_hits(query, team, limit=3)
    outcome = "answered" if hits else "unknown"
    log_call(team=team, tool="search_knowledge", query=query, outcome=outcome)
    return {"results": [_public_hit(hit) for hit in hits]}


def get_document_section(document_id: str, section: str, team: str) -> dict[str, Any]:
    found = get_section(document_id, section, team)
    query = f"{document_id} {section}".strip()
    if found is None:
        log_call(team=team, tool="get_document_section", query=query, outcome="unknown")
        return not_found()
    log_call(team=team, tool="get_document_section", query=query, outcome="section_returned")
    return found


def list_source_catalog(team: str) -> dict[str, Any]:
    sources = list_sources(team)
    log_call(team=team, tool="list_sources", query="", outcome="listed")
    return {"sources": sources}


def unknown_body() -> dict[str, Any]:
    return {"answer": UNKNOWN_ANSWER, "citations": [], "outcome": "unknown"}
