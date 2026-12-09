# Secure Knowledge Assistant

Employees ask questions against 12 company documents (policies, the handbook, runbooks, and finance guidelines). The assistant cites the document and section for every answer, shows only what that caller's team may read, and answers `I don't know.` when the visible documents do not contain the answer.

The same retrieval path is exposed two ways:

- `POST /ask` for company apps, with an API key
- an MCP server for Claude, with three tools: `search_knowledge`, `get_document_section`, and `list_sources`

The caller's team always comes from the API key. A question cannot pass a team, and the MCP tools do not have a team argument.

## Access control

Permissions live in `app/access.py` and are applied in `app/retrieve.py` before a section is embedded, scored, or returned. There is no prompt that decides who can see a document.

| API key | Team | Can read |
| --- | --- | --- |
| `general_key` | general | documents marked `all` |
| `hr_key` | hr | `all` and `hr` |
| `finance_key` | finance | `all` and `finance` |

`revoked_key` is rejected with 401. Leave Policy v1 shares `doc_id` `hr-leave-policy` with v2 and is not searchable.

These are local demo keys for this sample corpus. They are set by Docker Compose and listed in `.env.example`. Replace them before any real deployment. A hidden document gets the same `I don't know.` reply as a document that does not exist, so the reply does not reveal that the hidden document is there.

## How an answer is produced

Documents are split on `##` headings. Each section keeps its team, date, and version. A hashed embedding (local, no model download) retrieves candidates from the visible set, then BM25 plus the heading match reranks them. The [LangGraph agent](docs/architecture.md) routes the question, grades the top section, rewrites the query once when the first pass misses and a rewrite would change the words, then either cites that section or refuses.

The answer text is the section itself plus a source line. It is not paraphrased by a model, so a section the caller cannot read is never sent to a model either.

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

The full system diagram is in [docs/architecture.md](docs/architecture.md).

## Run with Docker

Docker Desktop needs to be running.

```bash
docker compose up --build
```

Then:

```bash
curl -s http://localhost:8000/health
```

```bash
curl -s http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: general_key" \
  -d "{\"question\":\"What are the office hours?\"}"
```

```bash
curl -s http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: general_key" \
  -d "{\"question\":\"What is the salary range for Band C?\"}"
```

The second call returns `I don't know.` The same question with `hr_key` cites Salary Bands. HR leave questions use Leave Policy v2 (24 days), not the superseded v1 file (20 days).

Audit lines are printed by the container and appended to `logs/audit.jsonl`. A line looks like:

```json
{"timestamp": "2026-12-09T12:00:00Z", "team": "general", "tool": "ask", "query": "What are the office hours?", "outcome": "answered"}
```

The file never contains the API key or the section body.

## Run without Docker

Python 3.12 is required.

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements-dev.txt
set -a && source .env.example && set +a
python -m uvicorn app.api:app --host 0.0.0.0 --port 8000
```

On Windows cmd, set `KNOWLEDGE_API_KEYS` from `.env.example` instead of sourcing the file.

## MCP server

From this directory, with the demo key of the person using Claude:

```bash
export KNOWLEDGE_API_KEYS="hr:hr_key,finance:finance_key,general:general_key"
export KNOWLEDGE_API_KEY="general_key"
python -m app.mcp_server --describe
```

`--describe` prints the tool names and arguments and exits. Claude Desktop config is in `docs/claude_desktop_config.example.json`. Set the working directory to this project so `app` imports. Swap `KNOWLEDGE_API_KEY` for `hr_key`, `finance_key`, or `general_key` to bind that team. The model cannot override it.

## Tests and evaluation

```bash
python -m pytest
python -m app.evaluate
```

`python -m app.evaluate` rewrites [eval/report.md](eval/report.md) from `eval/questions.json`. That file is the scoring set for the sample answer key. It is not in `data/documents` and is not indexed. The checked-in run is **44/44** on retrieval and **44/44** on answers. `eval/chunking.md` compares ## chapter chunks with ### subsection chunks on questions 15–35.

## Sample documents

`data/documents` holds 12 Markdown files. `scripts/generate_corpus.py` recreates them. Each file has front matter:

```yaml
doc_id: hr-leave-policy
title: Leave Policy v2
team: hr
date: 2026-04-01
version: 2.0
```

`team` is `all`, `hr`, or `finance`. Sections start with `##`. The handbook also has numbered `###` subsections.

## Screen recording (4 to 5 minutes)

1. Show this README graph and `docs/architecture.md` (about 30 seconds).
2. `docker compose up --build` and `GET /health` (about 40 seconds).
3. `general_key`, office hours: point at the source line and the citation (about 40 seconds).
4. `general_key`, salary range for Band C: `I don't know.` (about 30 seconds).
5. `hr_key`, the same question: citation to Salary Bands (about 40 seconds).
6. `hr_key`, annual leave: 24 days from Leave Policy v2, not 20 from the old file (about 40 seconds).
7. Open `logs/audit.jsonl`: timestamp, team, tool, query, outcome. Show that the key and `120000` are absent (about 30 seconds).
8. `python -m app.mcp_server --describe` and the scores at the top of `eval/report.md` (about 30 seconds).

## Publish the repo

Create a public GitHub repository, push this directory, and put the repository URL in the submission. Do not commit a real `.env`. The demo keys in Compose and `.env.example` are part of the sample.
