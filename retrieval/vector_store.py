from __future__ import annotations
from typing import Dict, Iterable, List, Optional, Any

import chromadb

from configs.settings import VECTOR_DB_DIR, VECTOR_COLLECTION
from configs.logging import get_logger, log_event

logger = get_logger(__name__)


class VectorStore:
    def __init__(self, path: str = VECTOR_DB_DIR, collection: str = VECTOR_COLLECTION):
        self._client = chromadb.PersistentClient(path=path)
        self._collection = self._client.get_or_create_collection(
            name=collection,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(self, ids: List[str], embeddings: List[List[float]], documents: List[str], metadatas: List[Dict[str, Any]]) -> None:
        if not ids:
            return
        self._collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)
        log_event(logger, "vector_upsert", count=len(ids))

    def delete_by_document_id(self, document_id: str) -> None:
        self._collection.delete(where={"document_id": document_id})
        log_event(logger, "vector_delete", document_id=document_id)

    def query(
        self,
        query_embeddings: List[List[float]],
        k: int,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self._collection.query(
            query_embeddings=query_embeddings,
            n_results=k,
            where=where,
            include=["documents", "metadatas", "distances", "ids"],
        )

