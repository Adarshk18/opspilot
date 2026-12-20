import argparse
import asyncio

from app.core.config import get_settings
from app.db.session import engine
from app.rag.search import RERANK_POOL, hybrid_search, search_knowledge


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare hybrid search with reranked search.")
    parser.add_argument("query", nargs="+")
    args = parser.parse_args()
    query = " ".join(args.query)

    before = await hybrid_search(query, limit=RERANK_POOL)
    position = {hit.chunk_id: i for i, hit in enumerate(before, start=1)}
    kept, dropped = await search_knowledge(query, limit=3)

    print(f"query: {query}\n")
    print("hybrid top 3 (before reranking):")
    for hit in before[:3]:
        print(f"   {hit.chunk_id:<31}{hit.section}")

    print(f"\nafter reranking (min score {get_settings().rerank_min_score}):")
    if not kept:
        print("   no relevant documents found")
    for hit in kept:
        print(
            f"   {hit.rerank_score:>7.2f}  was #{position[hit.chunk_id]:<3}{hit.chunk_id:<31}{hit.section}")
    print(f"\ndropped as irrelevant: {len(dropped)} of {len(before)}")
    for hit in dropped[:3]:
        print(
            f"   {hit.rerank_score:>7.2f}  was #{position[hit.chunk_id]:<3}{hit.chunk_id:<31}{hit.section}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
