-- Authoritative structured fact & provenance store (strictly separate from semantic vector recall).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    uri_or_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    published_date TEXT,
    ingested_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS structured_facts (
    fact_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(source_id) ON DELETE RESTRICT,
    subject TEXT NOT NULL,
    predicate TEXT NOT NULL,
    object_value TEXT NOT NULL,
    epistemic_status TEXT NOT NULL CHECK (epistemic_status IN ('VERIFIED', 'STATISTICAL', 'ASSUMED', 'DISPUTED')),
    excerpt_locator TEXT NOT NULL,
    verified_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS retrieval_links (
    chunk_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(source_id) ON DELETE CASCADE,
    embedding_model TEXT NOT NULL,
    char_start INTEGER NOT NULL,
    char_end INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_facts_subject ON structured_facts(subject);
CREATE INDEX IF NOT EXISTS idx_facts_source ON structured_facts(source_id);
