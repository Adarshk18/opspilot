from functools import lru_cache
from pathlib import Path

from fastembed.rerank.cross_encoder import TextCrossEncoder

from app.core.config import get_settings


@lru_cache
def _model()-> TextCrossEncoder:
    settings = get_settings()
    cache_dir = Path(settings.embedding_cache_dir).expanduser()
    return TextCrossEncoder(settings.reranker_model, cache_dir=str(cache_dir))


def rerank_scores(query: str, texts: list[str]) -> list[float]:
    """Score how well each text answers the query. Higher is more relevant; Scores can be negative."""
    return [float(score) for score in _model().rerank(query, texts)]

