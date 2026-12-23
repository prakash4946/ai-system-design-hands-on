# Use Case 1 — Enterprise RAG Search

**Prompt:** Design a system where employees ask questions over company documents
(wikis, tickets, PDFs, code docs) and get cited answers. Multiple tenants/
departments with different permissions. Documents update continuously.

Labs: `labs/rag_pipeline.py`, `labs/vector_search.py` ·
Background: [04-rag-and-vector-search.md](../docs/04-rag-and-vector-search.md)

## Requirements

Functional:
- Ask a question → streamed answer with citations to source chunks.
- Ingest from connectors (wiki, drive, tickets) with incremental updates/deletes.
- Respect per-document ACLs: a user only ever sees content they can access.
- Refuse (with a helpful message) when the docs do not contain the answer.

Non-functional (assumptions stated):
- 50k employees, 20 questions/user/day → 1M questions/day.
- p95 time-to-first-token ≤ 800 ms; full answer streamed.
- Freshness: document edits searchable within 5 minutes; deletes within 1 minute.
- Quality: groundedness ≥ 98%; retrieval recall@5 ≥ 0.90 on golden set.
- Never-event: cross-tenant / ACL-violating content in an answer or citation.

## Capacity estimation

- QPS: 1M/day ≈ 12 avg, ~40 peak (3.5× work-hours peak).
- Tokens: ~1,500 in (system + 5 chunks + question) + 300 out per question
  → peak ≈ 60k input + 12k output tokens/sec. Modest inference fleet or API.
- Corpus: 2M documents → ~20M chunks. Embeddings 20M × 1,536 × 2 bytes (fp16)
  ≈ 61 GB raw; with HNSW overhead + 2 replicas ≈ 250–350 GB across index nodes.
- Ingestion: 1% of corpus changes/day = 200k chunks/day re-embedded — trivial
  batch load, but latency-bound by the 5-minute freshness SLO, so streaming
  ingestion, not nightly batch.

Conclusion from the math: this is a **retrieval-quality and permissions**
problem, not a QPS problem. Spend design effort accordingly.

## API

```http
POST /v1/ask
{ "question": "...", "stream": true, "conversation_id": "..." }
→ streamed deltas, then { "citations": [{"doc_id","chunk_id","title","uri"}],
                          "usage": {...}, "refused": false }
```

Tenant/user identity comes from the auth token, never the request body.

## Architecture

```mermaid
flowchart TB
    subgraph Offline
        SRC[Connectors<br/>wiki · drive · tickets] --> ING[Ingestion workers<br/>parse · chunk · embed]
        ING --> IDX[(Vector index<br/>+ metadata/ACL)]
        ING --> KW[(Keyword index<br/>BM25)]
        SRC -.change events.-> ING
    end
    subgraph Online
        U[Employee] --> GW[Gateway<br/>auth · rate limit]
        GW --> ORCH[Orchestrator]
        ORCH --> CACHE[(Answer cache<br/>tenant+ACL-scoped)]
        ORCH --> RET[Hybrid retrieval<br/>ACL-filtered]
        RET --> IDX
        RET --> KW
        RET --> RR[Re-ranker]
        RR --> LLM[LLM generation<br/>citations required]
        LLM --> VER[Groundedness check]
        VER --> U
    end
    ORCH --> TRACE[Traces · evals · cost]
```

## Deep dives

### Permissions in retrieval, not after generation

Every chunk carries ACL metadata (tenant, groups). Retrieval applies the
user's ACL as a **pre-filter** inside both vector and keyword search, so
unauthorized chunks never enter the prompt. Post-filtering top-k is wrong
twice: it leaks through the model, and it starves results when top hits are
unauthorized. ACL changes propagate as metadata updates; a revocation must be
effective within the delete SLO (1 minute), so ACL sync is a streaming path,
not a batch job. Cache keys include tenant + ACL fingerprint — two users with
different access must never share a cached answer.

### Chunking & hybrid retrieval

Structure-aware chunking (headings, ~500 tokens, overlap), tables kept intact
with their headers. Hybrid BM25 + vector with reciprocal-rank fusion catches
both "error E-4021" (exact) and "why did the deploy fail" (semantic).
Re-rank top 50 → top 5 with a cross-encoder; this is the biggest quality lever
and costs ~60 ms of the latency budget.

### Grounded generation & refusal

Prompt contract: answer only from provided chunks, cite every claim, say
"I don't know" otherwise. Enforce mechanically: if top retrieval score is
below a tuned threshold, refuse before calling the LLM (saves cost too).
After generation, a groundedness check (claim → citation support) gates the
answer; failures fall back to an extractive answer (quoted chunks) or refusal.

### Freshness pipeline

Connectors emit change events → queue → parse/chunk/embed workers →
versioned upsert into indexes (old chunk versions tombstoned atomically).
Deletes take a priority lane. Read-your-writes for the editor: their session
queries with a version floor so they see their own edit immediately.

## Failure modes

| Failure | Behaviour |
|---|---|
| Vector index shard down | Serve keyword-only results, flag degraded mode |
| LLM provider timeout | Retry once with backoff → smaller model → extractive answer |
| Ingestion lag > SLO | Alert; UI shows "indexing delayed" instead of silent staleness |
| Poison document crashes parser | Dead-letter queue; document quarantined, rest flows |
| Cache stampede on hot question | Single-flight coalescing; stale-while-revalidate |

## Evals & observability

Golden set per department (question → relevant chunks, expected answer,
must-refuse cases, ACL canary cases that must return nothing). CI gates on
recall@5, groundedness, refusal precision. Online: citation click rate,
regeneration rate, refusal rate by department, cost per answered question.
Trace every request: retrieved chunk ids + scores, prompt, answer, verdict —
without this, quality complaints are un-debuggable.

## Trade-offs

- Re-ranking: +60 ms latency for large quality gain → keep, but skip for
  exact-match navigational queries.
- Bigger chunks: better context, worse precision + token cost → eval-tuned.
- Semantic cache: big savings on repeated questions, false-hit risk → high
  similarity threshold + ACL-scoped keys + false-hit monitoring.
- fp16 vs int8 vectors: memory halved again with int8, recall cost measured
  against exact search before adopting.

## Scaling path

10× corpus → shard index by tenant, fan-out with per-shard timeouts and
partial-result merging. 10× QPS → cache + inference replicas; retrieval
replicas for read scale. Embedding-model upgrade → dual-index shadow build,
compare recall on golden set, cut over, drop old index.
