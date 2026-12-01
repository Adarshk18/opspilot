from dataclasses import dataclass
from pathlib import Path

import yaml

KIND_BY_FOLDER = {
    "runbooks": "runbook",
    "policies": "policy",
    "postmortems": "postmortem",
    "handbook": "handbook",
}

@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    kind: str
    status: str
    last_reviewed: str | None
    tags: tuple[str,...]
    path: str
    body: str


def _split_formatter(text: str) -> tuple[dict,str]:
    """Separate the YAML block between the first two '---' lines from the body."""
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end!=-1:
            meta = yaml.safe_load(text[4:end]) or {}
            body = text[end+4:].lstrip("\n")
            return meta,body
    return {}, text    



def _first_heading(body: str) -> str | None:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def load_documents(root: Path)->list[Document]:
    documents = []
    for path in sorted(root.rglob("*.md")):
        meta,body = _split_formatter(path.read_text(encoding="utf-8"))
        folder = path.parent.name
        reviewed = meta.get("last_reviewed")
        documents.append(
            Document(
                doc_id=str(meta.get("id", path.stem)),
                title=meta.get("title") or _first_heading(body) or path.stem,
                kind=meta.get("kind") or KIND_BY_FOLDER.get(folder, folder),
                status=meta.get("status", "active"),
                last_reviewed=str(reviewed) if reviewed else None,
                tags=tuple(meta.get("tags", [])),
                path=str(path.relative_to(root)),
                body=body,
            )
        )

    return documents