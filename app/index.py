"""In-memory section index: metadata, tokens, and embeddings."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from app.corpus import Section, searchable_sections
from app.embeddings import embed_section
from app.textutil import tokenize


@dataclass(frozen=True)
class IndexedSection:
    section: Section
    vector: np.ndarray
    tokens: tuple[str, ...]


class KnowledgeIndex:
    def __init__(self, items: list[IndexedSection]) -> None:
        self.items = items

    @classmethod
    def from_disk(cls) -> KnowledgeIndex:
        items: list[IndexedSection] = []
        for section in searchable_sections():
            blob = f"{section.title}\n{section.section}\n{section.text}"
            items.append(
                IndexedSection(
                    section=section,
                    vector=embed_section(section.title, section.section, section.text),
                    tokens=tuple(tokenize(blob)),
                )
            )
        return cls(items)

    def document_ids(self) -> list[str]:
        seen: list[str] = []
        known: set[str] = set()
        for item in self.items:
            if item.section.document_id not in known:
                known.add(item.section.document_id)
                seen.append(item.section.document_id)
        return seen


@lru_cache(maxsize=1)
def get_index() -> KnowledgeIndex:
    return KnowledgeIndex.from_disk()
