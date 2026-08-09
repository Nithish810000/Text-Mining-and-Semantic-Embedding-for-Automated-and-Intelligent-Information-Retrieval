from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.text_mining import normalize_document


@dataclass(frozen=True)
class PageText:
    text: str
    page_number: int | None = None


@dataclass(frozen=True)
class ChunkDraft:
    content: str
    contextual_content: str
    parent_content: str
    section: str | None
    page_number: int | None
    token_count: int


def normalize_text(text: str) -> str:
    return normalize_document(text)


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 140) -> list[str]:
    """Backward-compatible character-bounded wrapper used by the original tests."""
    clean = normalize_text(text)
    if not clean:
        return []
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", clean) if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidates = [paragraph]
        if len(paragraph) > chunk_size:
            candidates = [item.strip() for item in re.split(r"(?<=[.!?])\s+", paragraph) if item.strip()]
        for candidate in candidates:
            if len(current) + len(candidate) + 1 <= chunk_size:
                current = f"{current} {candidate}".strip()
                continue
            if current:
                chunks.append(current)
            tail = current[-overlap:] if current else ""
            current = f"{tail} {candidate}".strip()
            while len(current) > chunk_size:
                chunks.append(current[:chunk_size].strip())
                current = current[chunk_size - overlap :].strip()
    if current:
        chunks.append(current)
    return [chunk for index, chunk in enumerate(chunks) if not index or chunk != chunks[index - 1]]


def structure_aware_chunks(
    pages: list[PageText],
    title: str,
    target_tokens: int = 512,
    overlap_tokens: int = 72,
) -> list[ChunkDraft]:
    """Build heading-aware child chunks and retain their larger parent section."""
    chunks: list[ChunkDraft] = []
    for page in pages:
        clean = normalize_text(page.text)
        if not clean:
            continue
        sections = split_sections(clean)
        for section, body in sections:
            parent = body.strip()
            if not parent:
                continue
            words = parent.split()
            start = 0
            while start < len(words):
                end = min(len(words), start + target_tokens)
                content = " ".join(words[start:end]).strip()
                if not content:
                    break
                heading = section or "Document content"
                contextual = f"Document: {title}\nSection: {heading}\nPage: {page.page_number or 'n/a'}\n\n{content}"
                chunks.append(
                    ChunkDraft(
                        content=content,
                        contextual_content=contextual,
                        parent_content=parent,
                        section=section,
                        page_number=page.page_number,
                        token_count=len(content.split()),
                    )
                )
                if end >= len(words):
                    break
                start = max(start + 1, end - overlap_tokens)
    return chunks


def split_sections(text: str) -> list[tuple[str | None, str]]:
    lines = [line.strip() for line in text.splitlines()]
    sections: list[tuple[str | None, str]] = []
    heading: str | None = None
    body: list[str] = []
    for line in lines:
        if not line:
            if body and body[-1] != "":
                body.append("")
            continue
        if is_heading(line):
            if any(part for part in body):
                sections.append((heading, "\n".join(body).strip()))
            heading, body = line.rstrip(":"), []
        else:
            body.append(line)
    if any(part for part in body):
        sections.append((heading, "\n".join(body).strip()))
    return sections or [(None, text)]


def is_heading(line: str) -> bool:
    words = line.split()
    if not 1 <= len(words) <= 12 or len(line) > 110:
        return False
    if re.match(r"^(\d+(\.\d+)*|[IVXLC]+)[.)]?\s+\S+", line):
        return True
    alpha = [character for character in line if character.isalpha()]
    if alpha and sum(character.isupper() for character in alpha) / len(alpha) > 0.75:
        return True
    return line.endswith(":") or (line == line.title() and not re.search(r"[.!?]$", line))
