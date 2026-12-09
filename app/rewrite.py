"""One lexical rewrite. The agent applies this at most once."""

from __future__ import annotations

import re

# Order matters: longer phrases are replaced before shorter tokens.
_REPLACEMENTS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bpaid time off\b", re.IGNORECASE), "annual leave"),
    (re.compile(r"\bwork from home\b", re.IGNORECASE), "remote work"),
    (re.compile(r"\bvacations?\b", re.IGNORECASE), "annual leave"),
    (re.compile(r"\bpto\b", re.IGNORECASE), "annual leave"),
    (re.compile(r"\bwfh\b", re.IGNORECASE), "remote work"),
    (re.compile(r"\bmileage\b", re.IGNORECASE), "mileage reimbursement"),
    (re.compile(r"\bsev-?1\b", re.IGNORECASE), "severity 1"),
    (re.compile(r"\b401k\b", re.IGNORECASE), "retirement plan match"),
    (re.compile(r"\bfired\b", re.IGNORECASE), "termination meeting"),
)


def rewrite_query(query: str) -> str:
    rewritten = query
    for pattern, replacement in _REPLACEMENTS:
        rewritten = pattern.sub(replacement, rewritten)
    return rewritten
