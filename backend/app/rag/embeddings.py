from functools import lru_cache
from pathlib import Path

from fastembed import TextEmbedding

from app.core.config import get_settings


@lru_cache
def _model() -> TextEmbedding:
    settings = get_settings()
    cache_dir = Path(settings.embedding_cache_dir).expanduser()
    return TextEmbedding(settings.embedding_model, cache_dir=str(cache_dir))


def embed_passages(texts: list[str]) -> list[list[float]]:
    """Embed document chunks."""
    return [vector.tolist() for vector in _model().passage_embed(texts)]


def embed_query(text: str) -> list[float]:
    """Embed a search question. Uses the model's query instruction."""
    return next(iter(_model().query_embed([text]))).tolist()



