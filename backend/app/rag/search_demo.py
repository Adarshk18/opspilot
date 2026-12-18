import argparse
import asyncio

from app.db.session import engine
from app.rag.search import hybrid_search


def show(rank: int | None) -> str:
    return str(rank) if rank is not None else "-"


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Hybrid search over the knowledge base.")
    parser.add_argument("query", nargs="+")
    parser.add_argument("--include-deprecated", action="store_true")
    args = parser.parse_args()
    query = " ".join(args.query)

    hits = await hybrid_search(query, include_deprecated=args.include_deprecated)
    print(f"query: {query}\n")
    print(f"{'score':<8}{'sem':<5}{'kw':<5}{'chunk':<31}{'status':<12}section")
    for hit in hits:
        print(f"{hit.score:<8.4f}{show(hit.semantic_rank):<5}{show(hit.keyword_rank):<5}"
              f"{hit.chunk_id:<31}{hit.status:<12}{hit.section}")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
