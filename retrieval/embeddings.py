from __future__ import annotations
from typing import List
import os

from configs.settings import EMBEDDING_MODEL
from configs.logging import get_logger, log_event

logger = get_logger(__name__)


class Embedder:
    def __init__(self, name: str):
        self.name = name

    def embed(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError


class OpenAIEmbedder(Embedder):
    def __init__(self, model: str):
        super().__init__(name=model)
        from openai import OpenAI

        self._client = OpenAI()
        self._model = model

    def embed(self, texts: List[str]) -> List[List[float]]:
        resp = self._client.embeddings.create(model=self._model, input=texts)
        return [item.embedding for item in resp.data]


class SentenceTransformersEmbedder(Embedder):
    def __init__(self, model: str = "all-MiniLM-L6-v2"):
        super().__init__(name=model)
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model)

    def embed(self, texts: List[str]) -> List[List[float]]:
        return self._model.encode(texts, normalize_embeddings=True).tolist()


def get_embedder() -> Embedder:
    if os.getenv("OPENAI_API_KEY"):
        log_event(logger, "embedding_backend", backend="openai", model=EMBEDDING_MODEL)
        return OpenAIEmbedder(EMBEDDING_MODEL)

    try:
        log_event(logger, "embedding_backend", backend="sentence-transformers", model="all-MiniLM-L6-v2")
        return SentenceTransformersEmbedder()
    except Exception:
        log_event(logger, "embedding_backend_unavailable", backend="sentence-transformers")
        raise RuntimeError(
            "No embedding backend available. Set OPENAI_API_KEY or install sentence-transformers."
        )

