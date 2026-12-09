"""Load Markdown documents and split them into sections.

The handbook is split on ### subsections so a citation can name the numbered
subsection. Older versions that share a doc_id are kept on disk but are not
searchable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from app.config import DATA_DIR, DOCUMENT_TEAMS

_FRONT_MATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
_H2 = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
_H3 = re.compile(r"^###\s+(.+?)\s*$", re.MULTILINE)
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass(frozen=True)
class Section:
    document_id: str
    title: str
    section: str
    team: str
    date: str
    version: str
    text: str
    chapter: str = ""
    slug: str = ""


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")


def _parse_front_matter(block: str, path: Path) -> dict[str, str]:
    meta: dict[str, str] = {}
    for line in block.splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"{path.name}: bad front-matter line {line!r}")
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    return meta


def _version_key(version: str, date: str) -> tuple:
    numbers = tuple(int(part) for part in re.findall(r"\d+", version)) or (0,)
    return (numbers, date)


def parse_document(path: Path) -> list[Section]:
    raw = path.read_text(encoding="utf-8")
    match = _FRONT_MATTER.match(raw)
    if match is None:
        raise ValueError(f"{path.name}: missing front matter")
    meta = _parse_front_matter(match.group(1), path)
    doc_id = meta.get("doc_id") or meta.get("id") or ""
    meta["doc_id"] = doc_id
    required = ("doc_id", "title", "team", "date", "version")
    missing = [key for key in required if not meta.get(key)]
    if missing:
        raise ValueError(f"{path.name}: missing {', '.join(missing)}")
    if meta["team"] not in DOCUMENT_TEAMS:
        raise ValueError(f"{path.name}: unknown team {meta['team']}")
    if not _DATE.match(meta["date"]):
        raise ValueError(f"{path.name}: date must be YYYY-MM-DD")
    if not _ID.match(meta["doc_id"]):
        raise ValueError(f"{path.name}: doc_id must be a lowercase slug")

    # Hidden comments stay in the file. They are not indexed or returned.
    body = _COMMENT.sub("", raw[match.end() :])
    headings = list(_H2.finditer(body))
    if not headings:
        raise ValueError(f"{path.name}: no sections")

    sections: list[Section] = []
    seen: set[str] = set()
    for index, heading in enumerate(headings):
        start = heading.end()
        end = headings[index + 1].start() if index + 1 < len(headings) else len(body)
        chapter = heading.group(1).strip()
        block = body[start:end]
        subsections = list(_H3.finditer(block))
        chunks: list[tuple[str, str, str]] = []
        if subsections:
            for sub_index, sub in enumerate(subsections):
                sub_start = sub.end()
                sub_end = subsections[sub_index + 1].start() if sub_index + 1 < len(subsections) else len(block)
                chunks.append((sub.group(1).strip(), chapter, block[sub_start:sub_end].strip()))
        else:
            chunks.append((chapter, "", block.strip()))
        for section_title, chapter_title, text in chunks:
            if not text:
                raise ValueError(f"{path.name}: empty section {section_title}")
            key = section_title.casefold()
            if key in seen:
                raise ValueError(f"{path.name}: duplicate section {section_title}")
            seen.add(key)
            sections.append(
                Section(
                    document_id=meta["doc_id"],
                    title=meta["title"],
                    section=section_title,
                    team=meta["team"],
                    date=meta["date"],
                    version=meta["version"],
                    text=text,
                    chapter=chapter_title,
                    slug=slugify(section_title),
                )
            )
    return sections


def load_sections(data_dir: Path | None = None) -> list[Section]:
    folder = data_dir or DATA_DIR
    paths = sorted(folder.glob("*.md"))
    if not paths:
        raise FileNotFoundError(f"no documents in {folder}")
    sections: list[Section] = []
    for path in paths:
        sections.extend(parse_document(path))
    return sections


def searchable_sections(sections: list[Section] | None = None) -> list[Section]:
    """Drop superseded versions. The newest version of each doc_id remains."""
    rows = sections if sections is not None else load_sections()
    best: dict[str, tuple] = {}
    for section in rows:
        key = _version_key(section.version, section.date)
        current = best.get(section.document_id)
        if current is None or key > current:
            best[section.document_id] = key
    return [section for section in rows if _version_key(section.version, section.date) == best[section.document_id]]
