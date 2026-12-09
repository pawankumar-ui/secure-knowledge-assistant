"""Server-side document visibility.

The team comes from the authenticated API key. Nothing in a question,
tool argument, or model prompt can widen this set.
"""

from __future__ import annotations


def visible_teams(user_team: str) -> frozenset[str]:
    """Teams whose documents this caller may read.

    ``all`` is company-wide material. A specialist team also sees its own
    documents. An unknown team sees nothing.
    """
    if user_team == "general":
        return frozenset({"all"})
    if user_team in {"hr", "finance"}:
        return frozenset({"all", user_team})
    return frozenset()
