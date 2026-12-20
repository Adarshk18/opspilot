import argparse
import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path

import yaml
from sqlalchemy import select

from app.db.session import SessionLocal, engine
from app.rag.embeddings import embed_query
from app.rag.models import KbChunk
from app.rag.search import hybrid_search, search_knowledge

TOP_K = 3

# A pipeline takes a query and returns the (doc_id, status) of each result, best first.
Pipeline = Callable[[str], Awaitable[list[tuple[str, str]]]]


async def semantic_only(query: str) -> list[tuple[str, str]]:
    """The 5.2 baseline: embeddings only, no keyword search, no deprecated filter."""
    vector = await asyncio.to_thread(embed_query, query)
    async with SessionLocal() as session:
        rows = await session.execute(
            select(KbChunk.doc_id, KbChunk.status)
            .order_by(KbChunk.embedding.cosine_distance(vector))
            .limit(TOP_K)
        )
        return [(doc_id, status) for doc_id, status in rows]


async def hybrid(query: str) -> list[tuple[str, str]]:
    """5.3: semantic + keyword fused with RRF, deprecated filtered out."""
    return [(hit.doc_id, hit.status) for hit in await hybrid_search(query, limit=TOP_K)]


async def hybrid_reranked(query: str) -> list[tuple[str, str]]:
    """5.4: hybrid, then the cross-encoder reranker with its relevance threshold."""
    kept, _ = await search_knowledge(query, limit=TOP_K)
    return [(hit.doc_id, hit.status) for hit in kept]


PIPELINES: dict[str, Pipeline] = {
    "semantic": semantic_only,
    "hybrid": hybrid,
    "hybrid+rerank": hybrid_reranked,
}


def first_hit_rank(results: list[tuple[str, str]], expected: list[str]) -> int | None:
    for rank, (doc_id, _) in enumerate(results, start=1):
        if doc_id in expected:
            return rank
    return None


async def evaluate(
    name: str, pipeline: Pipeline, cases: list[dict]
) -> tuple[dict, list[str]]:
    hits = reciprocal_sum = positives = 0
    negatives_ok = negatives = 0
    deprecated_leaks = 0
    failures: list[str] = []

    for case in cases:
        results = await pipeline(case["query"])
        returned = [doc_id for doc_id, _ in results]
        deprecated_leaks += sum(1 for _, status in results if status == "deprecated")

        for banned in case.get("must_not", []):
            if banned in returned:
                failures.append(f"{case['id']}: returned banned document {banned}")

        if case["expected"]:
            positives += 1
            rank = first_hit_rank(results, case["expected"])
            if rank:
                hits += 1
                reciprocal_sum += 1 / rank
            else:
                failures.append(
                    f"{case['id']}: expected {case['expected']}, got {returned or 'nothing'}"
                )
        else:
            negatives += 1
            if not results:
                negatives_ok += 1
            else:
                failures.append(f"{case['id']}: expected nothing, got {returned}")

    metrics = {
        "pipeline": name,
        "hit@3": hits / positives if positives else 0.0,
        "mrr": reciprocal_sum / positives if positives else 0.0,
        "negatives_ok": negatives_ok / negatives if negatives else 0.0,
        "deprecated_leaks": deprecated_leaks,
    }
    return metrics, failures


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Measure retrieval quality on a fixed test set."
    )
    parser.add_argument("--cases", default="../evals/retrieval_cases.yaml")
    parser.add_argument("--show-failures", action="store_true")
    args = parser.parse_args()

    cases = yaml.safe_load(Path(args.cases).read_text(encoding="utf-8"))
    print(f"{len(cases)} cases\n")
    print(
        f"{'pipeline':<16}{'hit@3':>8}{'MRR':>8}{'negatives ok':>15}{'deprecated leaks':>19}"
    )

    all_failures: dict[str, list[str]] = {}
    for name, pipeline in PIPELINES.items():
        metrics, failures = await evaluate(name, pipeline, cases)
        all_failures[name] = failures
        print(
            f"{name:<16}{metrics['hit@3']:>8.0%}{metrics['mrr']:>8.2f}"
            f"{metrics['negatives_ok']:>15.0%}{metrics['deprecated_leaks']:>19}"
        )

    if args.show_failures:
        for name, failures in all_failures.items():
            print(f"\n{name} failures ({len(failures)}):")
            for line in failures:
                print(f"   {line}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
