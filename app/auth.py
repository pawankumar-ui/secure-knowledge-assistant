"""Resolve a caller to a team from the API key alone."""

from __future__ import annotations

import os

from app.config import load_api_keys


def revoked_keys() -> set[str]:
    raw = os.environ.get("KNOWLEDGE_REVOKED_KEYS", "")
    return {part.strip() for part in raw.split(",") if part.strip()}


def resolve_team(api_key: str | None) -> str | None:
    if not api_key or api_key in revoked_keys():
        return None
    return load_api_keys().get(api_key)
