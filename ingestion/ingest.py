from __future__ import annotations
import argparse
import json
import os
import time
from pathlib import Path
from typing import Iterable, List, Dict, Any, Optional
from uuid import uuid4
import importlib.metadata

from psycopg import sql

from configs.logging import get_logger, log_event
from configs.settings import CHUNK_SIZE, CHUNK_OVERLAP, EMBEDDING_MODEL
from db.db import get_conn
from ingestion.hash_utils import sha256_bytes, sha256_text
from ingestion.pdf_extract import extract_pdf_pages
from ingestion.docx_extract import extract_docx_pages
from ingestion.chunking import chunk_pages
from retrieval.embeddings import get_embedder
from retrieval.vector_store import VectorStore

logger = get_logger(__name__)


def detect_source_type(path: Path) -> Optional[str]:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return "pdf"
    if ext == ".docx":
        return "docx"
    return None


def parser_versions() -> str:
    versions = {
        "pypdf": importlib.metadata.version("pypdf"),
        "python-docx": importlib.metadata.version("python-docx"),
    }
    return json.dumps(versions, ensure_ascii=True)


def normalize_uri(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except Exception:
        return str(path.resolve())


def iter_files(paths: Iterable[str]) -> List[Path]:
    files: List[Path] = []
    for p in paths:
        path = Path(p)
        if path.is_dir():
            for ext in ("*.pdf", "*.docx"):
                files.extend(path.rglob(ext))
        else:
            files.append(path)
    return files


def ingest_files(paths: Iterable[str], chunk_size: int, overlap: int) -> None:
    files = [p for p in iter_files(paths) if detect_source_type(p)]
    if not files:
        raise SystemExit("No supported files found (.pdf/.docx).")

    embedder = get_embedder()
    vector_store = VectorStore()

    conn = get_conn()
    try:
        ingestion_run_id = str(uuid4())
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO ingestion_runs (id, status, chunk_size, chunk_overlap, embedding_model, parser_versions)
                VALUES (%s, 'running', %s, %s, %s, %s)
                """,
                (ingestion_run_id, chunk_size, overlap, embedder.name, parser_versions()),
            )
        conn.commit()

        run_start = time.perf_counter()
        total_chunks = 0
        ingested_files = 0

        for path in files:
            source_type = detect_source_type(path)
            if not source_type:
                continue

            t0 = time.perf_counter()
            uri = normalize_uri(path)
            title = path.stem
            file_bytes = path.read_bytes()
            file_hash = sha256_bytes(file_bytes)

            if source_type == "pdf":
                pages = extract_pdf_pages(str(path))
            else:
                pages = extract_docx_pages(str(path))

            full_text = "\n".join(p["text"] for p in pages)
            text_hash = sha256_text(full_text)

            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, file_hash, text_hash FROM documents WHERE uri = %s",
                    (uri,),
                )
                row = cur.fetchone()

            document_id: Optional[str] = None
            needs_reindex = True

            if row:
                document_id, existing_file_hash, existing_text_hash = row
                if existing_file_hash == file_hash and existing_text_hash == text_hash:
                    needs_reindex = False
                else:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE documents
                            SET file_hash = %s, text_hash = %s, title = %s, source_type = %s
                            WHERE id = %s
                            """,
                            (file_hash, text_hash, title, source_type, document_id),
                        )
                        cur.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))
                    conn.commit()
                    vector_store.delete_by_document_id(str(document_id))
            else:
                document_id = str(uuid4())
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO documents (id, source_type, uri, title, file_hash, text_hash)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (document_id, source_type, uri, title, file_hash, text_hash),
                    )
                conn.commit()

            if not needs_reindex:
                log_event(logger, "ingestion_skip", uri=uri, document_id=str(document_id))
                continue

            chunks = chunk_pages(pages, chunk_size=chunk_size, overlap=overlap)
            chunk_ids: List[str] = []
            chunk_texts: List[str] = []
            metadatas: List[Dict[str, Any]] = []

            with conn.cursor() as cur:
                for c in chunks:
                    chunk_id = str(uuid4())
                    chunk_text = c["text"]
                    chunk_hash = sha256_text(chunk_text)
                    cur.execute(
                        """
                        INSERT INTO chunks (id, document_id, ingestion_run_id, chunk_index, source_page, text, text_hash)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            chunk_id,
                            document_id,
                            ingestion_run_id,
                            int(c["chunk_index"]),
                            int(c["page"]),
                            chunk_text,
                            chunk_hash,
                        ),
                    )
                    chunk_ids.append(chunk_id)
                    chunk_texts.append(chunk_text)
                    metadatas.append(
                        {
                            "document_id": str(document_id),
                            "uri": uri,
                            "title": title,
                            "page": int(c["page"]),
                            "chunk_index": int(c["chunk_index"]),
                            "ingestion_run_id": ingestion_run_id,
                        }
                    )
            conn.commit()

            embeddings = embedder.embed(chunk_texts)
            vector_store.upsert_chunks(chunk_ids, embeddings, chunk_texts, metadatas)

            duration_ms = int((time.perf_counter() - t0) * 1000)
            total_chunks += len(chunk_ids)
            ingested_files += 1

            log_event(
                logger,
                "ingestion_file",
                uri=uri,
                document_id=str(document_id),
                chunks=len(chunk_ids),
                duration_ms=duration_ms,
            )

        run_duration_ms = int((time.perf_counter() - run_start) * 1000)
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ingestion_runs
                SET status = 'success', finished_at = now()
                WHERE id = %s
                """,
                (ingestion_run_id,),
            )
        conn.commit()

        log_event(
            logger,
            "ingestion_complete",
            ingestion_run_id=ingestion_run_id,
            files=ingested_files,
            chunks=total_chunks,
            duration_ms=run_duration_ms,
        )

    except Exception as exc:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE ingestion_runs
                SET status = 'failed', finished_at = now()
                WHERE id = %s
                """,
                (ingestion_run_id,),
            )
        conn.commit()
        log_event(logger, "ingestion_failed", error=str(exc))
        raise
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest documents into Research Ops Copilot")
    parser.add_argument("--paths", nargs="+", required=True, help="Files or directories to ingest")
    parser.add_argument("--chunk-size", type=int, default=CHUNK_SIZE)
    parser.add_argument("--overlap", type=int, default=CHUNK_OVERLAP)
    args = parser.parse_args()

    ingest_files(args.paths, args.chunk_size, args.overlap)


if __name__ == "__main__":
    main()

