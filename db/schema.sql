CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE documents( 
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_type TEXT NOT NULL CHECK (source_type IN ('pdf', 'docx')),
    uri TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    file_hash TEXT NOT NULL,
    text_hash TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()

);

CREATE TABLE ingestion_runs(
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL CHECK (status IN ('running','success','failed')),
    chunk_size INT NOT NULL,
    chunk_overlap INT NOT NULL,
    embedding_model TEXT NOT NULL,
    parser_versions TEXT NOT NULL
);

CREATE TABLE chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id),
    ingestion_run_id UUID NOT NULL REFERENCES ingestion_runs(id),
    chunk_index INT NOT NULL,
    source_page INT,
    text TEXT NOT NULL,
    text_hash TEXT NOT NULL
);
