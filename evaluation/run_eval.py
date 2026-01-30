from __future__ import annotations
import argparse
import csv
import json
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from configs.logging import get_logger, log_event
from configs.settings import CONFIDENCE_THRESHOLD, RETRIEVAL_K
from retrieval.retriever import retrieve

logger = get_logger(__name__)


def load_eval_file(path: Path) -> List[Dict[str, Any]]:
    if path.suffix.lower() == ".jsonl":
        rows = []
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
        return rows

    if path.suffix.lower() == ".csv":
        with path.open(newline="") as f:
            reader = csv.DictReader(f)
            return list(reader)

    raise ValueError("Unsupported eval file type. Use .jsonl or .csv")


def normalize_must_contain(row: Dict[str, Any]) -> List[str]:
    mc = row.get("must_contain")
    if not mc:
        return []
    if isinstance(mc, list):
        return [str(x) for x in mc if str(x).strip()]
    if isinstance(mc, str):
        return [x.strip() for x in mc.split("|") if x.strip()]
    return []


def match_gold(result: Dict[str, Any], gold_uri: Optional[str], gold_page: Optional[str]) -> bool:
    meta = result.get("metadata", {})
    if gold_uri and str(meta.get("uri")) != str(gold_uri):
        return False
    if gold_page:
        return str(meta.get("page")) == str(gold_page)
    return True


def run_eval(eval_rows: Iterable[Dict[str, Any]], k: int, threshold: float) -> Dict[str, Any]:
    total = 0
    hits = 0
    unknowns = 0
    faith_ok = 0
    total_with_faith = 0
    latencies_ms: List[int] = []

    for row in eval_rows:
        total += 1
        q = row.get("question") or row.get("query")
        gold_uri = row.get("gold_uri") or (row.get("gold") or {}).get("uri")
        gold_page = row.get("gold_page") or (row.get("gold") or {}).get("page")
        must_contain = normalize_must_contain(row)

        t0 = time.perf_counter()
        results = retrieve(q, k=k)
        latencies_ms.append(int((time.perf_counter() - t0) * 1000))

        top_score = results[0]["score"] if results else 0.0
        if not results or top_score < threshold:
            unknowns += 1

        if gold_uri:
            if any(match_gold(r, gold_uri, gold_page) for r in results):
                hits += 1

        if must_contain:
            total_with_faith += 1
            combined_text = "\n".join(r["text"] for r in results).lower()
            if all(s.lower() in combined_text for s in must_contain):
                faith_ok += 1

    avg_latency = int(sum(latencies_ms) / len(latencies_ms)) if latencies_ms else 0

    return {
        "total": total,
        "retrieval_hit_rate": round(hits / total, 3) if total else 0.0,
        "unknown_rate": round(unknowns / total, 3) if total else 0.0,
        "faithfulness_proxy_rate": round(faith_ok / total_with_faith, 3) if total_with_faith else None,
        "avg_retrieval_latency_ms": avg_latency,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RAG evaluation")
    parser.add_argument("--eval_file", required=True)
    parser.add_argument("-k", type=int, default=RETRIEVAL_K)
    parser.add_argument("--confidence-threshold", type=float, default=CONFIDENCE_THRESHOLD)
    args = parser.parse_args()

    rows = load_eval_file(Path(args.eval_file))
    report = run_eval(rows, args.k, args.confidence_threshold)

    log_event(logger, "evaluation_report", **report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

