"""Append-only audit log.

Each record stores time, team, tool, query, and outcome. Raw API keys and
document text are never written. Records go to stderr (safe for an MCP stdio
server, where stdout is the protocol stream) and to the audit file.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

from app.config import audit_log_path, load_api_keys

_LOG = logging.getLogger("knowledge.audit")
if not _LOG.handlers:
    _handler = logging.StreamHandler(sys.stderr)
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _LOG.addHandler(_handler)
    _LOG.setLevel(logging.INFO)
    _LOG.propagate = False

_MAX_QUERY = 2000


def scrub(text: str) -> str:
    cleaned = text
    for key in load_api_keys():
        if key and key in cleaned:
            cleaned = cleaned.replace(key, "[redacted]")
    return cleaned


def log_call(*, team: str, tool: str, query: str, outcome: str) -> None:
    record = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "team": team,
        "tool": tool,
        "query": scrub(query)[:_MAX_QUERY],
        "outcome": outcome,
    }
    line = json.dumps(record, ensure_ascii=False)
    _LOG.info(line)
    path = audit_log_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
    except OSError:
        _LOG.warning("audit file could not be written")
