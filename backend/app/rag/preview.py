import sys
from collections import Counter
from pathlib import Path

from app.rag.chunking import chunk_document
from app.rag.documents import load_documents

KNOWLEDGE_PATH = Path("../knowledge")


def main() -> None:
    documents = load_documents(KNOWLEDGE_PATH)
    chunks = [chunk for doc in documents for chunk in chunk_document(doc)]
    per_doc = Counter(chunk.doc_id for chunk in chunks)

    print(f"{len(documents)} documents, {len(chunks)} chunks\n")
    for doc in documents:
        print(f"{doc.doc_id:<28} {doc.kind:<11} {doc.status:<11} "
              f"reviewed={doc.last_reviewed!s:<11} chunks={per_doc[doc.doc_id]:<3} {doc.title}")

    sizes = sorted(len(chunk.text) for chunk in chunks)
    print(f"\nchunk size in characters: min={sizes[0]} median={sizes[len(sizes) // 2]} max={sizes[-1]}")

    if len(sys.argv) > 1:
        for chunk in chunks:
            if chunk.doc_id == sys.argv[1]:
                print("\n" + "-" * 70 + f"\n{chunk.chunk_id}\n{chunk.text}")


if __name__ == "__main__":
    main()