"""Filter by team, embed the query, then rerank the visible sections.

Restricted sections are removed before scoring. A hidden document therefore
cannot affect the ranking or the reply.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

import numpy as np

from app.access import visible_teams
from app.config import UNKNOWN_ANSWER
from app.embeddings import embed
from app.corpus import slugify
from app.index import IndexedSection, get_index
from app.textutil import content_tokens, tokenize


def is_relevant(query_terms: list[str], hits: int, heading_hits: int) -> bool:
    if hits <= 0 or not query_terms:
        return False
    overlap = hits / len(query_terms)
    if heading_hits >= 1 and overlap >= 0.75:
        return True
    if len(query_terms) >= 2 and hits >= 2 and overlap >= 0.75:
        return True
    return False


def _bm25(
    query_terms: list[str],
    doc_tokens: tuple[str, ...],
    doc_freq: dict[str, int],
    n_docs: int,
    avgdl: float,
    *,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    if not doc_tokens or avgdl <= 0 or n_docs <= 0:
        return 0.0
    tf = Counter(doc_tokens)
    dl = len(doc_tokens)
    score = 0.0
    for token in set(query_terms):
        freq = tf.get(token, 0)
        if freq == 0:
            continue
        n_q = doc_freq.get(token, 0)
        idf = math.log(1.0 + (n_docs - n_q + 0.5) / (n_q + 0.5))
        denom = freq + k1 * (1.0 - b + b * dl / avgdl)
        score += idf * (freq * (k1 + 1.0)) / denom
    return score


def _score_item(
    item: IndexedSection,
    query_terms: list[str],
    query_vector: np.ndarray,
    doc_freq: dict[str, int],
    n_docs: int,
    avgdl: float,
) -> dict[str, Any]:
    section = item.section
    token_set = set(item.tokens)
    hits = sum(1 for token in query_terms if token in token_set)
    heading_hits = sum(1 for token in query_terms if token in set(tokenize(section.section)))
    overlap = hits / len(query_terms) if query_terms else 0.0
    cosine = float(item.vector @ query_vector) if query_vector.any() else 0.0
    bm25 = _bm25(query_terms, item.tokens, doc_freq, n_docs, avgdl)
    # Heading matches are added after BM25 so a section title outranks a passing body mention.
    rerank = bm25 + (heading_hits * 2.0)
    return {
        "document_id": section.document_id,
        "document": section.title,
        "section": section.section,
        "team": section.team,
        "date": section.date,
        "version": section.version,
        "text": section.text,
        "overlap": overlap,
        "heading_hits": heading_hits,
        "bm25": bm25,
        "rerank": rerank,
        "cosine": cosine,
        "relevant": is_relevant(query_terms, hits, heading_hits),
    }


def ranked_hits(
    query: str,
    team: str,
    limit: int = 3,
    items: list[IndexedSection] | None = None,
) -> list[dict[str, Any]]:
    """Best visible sections for this team, highest rerank first.

    ``team`` is the authenticated team. It is not read from ``query``.
    """
    allowed = visible_teams(team)
    if not allowed:
        return []
    query_terms = list(dict.fromkeys(content_tokens(query)))
    source = get_index().items if items is None else items
    visible = [item for item in source if item.section.team in allowed]
    if not visible or not query_terms:
        return []

    doc_freq: dict[str, int] = Counter()
    for item in visible:
        doc_freq.update(set(item.tokens))
    n_docs = len(visible)
    avgdl = sum(len(item.tokens) for item in visible) / n_docs
    query_vector = embed(query)

    scored = [
        _score_item(item, query_terms, query_vector, doc_freq, n_docs, avgdl) for item in visible
    ]
    scored.sort(key=lambda hit: (hit["relevant"], hit["overlap"], hit["rerank"], hit["cosine"]), reverse=True)
    return scored[:limit]


def relevant_hits(query: str, team: str, limit: int = 3) -> list[dict[str, Any]]:
    return [hit for hit in ranked_hits(query, team, limit=max(limit, 5)) if hit["relevant"]][:limit]


def get_section(document_id: str, section: str, team: str) -> dict[str, Any] | None:
    """Return a section the team may read, or None for both missing and hidden."""
    allowed = visible_teams(team)
    if not allowed or not document_id or not section:
        return None
    wanted = section.strip()
    wanted_slug = slugify(wanted)
    number = wanted if re.fullmatch(r"\d+\.\d+", wanted) else ""
    for item in get_index().items:
        current = item.section
        title_match = current.section.casefold() == wanted.casefold() or current.slug == wanted_slug
        number_match = bool(number) and current.section.startswith(number)
        if current.document_id == document_id and (title_match or number_match) and current.team in allowed:
            return {
                "document_id": current.document_id,
                "document": current.title,
                "section": current.section,
                "date": current.date,
                "version": current.version,
                "text": current.text,
            }
    return None


def list_sources(team: str) -> list[dict[str, str]]:
    allowed = visible_teams(team)
    documents: dict[str, dict[str, str]] = {}
    for item in get_index().items:
        section = item.section
        if section.team not in allowed or section.document_id in documents:
            continue
        documents[section.document_id] = {
            "document_id": section.document_id,
            "title": section.title,
            "team": section.team,
            "date": section.date,
            "version": section.version,
        }
    return sorted(documents.values(), key=lambda row: row["title"].casefold())


def citation(hit: dict[str, Any]) -> dict[str, str]:
    return {
        "document_id": hit["document_id"],
        "document": hit["document"],
        "section": hit["section"],
        "version": hit["version"],
        "date": hit["date"],
    }


def render_answer(hit: dict[str, Any]) -> str:
    source = (
        f'Source: {hit["document"]}, section "{hit["section"]}" '
        f'(version {hit["version"]}, {hit["date"]}).'
    )
    return f'{hit["text"].strip()}\n\n{source}'


def not_found() -> dict[str, str]:
    return {"result": UNKNOWN_ANSWER}
