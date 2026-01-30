from pathlib import Path
import hashlib
from psycopg import sql

from db.db import get_conn
from ingestion.pdf_extract import extract_pdf_pages
from ingestion.chunking import chunk_pages


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def ingest_pdf_to_db(
    pdf_path: str,
    chunk_size: int = 1200,
    overlap: int = 200,
):
    pdf_path = Path(pdf_path)
    uri = f"pdfs/{pdf_path.name}"

    # 1) read file bytes + hash
    file_bytes = pdf_path.read_bytes()
    file_hash = sha256_bytes(file_bytes)

    # 2) extract pages + text hash
    pages = extract_pdf_pages(str(pdf_path))
    full_text = "\n".join(p["text"] for p in pages)
    text_hash = sha256_text(full_text)

    with get_conn() as conn:
        with conn.cursor() as cur:
            # TODO: insert document
            # TODO: insert ingestion_run
            # TODO: insert chunks
            pass