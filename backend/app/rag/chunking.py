import re
from dataclasses import dataclass

from app.rag.documents import Document

MAX_CHARS = 1000
HEADING = re.compile(r"^(#{1,6})\s+(.+)$")


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    section: str
    text: str
    kind: str
    status: str
    last_reviewed: str | None
    path: str


def _is_fence(line: str) -> bool:
    return line.strip().startswith("```")


def _sections(body: str) -> list[tuple[list[str], str]]:
    """Split a document at its headings. Returns (heading path, section text) pairs."""
    sections: list[tuple[list[str], str]] = []
    heading_path: list[str] = []
    lines: list[str] = []
    in_fence = False

    def flush() -> None:
        text = "\n".join(lines).strip()
        if text:
            sections.append((list(heading_path), text))
        lines.clear()

    for line in body.splitlines():
        if _is_fence(line):
            in_fence = not in_fence
        match = None if in_fence else HEADING.match(line)
        if match:
            flush()
            level = len(match.group(1))
            heading_path[:] = heading_path[: level - 1] + [match.group(2).strip()]
        else:
            lines.append(line)
    flush()
    return sections


def _blocks(text: str) -> list[str]:
    """Split a section into paragraphs, never breaking inside a code block."""
    blocks: list[str] = []
    current: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if _is_fence(line):
            in_fence = not in_fence
        if not line.strip() and not in_fence:
            if current:
                blocks.append("\n".join(current))
                current = []
            continue
        current.append(line)
    if current:
        blocks.append("\n".join(current))
    return blocks


def _split_long(text: str, max_chars: int) -> list[str]:
    """Last resort for a single block longer than max_chars: split by lines."""
    pieces: list[str] = []
    current = ""
    for line in text.splitlines():
        while len(line) > max_chars:
            pieces.append(line[:max_chars])
            line = line[max_chars:]
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > max_chars:
            pieces.append(current)
            current = line
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def _pack(blocks: list[str], max_chars: int) -> list[str]:
    """Group consecutive paragraphs into pieces of at most max_chars."""
    pieces: list[str] = []
    current = ""
    for block in blocks:
        if len(block) > max_chars:
            if current:
                pieces.append(current)
                current = ""
            pieces.extend(_split_long(block, max_chars))
            continue
        candidate = f"{current}\n\n{block}" if current else block
        if len(candidate) > max_chars:
            pieces.append(current)
            current = block
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


def chunk_document(doc: Document, max_chars: int = MAX_CHARS) -> list[Chunk]:
    chunks: list[Chunk] = []
    for heading_path, text in _sections(doc.body):
        if heading_path and heading_path[0] == doc.title:
            heading_path = heading_path[1:]
        section = " > ".join(heading_path)
        header = f"{doc.title} > {section}" if section else doc.title
        for piece in _pack(_blocks(text), max_chars):
            chunks.append(
                Chunk(
                    chunk_id=f"{doc.doc_id}#{len(chunks)}",
                    doc_id=doc.doc_id,
                    title=doc.title,
                    section=section,
                    text=f"[{header}]\n{piece}",
                    kind=doc.kind,
                    status=doc.status,
                    last_reviewed=doc.last_reviewed,
                    path=doc.path,
                )
            )
    return chunks