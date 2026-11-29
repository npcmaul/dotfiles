# AI Agent Architecture Template (Local-First, Explicit Harness Loop)

Designed for research/production Python agents (e.g., Thesis Companion, Agentware orchestrators) running on a 15 GiB RAM / 4 GiB VRAM workstation.

## 1. Non-Negotiable Architecture Rules

1. **Explicit Harness Loop (No Black-Box Frameworks):** Control state transitions, tool execution, retry circuit breakers (`MAX_RETRIES=3`), and context compaction explicitly in plain Python.
2. **Strict Data Plane Split (SQLite Facts vs. Local Semantic Retrieval):**
   - **SQLite (`schema_facts.sql`):** Authoritative store for structured entities, citations, dates, metrics, claim status (`VERIFIED`/`ASSUMED`/`CONTRADICTED`), and exact source hashes. Never answer exact factual lookups from fuzzy embeddings alone.
   - **Local Semantic / Vector Index:** Strictly a recall helper returning candidate chunk IDs that must be joined back to verified SQLite source records before citation.
3. **Hardware Guardrails (15 GiB RAM / 4 GiB VRAM):**
   - Use remote API/CLI frontier models; never run local 7B+ LLMs alongside IDE/LSP sessions on 4 GiB VRAM.
   - Keep retrieval indexes file-backed (SQLite FTS5 / lightweight local embeddings) with zero always-on vector DB daemons.
4. **4-Layer Deterministic Evaluation (`eval_4layer_template.py`):**
   - **Layer 1 (Unit / Tool Contract):** Schema validation, fail-closed policy guard, SQLite CRUD invariants.
   - **Layer 2 (Trajectory / Action Order):** Exact sequence check (e.g., query SQLite facts before drafting claims; verify before handoff).
   - **Layer 3 (Grounding & Provenance):** Every cited claim maps to an existing `source_id` + non-empty `source_hash` in SQLite.
   - **Layer 4 (Budget & Envelope):** Token/cost cap, latency bound, and `retries <= 3`.
