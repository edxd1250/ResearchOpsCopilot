# Research Ops Copilot (Local‑First RAG)

A production‑style, local‑first RAG MVP with SQL metadata + vector store, page‑level citations, observability, and a small evaluation harness.

## Setup (macOS)

1) Start Postgres
```bash
docker compose up -d
```

2) Create tables (once)
```bash
psql postgresql://rocp:rocp_pw@localhost:5432/rocp_db -f db/schema.sql
```

3) Create a Python env + install deps
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional: set OpenAI key for embeddings + generation
```bash
export OPENAI_API_KEY=YOUR_KEY
```

## Ingest documents

```bash
python -m ingestion.ingest --paths SampleData/pdfs SampleData/docs
```

## Query (CLI)

```bash
python -m rag.query --query "What is this document about?"
```

## Evaluation

```bash
python -m evaluation.run_eval --eval_file evaluation/examples/eval_demo.jsonl
```

## Notes on Design

- **SQL for metadata & traceability:** `documents`, `ingestion_runs`, and `chunks` provide a durable audit trail and idempotency.
- **Vector DB for retrieval:** Chroma persists embeddings locally and stores chunk‑level metadata for filtering and citations.
- **Idempotency:** documents are de‑duplicated by `uri` + `file_hash`/`text_hash`; re‑ingest skips unchanged files.
- **Grounded answers:** output includes citations with doc title, uri, page number, and chunk id.
- **Confidence threshold:** if top score < threshold, the system refuses with “I don’t know.”

## 2–3 Minute Interview Walkthrough (script)

- I use **Postgres for metadata and lineage** because it gives strong idempotency and auditable ingestion runs.
- **Vector search is local‑first** with Chroma, storing embeddings keyed by chunk id and metadata for filtering.
- Ingestion is page‑bounded chunking so **citations are stable** and explainable.
- I log **structured events** for ingestion, retrieval, and generation to make debugging and evaluation easy.
- I added a **confidence gate** so the system refuses low‑confidence answers rather than hallucinating.
- There’s a lightweight **evaluation harness** to track hit rate, unknown rate, and a faithfulness proxy.

## Likely Interview Questions (with short answers)

- **Why SQL + Vector DB?** SQL handles metadata, versioning, and idempotency; the vector DB is optimized for similarity search.
- **Why page‑bounded chunking?** It stabilizes citations and reduces confusion when referencing sources.
- **How do you avoid duplicate ingestion?** Check `uri`, `file_hash`, and `text_hash`; skip unchanged files and reuse prior chunks.
- **How do you decide confidence threshold?** Start conservative (0.25 cosine similarity) and tune against eval results.
- **What happens when LLM isn’t configured?** The system still retrieves context and clearly reports that LLM is not configured.

