import pytest

from app.agent import GRAPH, run_agent
from app.config import UNKNOWN_ANSWER
from app.embeddings import embed
from app.mcp_server import build_server


def test_graph_has_the_required_steps():
    names = set(GRAPH.get_graph().nodes)
    assert {"route", "retrieve", "grade", "rewrite", "answer", "refuse"} <= names


def test_direct_question_is_not_rewritten():
    result = run_agent("What are the office hours?", "general")
    assert result["rewrites"] == 0
    assert result["outcome"] == "answered"
    assert "9:30 to 18:00" in result["answer"]


def test_pto_is_rewritten_once_for_hr():
    result = run_agent("What's our PTO?", "hr")
    assert result["rewrites"] == 1
    assert "24 days" in result["answer"]
    assert result["citations"][0]["section"] == "Annual Leave"


def test_rewrite_runs_once_then_refuses():
    result = run_agent("What is the WFH stipend?", "general")
    assert result["rewrites"] == 1
    assert result["outcome"] == "unknown"
    assert result["answer"] == UNKNOWN_ANSWER


def test_embeddings_are_deterministic_unit_vectors():
    first = embed("annual leave accrual")
    second = embed("annual leave accrual")
    assert (first == second).all()
    assert abs(float(first @ first) ** 0.5 - 1.0) < 1e-6


def test_mcp_tools_reject_a_missing_key(monkeypatch):
    monkeypatch.delenv("KNOWLEDGE_API_KEY", raising=False)
    server = build_server()
    tools = {tool.name: tool.fn for tool in server._tool_manager.list_tools()}
    with pytest.raises(PermissionError):
        tools["search_knowledge"]("salary bands")
    with pytest.raises(PermissionError):
        tools["get_document_section"]("hr-salary-bands", "band-structure")
    with pytest.raises(PermissionError):
        tools["list_sources"]()
