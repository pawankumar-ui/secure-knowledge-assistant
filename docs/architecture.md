# Architecture

The assistant answers from company documents. Permissions are applied in Python before any section is scored or returned. A question that names another team does not change the caller.

## System

```mermaid
flowchart TD
  apps[Company apps] --> ask["POST /ask"]
  claude[Claude] --> mcp[MCP tools]
  ask --> auth[API key resolves to a team]
  mcp --> auth2[Process API key resolves to a team]
  auth --> agent[LangGraph agent]
  auth2 --> tools[search_knowledge, get_document_section, list_sources]
  agent --> retrieve[Shared retrieval]
  tools --> retrieve
  retrieve --> filter[Keep only teams this caller may read]
  filter --> embed[Hash embeddings]
  embed --> rerank[BM25 rerank and relevance gate]
  rerank --> corpus[Section corpus]
  ask --> audit[Audit log]
  tools --> audit
```

`POST /ask` is the path for company apps. Claude uses the same retrieval through the MCP tools. In both paths the team is taken from the API key. The tools have no team argument.

## Agent

```mermaid
flowchart TD
  startNode([Question plus authenticated team]) --> route[route]
  route -->|has words| retrieve[retrieve]
  route -->|empty| refuse[refuse]
  retrieve --> grade[grade]
  grade -->|section is relevant| answer[answer]
  grade -->|not relevant and rewrite not used| rewrite[rewrite]
  grade -->|still not relevant| refuse
  rewrite --> retrieve
  answer --> finishNode([Cited answer or I don't know])
  refuse --> finishNode
```

`rewrite` runs at most once. It only substitutes phrases such as "PTO" to "annual leave". It does not add a team and it does not look at hidden documents.

`answer` copies the winning section and appends the document title, section, version, and date. If nothing clears the relevance gate, `refuse` returns exactly `I don't know.` with no citation. A hidden document and a missing document take that same path, because hidden sections are dropped before scoring.

## Document shape

Each file in `data/documents` has front matter (`doc_id`, `title`, `team`, `date`, `version`) and `##` sections. The handbook also has numbered `###` subsections. `team: all` is visible to every caller. `hr` and `finance` are visible only to that team.

## Log

Every API and MCP call appends one JSON line: `timestamp`, `team`, `tool`, `query`, `outcome`. The line does not include the API key or the section text.
