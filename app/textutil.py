"""Token helpers shared by embeddings, ranking, and the rewrite check."""

from __future__ import annotations

import re

_TOKEN = re.compile(r"[a-z0-9]+", re.IGNORECASE)

# Singular forms. Tokens are lightly stemmed before this lookup.
STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "is",
        "are",
        "was",
        "were",
        "do",
        "does",
        "did",
        "what",
        "whats",
        "who",
        "whom",
        "whose",
        "which",
        "when",
        "where",
        "why",
        "how",
        "many",
        "much",
        "can",
        "could",
        "should",
        "would",
        "i",
        "me",
        "my",
        "our",
        "ours",
        "we",
        "you",
        "your",
        "to",
        "of",
        "for",
        "in",
        "on",
        "at",
        "by",
        "with",
        "from",
        "about",
        "into",
        "over",
        "under",
        "and",
        "or",
        "if",
        "then",
        "than",
        "that",
        "this",
        "these",
        "those",
        "be",
        "been",
        "being",
        "it",
        "its",
        "as",
        "per",
        "please",
        "tell",
        "explain",
        "describe",
        "need",
        "want",
        "know",
        "there",
        "their",
        "they",
        "them",
        "any",
        "some",
        "get",
        "have",
        "has",
        "had",
        "not",
        "no",
        "yes",
        "just",
        "also",
        "more",
        "most",
        "other",
        "using",
        "use",
        "used",
        "policy",
        "guideline",
        "handbook",
        "runbook",
        "document",
        "section",
        "company",
        "employee",
        "northwind",
        "according",
        "help",
        "give",
        "show",
        "list",
        "find",
        "staff",
    }
)


def normalize_token(token: str) -> str:
    if token in STOPWORDS:
        return token
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def tokenize(text: str) -> list[str]:
    return [normalize_token(match.group(0).casefold()) for match in _TOKEN.finditer(text)]


def content_tokens(text: str) -> list[str]:
    return [token for token in tokenize(text) if len(token) > 2 and token not in STOPWORDS]
