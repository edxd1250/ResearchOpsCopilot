from __future__ import annotations
from typing import List, Dict
from docx import Document


def extract_docx_pages(docx_path: str) -> List[Dict[str, object]]:
    """
    Extract text from a DOCX. We treat the full document as a single page.

    Returns: [{"page": 1, "text": "..."}]
    """
    doc = Document(docx_path)
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    text = "\n".join(paragraphs)
    return [{"page": 1, "text": text}]

