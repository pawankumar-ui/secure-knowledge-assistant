import asyncio
import inspect

from app.mcp_server import build_server


def _schema(tool) -> dict:
    schema = tool.input_schema
    if isinstance(schema, dict):
        return schema
    if hasattr(schema, "model_dump"):
        return schema.model_dump()
    return dict(schema)


def test_mcp_tools_do_not_accept_a_team():
    server = build_server()
    tools = asyncio.run(server.list_tools())
    names = sorted(tool.name for tool in tools)
    assert names == ["get_document_section", "list_sources", "search_knowledge"]
    for tool in tools:
        assert "team" not in _schema(tool).get("properties", {})


def test_registered_tool_signatures_have_no_team_parameter():
    server = build_server()
    tools = {tool.name: tool.fn for tool in server._tool_manager.list_tools()}
    assert "team" not in inspect.signature(tools["search_knowledge"]).parameters
    assert "team" not in inspect.signature(tools["get_document_section"]).parameters
    assert inspect.signature(tools["list_sources"]).parameters == {}
