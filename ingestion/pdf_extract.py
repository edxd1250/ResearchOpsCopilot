from __future__ import annotations
from typing import List, Dict
from pypdf import PdfReader


def extract_pdf_pages(pdf_path: str) -> List[Dict[str, object]]:
    """
    Extract text from each page of a PDF.

    Returns a list of dicts:
      [{"page": 1, "text": "..."}, ...]
    """
    reader = PdfReader(pdf_path)
    pages_out: List[Dict[str, object]] = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        # Normalize a bit: strip trailing whitespace, keep internal newlines for now
        pages_out.append({"page": i + 1, "text": text.strip()})

    return pages_out


if __name__ == "__main__":
    # Quick smoke test
    pdf = "/Users/edmond/github/ResearchOpsCopilot/SampleData/pdfs/plntphys00637-0142.pdf"
    pages = extract_pdf_pages(pdf)
    from ingestion.chunking import chunk_pages

    chunks = chunk_pages(pages, chunk_size=1200, overlap=200)
    print("chunks:", len(chunks))
    print("first chunk meta:", {k: chunks[0][k] for k in ("chunk_index", "page")})
    print(chunks[0]["text"][:500])
