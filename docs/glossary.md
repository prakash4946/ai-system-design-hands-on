# Glossary

Plain-word definitions for every term used in this repo.

- **ANN (approximate nearest neighbours)** — fast vector search that trades a
  little recall for a lot of speed (HNSW, IVF).
- **Backpressure** — a consumer signalling producers to slow down instead of
  silently falling behind.
- **Batching (continuous)** — joining/leaving requests in a GPU batch at every
  decode step, instead of waiting for a whole batch to finish.
- **Cache stampede** — many requests recomputing the same expired cache entry
  at once.
- **Chunking** — splitting documents into retrievable pieces for RAG.
- **Circuit breaker** — stop calling a failing dependency for a while, fail fast.
- **Context window** — max tokens a model can attend to in one request.
- **Cross-encoder / re-ranker** — model that scores query+document together;
  slower and more accurate than embedding similarity.
- **Decode** — generating tokens one at a time after the prompt is processed.
- **Embedding** — a vector representing meaning; similar text → nearby vectors.
- **Groundedness / faithfulness** — every claim in the answer is supported by
  the retrieved sources.
- **Golden set** — curated eval cases with known-good expected behaviour.
- **Guardrails** — input/output checks (policy, PII, format) around a model.
- **HNSW** — graph-based ANN index; high recall, high memory.
- **Hybrid search** — combining keyword (BM25) and vector retrieval.
- **Idempotency** — repeating an operation has the same effect as doing it once.
- **IVF** — cluster vectors, search only the nearest clusters.
- **KV cache** — cached attention keys/values for previous tokens; saves
  recompute, costs GPU memory.
- **Little's Law** — concurrency = arrival rate × latency.
- **Load shedding** — deliberately rejecting low-priority work to protect the rest.
- **MRR / NDCG / recall@k** — ranking quality metrics; recall@k = fraction of
  relevant items found in the top k.
- **p95 latency** — 95% of requests are faster than this; the tail users feel.
- **Prefill** — processing the prompt to build the KV cache before generation.
- **Prompt injection** — untrusted text trying to act as instructions to the model.
- **QPS** — queries (requests) per second.
- **Quantization** — storing weights/vectors in fewer bits (int8/int4) for
  speed and memory, with some quality cost.
- **RAG** — retrieval-augmented generation: retrieve text, then generate from it.
- **Rate limiting (token bucket)** — tokens refill at a fixed rate; requests
  spend them; burst size = bucket capacity.
- **Semantic cache** — cache keyed by meaning (embedding similarity), not exact text.
- **Sharding** — splitting data across nodes; **replication** — copying it.
- **TTFT** — time to first token; the latency streaming users actually feel.
- **Verifier** — an independent check (tests, rules, another model) that gates
  an agent's output or action.
