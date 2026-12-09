"""Paths and the local API-key map.

Keys are read from the environment. The application does not ship a default
key, so a process with no configuration rejects every caller.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data" / "documents"))

USER_TEAMS = frozenset({"general", "hr", "finance"})
DOCUMENT_TEAMS = frozenset({"all", "hr", "finance"})

UNKNOWN_ANSWER = "I don't know."


def audit_log_path() -> Path:
    return Path(os.environ.get("AUDIT_LOG", ROOT / "logs" / "audit.jsonl"))


def load_api_keys() -> dict[str, str]:
    """Return api_key -> team. Empty or malformed entries are ignored."""
    raw = os.environ.get("KNOWLEDGE_API_KEYS", "")
    mapping: dict[str, str] = {}
    for part in raw.split(","):
        part = part.strip()
        if ":" not in part:
            continue
        team, key = part.split(":", 1)
        team = team.strip()
        key = key.strip()
        if team in USER_TEAMS and key:
            mapping[key] = team
    return mapping
