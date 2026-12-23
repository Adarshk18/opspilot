from sqlalchemy.exc import SQLAlchemyError

from app.rag.search import search_knowledge

MAX_QUERY_CHARS = 300
MAX_TEXT_CHARS = 1200


async def search_runbooks(query: str)-> dict:
    query = query.strip()[:MAX_QUERY_CHARS]
    if not query:
        return {"error": "Empty query. Search with words from the evidence, e.g. an exception name or error message."}

    try:
        kept,dropped = await search_knowledge(query, limit=3)
    except (SQLAlchemyError, OSError) as exc:
        return {"error": f"Knowledge base unavailable: {type(exc).__name__}"}  


    if not kept:
        return {
            "query": query,
            "results": [],
            "note": (
                "No relevant documents found. Do not invent a procedure."
                "Try different terms from the evidence, or say that no runbook covers this."
            ),
        }  

    return {
        "query": query,
        "results": [
            {
                "source": f"{hit.doc_id} > {hit.section}" if hit.section else hit.doc_id,
                "kind": hit.kind,
                "last_reviewed": hit.last_reviewed,
                "relevance": round(hit.rerank_score, 2),
                "text": hit.text[:MAX_TEXT_CHARS],
            }
            for hit in kept
        ],
        "filtered_as_irrelevant": len(dropped),
    }   