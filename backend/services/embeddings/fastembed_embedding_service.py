import asyncio
import logging
from pathlib import Path

from backend.core.config import settings

logger = logging.getLogger(__name__)


class FastEmbedEmbeddingService:
    """Local embedding service using FastEmbed.

    FastEmbed uses ONNX Runtime and is much lighter for Docker builds than
    sentence-transformers + PyTorch. The default BGE small model produces
    384-dimensional vectors, which matches the MongoDB vector index.
    """

    def __init__(self) -> None:
        self._model = None

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return await asyncio.to_thread(self._embed_texts_sync, texts)

    async def embed_query(self, query: str) -> list[float]:
        vectors = await self.embed_texts([query])
        return vectors[0]

    async def warmup(self) -> None:
        await self.embed_query("warm up")

    def _embed_texts_sync(self, texts: list[str]) -> list[list[float]]:
        model = self._get_model()
        return [vector.tolist() for vector in model.embed(texts)]

    def _get_model(self):
        if self._model is not None:
            return self._model

        try:
            from fastembed import TextEmbedding
        except ImportError as exc:
            raise RuntimeError("Install fastembed to generate local embeddings.") from exc

        cache_dir = Path(settings.embedding_cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        logger.info(
            "embedding.model.loading",
            extra={"model_name": settings.embedding_model, "cache_dir": str(cache_dir)},
        )
        self._model = TextEmbedding(
            model_name=settings.embedding_model,
            cache_dir=str(cache_dir),
            threads=2,
            lazy_load=False,
        )
        logger.info("embedding.model.loaded")
        return self._model
