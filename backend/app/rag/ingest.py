import asyncio
import hashlib
import json
from pathlib import Path

from sqlalchemy import delete, select

from app.core.config import get_settings
from app.db.session import SessionLocal, engine
from app.rag.chunking import MAX_CHARS, chunk_document
from app.rag.documents import Document, load_documents
from app.rag.embeddings import embed_passages
from app.rag.models import KbChunk

settings = get_settings()


def document_hash(doc: Document) -> str:
    """Fingerprint of everything that affects the stored chunks."""
    payload = json.dumps(
        {
            "model": settings.embedding_model,
            "max_chars": MAX_CHARS,
            "title": doc.title,
            "kind": doc.kind,
            "status": doc.status,
            "last_reviewed": doc.last_reviewed,
            "body": doc.body,
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


async def ingest() -> None:
    documents = load_documents(Path(settings.knowledge_path))
    counts = {"embedded": 0, "unchanged": 0, "removed": 0, "chunks": 0}

    async with SessionLocal() as session, session.begin():
        rows = await session.execute(select(KbChunk.doc_id, KbChunk.doc_hash).distinct())
        stored = dict(rows.all())

        removed = set(stored) - {doc.doc_id for doc in documents}
        if removed:
            await session.execute(delete(KbChunk).where(KbChunk.doc_id.in_(removed)))
            counts["removed"] = len(removed)

        for doc in documents:
            doc_hash = document_hash(doc)
            if stored.get(doc.doc_id) == doc_hash:
                counts["unchanged"] += 1
                continue

            chunks = chunk_document(doc)
            vectors = await asyncio.to_thread(embed_passages, [c.text for c in chunks])

            await session.execute(delete(KbChunk).where(KbChunk.doc_id == doc.doc_id))
            session.add_all(
                KbChunk(
                    chunk_id=chunk.chunk_id,
                    doc_id=chunk.doc_id,
                    doc_hash=doc_hash,
                    title=chunk.title,
                    section=chunk.section,
                    kind=chunk.kind,
                    status=chunk.status,
                    last_reviewed=chunk.last_reviewed,
                    path=chunk.path,
                    text=chunk.text,
                    embedding=vector,
                    embedding_model=settings.embedding_model,
                )
                for chunk, vector in zip(chunks, vectors, strict=True)
            )
            counts["embedded"] += 1
            counts["chunks"] += len(chunks)

    await engine.dispose()
    print(f"documents: {len(documents)}  {counts}")


if __name__ == "__main__":
    asyncio.run(ingest())