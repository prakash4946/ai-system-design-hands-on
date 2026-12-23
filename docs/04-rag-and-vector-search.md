# 04 — RAG & Vector Search Internals

Retrieval-augmented generation in one line: **find the right text, put it in
the prompt, make the model cite it, and refuse when it is not there.**
Labs: `labs/vector_search.py`, `labs/rag_pipeline.py`.

## Ingestion pipeline (offline)

```
source docs → parse → clean → chunk → embed → index (+ metadata)
```

- **Parsing** is where quality is quietly lost: tables, PDFs, scanned images,
  code blocks. Keep structure (headings, page numbers) as metadata — citations
  need it later.
- **Chunking**: split into retrievable units. Too small → context fragments;
  too big → diluted embeddings and wasted prompt tokens. Start ~300–800
  tokens with overlap, split on semantic boundaries (headings, paragraphs),
  and *measure* — chunk size is an eval-driven knob, not a constant.
- **Metadata** on every chunk: tenant, document id, version, permissions,
  timestamps, source URI. Retrieval filters on this; without it you cannot
  enforce access control or freshness.
- **Incremental updates**: document changed → re-chunk/re-embed only that
  document, atomically swap versions. Full re-indexing is the fallback, and
  an embedding-model change forces it — plan the migration (dual-index,
  shadow reads, cutover) before you need it.

## Embeddings

An embedding maps text to a vector where distance ≈ semantic similarity.
Choices that matter: dimension (storage/latency vs quality), domain fit
(code, legal, multilingual), and versioning — vectors from two models are
not comparable, ever. Normalize vectors and use cosine/dot-product
consistently; mixing metrics silently destroys recall.

## Vector search: exact vs ANN

- **Exact (brute force)**: compare against every vector. Perfect recall,
  O(N) per query. Fine to ~100k vectors; the lab shows where it stops being fine.
- **HNSW**: graph index, excellent recall/latency, memory-hungry, slower builds.
- **IVF**: cluster vectors, search only nearest clusters. Tunable
  recall/latency via `nprobe`; the lab implements a small IVF to make the
  recall-vs-speed trade-off visible.
- **Quantization (PQ/int8)**: compress vectors to fit more in RAM; recall cost.

Always report **recall@k against exact search** when tuning an ANN index.
"Fast" without recall is meaningless.

## Hybrid search & re-ranking

Vector search misses exact terms (error codes, names, SKUs); keyword search
(BM25) misses paraphrases. Production RAG usually runs **both**, merges with
reciprocal-rank fusion, then **re-ranks** the top ~50 with a cross-encoder
that reads query+chunk together. Re-ranking is the highest-leverage quality
step and adds latency — budget for it (see capacity doc).

## Query path (online)

```
question → rewrite/expand → embed → hybrid retrieve (permission-filtered)
        → re-rank → assemble context (dedupe, order, token budget)
        → generate with citations → verify groundedness → answer or refuse
```

- **Permission filtering must happen in retrieval**, not after generation.
  Filtering after the model has seen the text is not access control.
- **Context assembly**: cap total tokens, drop near-duplicate chunks, put the
  most relevant chunks where the model attends best, keep citation ids attached.
- **Refusal is a feature**: if retrieval scores are weak, "I don't have that
  in the docs" beats a fluent hallucination. Tune the threshold on evals.

## Evaluating RAG (two halves, separately)

- **Retrieval**: recall@k, MRR/NDCG on a golden set of question → relevant chunks.
- **Generation**: groundedness/faithfulness (does every claim trace to a
  citation?), answer correctness, refusal precision/recall.
- A generation fix cannot rescue bad retrieval, and vice versa — measure both
  or you will tune blind. The lab computes recall@k and groundedness on a
  small synthetic corpus so the mechanics are concrete.

## Freshness & consistency

Decide the staleness budget per source (support docs: minutes; code: on merge;
legal: immediate on publish). Deletes must propagate to the index *and* caches
— a deleted document that still answers questions is both a bug and a liability.
