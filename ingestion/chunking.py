from __future__ import annotations
from typing import List, Dict


def chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be > 0")
    if overlap < 0:
        raise ValueError("overlap must be >= 0")
    if overlap >= chunk_size:
        raise ValueError("overlap must be < chunk_size")

    chunks: List[str] = []
    start = 0
    n = len(text)

    while start < n:
        end = min(start + chunk_size, n)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end == n:
            break

        start = end - overlap  # key line: creates overlap

    return chunks


def chunk_pages(pages: List[Dict[str, object]], chunk_size: int, overlap: int) -> List[Dict[str, object]]:
    """
    pages: [{"page": 1, "text": "..."}, ...]
    returns: [{"chunk_index": 0, "page": 1, "text": "..."}, ...]
    """
    out: List[Dict[str, object]] = []
    chunk_index = 0

    for p in pages:
        page_num = int(p["page"])
        page_text = str(p["text"] or "")

        for c in chunk_text(page_text, chunk_size=chunk_size, overlap=overlap):
            out.append({"chunk_index": chunk_index, "page": page_num, "text": c})
            chunk_index += 1

    return out
