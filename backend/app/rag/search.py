import asyncio
from dataclasses import dataclass, replace

from sqlalchemy import String, func, select
from sqlalchemy.dialects.postgresql import TSQUERY

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.rag.embeddings import embed_query
from app.rag.models import KbChunk
from app.rag.rerank import rerank_scores

RRF_K = 60
CANDIDATES = 20
RERANK_POOL =  15       


@dataclass(frozen=True)
class SearchHit:
    chunk_id: str
    doc_id: str
    title: str
    section: str
    kind: str
    status: str
    last_reviewed: str | None
    text: str
    score: float
    semantic_rank: int | None
    keyword_rank: int | None
    rerank_score: float | None = None


def reciprocal_rank_fusion(
    rankings: dict[str, list[str]], k: int = RRF_K
) -> list[tuple[str, float]]:
    """Merge several ranked lists of ids. Each id earns 1 / (k + rank) from every list it appears in."""
    scores: dict[str, float] = {}
    for ranked_ids in rankings.values():
        for rank, item_id in enumerate(ranked_ids, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: pair[1], reverse=True)


def _any_word_query(query: str):
    """Turn 'pool timeout error' into 'pool | timeout | error': match chunks containing ANY of the words."""
    all_words = func.websearch_to_tsquery("english", query).cast(String)
    return func.replace(all_words, " & ", " | ").cast(TSQUERY)


async def hybrid_search(
    query: str, limit: int = 5, include_deprecated: bool = False
) -> list[SearchHit]:
    vector = await asyncio.to_thread(embed_query, query)

    distance = KbChunk.embedding.cosine_distance(vector)
    ts_query = _any_word_query(query)
    keyword_score = func.ts_rank(KbChunk.search_vector, ts_query)

    semantic_stmt = select(KbChunk.chunk_id).order_by(
        distance).limit(CANDIDATES)
    keyword_stmt = (
        select(KbChunk.chunk_id)
        .where(KbChunk.search_vector.op("@@")(ts_query))
        .order_by(keyword_score.desc())
        .limit(CANDIDATES)
    )
    if not include_deprecated:
        semantic_stmt = semantic_stmt.where(KbChunk.status != "deprecated")
        keyword_stmt = keyword_stmt.where(KbChunk.status != "deprecated")

    async with SessionLocal() as session:
        semantic_ids = list((await session.scalars(semantic_stmt)).all())
        keyword_ids = list((await session.scalars(keyword_stmt)).all())

        fused = reciprocal_rank_fusion(
            {"semantic": semantic_ids, "keyword": keyword_ids}
        )[:limit]
        top_ids = [chunk_id for chunk_id, _ in fused]
        rows = await session.scalars(
            select(KbChunk).where(KbChunk.chunk_id.in_(top_ids))
        )
        by_id = {row.chunk_id: row for row in rows}

    def rank_in(ids: list[str], chunk_id: str) -> int | None:
        return ids.index(chunk_id) + 1 if chunk_id in ids else None

    return [
        SearchHit(
            chunk_id=chunk_id,
            doc_id=by_id[chunk_id].doc_id,
            title=by_id[chunk_id].title,
            section=by_id[chunk_id].section,
            kind=by_id[chunk_id].kind,
            status=by_id[chunk_id].status,
            last_reviewed=by_id[chunk_id].last_reviewed,
            text=by_id[chunk_id].text,
            score=score,
            semantic_rank=rank_in(semantic_ids, chunk_id),
            keyword_rank=rank_in(keyword_ids, chunk_id),
        )
        for chunk_id, score in fused
    ]


async def search_knowledge(
    query: str, limit: int = 3, include_deprecated: bool = False
) -> tuple[list[SearchHit], list[SearchHit]]:
    """Hybrid search for a wide pool, then rerank it. Returns (kept, dropped_as_irrelevant)."""
    pool = await hybrid_search(query, limit=RERANK_POOL, include_deprecated=include_deprecated)
    if not pool:
        return [], []

    scores = await asyncio.to_thread(rerank_scores, query, [hit.text for hit in pool])
    reranked = sorted(
        (replace(hit, rerank_score=score) for hit, score in zip(pool, scores, strict=True)),
        key=lambda hit: hit.rerank_score,
        reverse=True,
    )
    min_score = get_settings().rerank_min_score
    relevant = [hit for hit in reranked if hit.rerank_score >= min_score]
    dropped = [hit for hit in reranked if hit.rerank_score < min_score]
    return relevant[:limit], dropped