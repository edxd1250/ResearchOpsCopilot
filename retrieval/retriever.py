from __future__ import annotations
from typing import Any, Dict, List, Optional
import time

from configs.logging import get_logger, log_event
from configs.settings import RETRIEVAL_K
from retrieval.embeddings import get_embedder
from retrieval.vector_store import VectorStore

logger = get_logger(__name__)


def retrieve(query: str, k: int = RETRIEVAL_K, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    embedder = get_embedder()
    vector_store = VectorStore()

    t0 = time.perf_counter()
    query_emb = embedder.embed([query])
    res = vector_store.query(query_emb, k=k, where=filters)
    latency_ms = int((time.perf_counter() - t0) * 1000)

    results: List[Dict[str, Any]] = []
    if res.get("ids"):
        ids = res["ids"][0]
        docs = res["documents"][0]
        metas = res["metadatas"][0]
        dists = res["distances"][0]
        for chunk_id, text, meta, dist in zip(ids, docs, metas, dists):
            score = 1.0 - float(dist)
            results.append({
                "chunk_id": chunk_id,
                "text": text,
                "metadata": meta,
                "score": score,
            })

    log_event(
        logger,
        "retrieval",
        query=query,
        k=k,
        latency_ms=latency_ms,
        scores=[round(r["score"], 4) for r in results],
        chunk_ids=[r["chunk_id"] for r in results],
        filters=filters,
    )

    return results

