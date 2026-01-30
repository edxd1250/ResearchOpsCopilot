from __future__ import annotations
import argparse
from typing import List, Dict, Any

from configs.settings import RETRIEVAL_K, CONFIDENCE_THRESHOLD
from configs.logging import get_logger, log_event
from retrieval.retriever import retrieve
from rag.llm import LLMClient

logger = get_logger(__name__)


def format_citations(contexts: List[Dict[str, Any]]) -> str:
    lines = []
    for c in contexts:
        meta = c["metadata"]
        lines.append(
            f"- {meta.get('title')} | {meta.get('uri')} | page {meta.get('page')} | chunk {c['chunk_id']}"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Query Research Ops Copilot")
    parser.add_argument("--query", required=True)
    parser.add_argument("-k", type=int, default=RETRIEVAL_K)
    parser.add_argument("--confidence-threshold", type=float, default=CONFIDENCE_THRESHOLD)
    args = parser.parse_args()

    results = retrieve(args.query, k=args.k)
    top_score = results[0]["score"] if results else 0.0

    log_event(logger, "rag_query", query=args.query, top_score=top_score, k=args.k)

    if not results or top_score < args.confidence_threshold:
        print("I don't know. Retrieved context was insufficient.")
        if results:
            print("\nCitations:\n" + format_citations(results))
        return

    llm = LLMClient()
    resp = llm.generate(args.query, results)
    print(resp["text"])
    print("\nCitations:\n" + format_citations(results))


if __name__ == "__main__":
    main()

