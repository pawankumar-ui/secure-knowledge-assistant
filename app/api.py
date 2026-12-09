"""HTTP API. POST /ask authenticates the API key before the agent runs."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.audit import log_call, scrub
from app.auth import resolve_team
from app.service import ask, get_document_section, list_source_catalog, search_knowledge

app = FastAPI(
    title="Secure Knowledge Assistant",
    version="1.0.0",
    description="Answers from company documents the caller's team is allowed to read.",
)


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("question is empty")
        return stripped


class Citation(BaseModel):
    document_id: str
    document: str
    section: str
    version: str
    date: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    outcome: str


def _api_key(request: Request) -> str:
    return request.headers.get("x-api-key", "")


def _team_or_401(request: Request, tool: str, query: str) -> str:
    team = resolve_team(_api_key(request))
    if team is None:
        log_call(team="anonymous", tool=tool, query=query, outcome="error")
        raise HTTPException(status_code=401, detail="Invalid API key.")
    return team


class SearchBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1, max_length=2000)


class SectionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: str = Field(min_length=1, max_length=200)
    section: str = Field(min_length=1, max_length=200)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask_endpoint(body: AskRequest, request: Request) -> dict:
    question = scrub(body.question)
    team = resolve_team(_api_key(request))
    if team is None:
        log_call(team="anonymous", tool="ask", query=question, outcome="error")
        raise HTTPException(status_code=401, detail="Invalid API key.")
    try:
        result = ask(question, team)
    except HTTPException:
        raise
    except Exception:
        log_call(team=team, tool="ask", query=question, outcome="error")
        return JSONResponse(status_code=500, content={"detail": "Something went wrong."})
    log_call(team=team, tool="ask", query=question, outcome=result["outcome"])
    return result


@app.post("/tools/search_knowledge")
def search_tool(body: SearchBody, request: Request) -> dict:
    query = scrub(body.query)
    team = _team_or_401(request, "search_knowledge", query)
    return search_knowledge(query, team)


@app.post("/tools/get_document_section")
def section_tool(body: SectionBody, request: Request) -> dict:
    query = scrub(f"{body.document_id} {body.section}")
    team = _team_or_401(request, "get_document_section", query)
    return get_document_section(body.document_id, body.section, team)


@app.post("/tools/list_sources")
def list_tool(request: Request) -> dict:
    team = _team_or_401(request, "list_sources", "")
    return list_source_catalog(team)
