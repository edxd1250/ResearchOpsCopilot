from __future__ import annotations
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

CHUNK_SIZE = int(os.getenv("ROCP_CHUNK_SIZE", "1200"))
CHUNK_OVERLAP = int(os.getenv("ROCP_CHUNK_OVERLAP", "200"))

EMBEDDING_MODEL = os.getenv("ROCP_EMBEDDING_MODEL", "text-embedding-3-small")

VECTOR_DB_DIR = os.getenv("ROCP_VECTOR_DB_DIR", str(PROJECT_ROOT / "vectorstore"))
VECTOR_COLLECTION = os.getenv("ROCP_VECTOR_COLLECTION", "rocp_chunks")

RETRIEVAL_K = int(os.getenv("ROCP_RETRIEVAL_K", "5"))
CONFIDENCE_THRESHOLD = float(os.getenv("ROCP_CONFIDENCE_THRESHOLD", "0.25"))

LOG_LEVEL = os.getenv("ROCP_LOG_LEVEL", "INFO")

LLM_MODEL = os.getenv("ROCP_LLM_MODEL", "gpt-4o-mini")

