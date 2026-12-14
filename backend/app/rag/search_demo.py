import asyncio
import sys

from sqlalchemy import select

from app.db.session import SessionLocal, engine
from app.rag.embeddings import embed_query
from app.rag.models import KbChunk


async def main() -> None:
    query = " ".join(sys.argv[1:]) or "checkout is timing out for many customers"
    vector = await asyncio.to_thread(embed_query, query)
    distance = KbChunk.embedding.cosine_distance(vector).label("distance")

    async with SessionLocal() as session:
        rows = await session.execute(
            select(KbChunk.chunk_id, KbChunk.status, KbChunk.section, distance)
            .order_by(distance)
            .limit(5)
        )
        print(f"query: {query}\n")
        for chunk_id, status, section, dist in rows:
            print(f"{1 - dist:.3f}  {chunk_id:<30} {status:<11} {section}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())