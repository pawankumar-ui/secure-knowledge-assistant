"""Compare handbook chapters with numbered subsections.

Questions 15 to 35 are scored twice. Chapter chunks are the ## headings.
Subsection chunks are the ### headings used by the live index.
"""

from __future__ import annotations

from collections import defaultdict

from app.corpus import Section, searchable_sections
from app.embeddings import embed_section
from app.evaluate import load_questions
from app.index import IndexedSection
from app.retrieve import ranked_hits
from app.textutil import tokenize

REPORT = "Subsection chunks are what the live assistant uses. Chapter chunks are only for this comparison."


def _index(sections: list[Section]) -> list[IndexedSection]:
    rows = []
    for section in sections:
        blob = f"{section.title}\n{section.section}\n{section.text}"
        rows.append(
            IndexedSection(
                section=section,
                vector=embed_section(section.title, section.section, section.text),
                tokens=tuple(tokenize(blob)),
            )
        )
    return rows


def chapter_sections(sections: list[Section]) -> list[Section]:
    """Collapse handbook ### rows into their ## chapter. Other documents stay as they are."""
    loose: list[Section] = []
    buckets: dict[tuple[str, str], list[Section]] = defaultdict(list)
    order: list[tuple[str, str]] = []
    for section in sections:
        if not section.chapter:
            loose.append(section)
            continue
        key = (section.document_id, section.chapter)
        if key not in buckets:
            order.append(key)
        buckets[key].append(section)
    collapsed = list(loose)
    for key in order:
        parts = buckets[key]
        head = parts[0]
        collapsed.append(
            Section(
                document_id=head.document_id,
                title=head.title,
                section=head.chapter,
                team=head.team,
                date=head.date,
                version=head.version,
                text="\n\n".join(part.text for part in parts),
            )
        )
    return collapsed


def _hit(question: dict, hits: list[dict], *, chapter: bool) -> bool:
    accept = question.get("accept") or []
    for hit in hits:
        for spec in accept:
            if hit["document_id"] != spec["document_id"]:
                continue
            needle = spec.get("section_contains", "")
            if needle.casefold() in hit["section"].casefold():
                return True
            number = needle.split(" ", 1)[0]
            chapter_no = number.split(".", 1)[0]
            if chapter and chapter_no.isdigit() and hit["section"].startswith(chapter_no + "."):
                return True
    return False


def compare() -> dict:
    questions = [item for item in load_questions() if item["category"] in {"part_b", "part_c"}]
    base = searchable_sections()
    modes = {
        "subsection": _index(base),
        "chapter": _index(chapter_sections(base)),
    }
    rows = []
    for mode, items in modes.items():
        subsection_hits = 0
        chapter_hits = 0
        for question in questions:
            found = ranked_hits(question["question"], question["team"], limit=5, items=items)
            if _hit(question, found, chapter=False):
                subsection_hits += 1
            if _hit(question, found, chapter=True):
                chapter_hits += 1
        rows.append(
            {
                "mode": mode,
                "subsection_hit_at_5": subsection_hits,
                "chapter_hit_at_5": chapter_hits,
                "total": len(questions),
            }
        )
    return {"rows": rows, "note": REPORT}


def render(summary: dict) -> str:
    lines = [
        "# Chunking comparison",
        "",
        summary["note"],
        "",
        "Subsection hit@5 means the numbered subsection (for example 19.3 or 6.6) is inside the top 5. "
        "Chapter hit@5 also counts the parent ## chapter. Questions 31 and 35 are the clearest split, "
        "because nearby sections use the same numbers for a different rule.",
        "",
        "| Chunk | Subsection hit@5 | Chapter hit@5 |",
        "| --- | ---: | ---: |",
    ]
    for row in summary["rows"]:
        total = row["total"]
        lines.append(
            f"| {row['mode']} | {row['subsection_hit_at_5']}/{total} | {row['chapter_hit_at_5']}/{total} |"
        )
    lines.append("")
    return "\n".join(lines)
