# 02 — Capacity Estimation for AI Workloads

Estimation is a skill, not a guess. The goal is order-of-magnitude correctness
that exposes the bottleneck. Lab: `labs/capacity_estimator.py`.

## The four calculations

### 1. QPS

```
daily_requests = DAU × requests_per_user_per_day
avg_QPS  = daily_requests / 86,400
peak_QPS = avg_QPS × peak_factor        (typically 2–5×)
```

Example: 1M DAU × 5 questions/day = 5M/day ≈ **58 avg QPS, ~175 peak QPS**
at a 3× peak factor. That is a small API tier — the interesting sizing is tokens.

### 2. Tokens per second (the AI-specific one)

```
tokens_per_request = input_tokens + output_tokens
peak_tokens_per_sec = peak_QPS × tokens_per_request
```

Example: 175 QPS × (1,200 in + 300 out) = **262,500 tokens/sec** at peak.
If one GPU replica sustains ~3,000 output tokens/sec for your model (measure
yours — this varies 10× by model/hardware), output alone needs
175 × 300 / 3,000 ≈ **18 replicas**, before headroom. Add 30–50% headroom
for bursts, deploys, and a replica dying.

### 3. Storage

```
embedding_bytes = num_chunks × dimensions × bytes_per_dim
```

Example: 10M chunks × 1,536 dims × 4 bytes (float32) = **61 GB** raw vectors;
float16 halves it, int8 quantization quarters it (with recall cost).
Add index overhead (HNSW graph ≈ 1.2–2×), metadata, replicas (×2–3),
and the raw documents. Logs/traces often exceed the index: 5M requests/day ×
2 KB trace = 10 GB/day ≈ 3.6 TB/year before retention policy.

### 4. Cost

```
monthly_cost = tokens_per_month × price_per_token        (API models)
             or replicas × GPU_hourly × 730               (self-hosted)
cost_per_successful_task = total_cost / tasks_that_passed_evals
```

The last line is the honest one. A cheaper model that fails 20% of tasks and
triggers retries + human escalation can cost more per success than the
expensive model.

## Latency budgets

Split the target across hops, then check each hop is plausible:

| Hop | Budget (interactive RAG) |
|---|---|
| Gateway + auth | 20 ms |
| Query embedding | 30 ms |
| Vector + keyword retrieval | 80 ms |
| Re-ranking | 60 ms |
| LLM time-to-first-token | 400 ms |
| Streaming generation | rest, tokens/sec-bound |
| **Total to first token** | **~600 ms p95** |

If one hop cannot meet its budget, the design changes (cache it, shrink the
model, drop re-ranking for simple queries) — that is the point of the exercise.

## Numbers worth memorizing (orders of magnitude)

| Operation | Typical latency |
|---|---|
| Memory / cache hit | ~0.1–1 ms |
| SSD random read | ~0.1 ms |
| Same-region network round trip | ~0.5–2 ms |
| Cross-region round trip | ~50–150 ms |
| Vector search, 10M vectors (ANN) | ~5–50 ms |
| Embedding one short text (API) | ~20–80 ms |
| LLM time-to-first-token | ~200 ms – 2 s |
| LLM generation | ~20–100 tokens/sec per stream (model-dependent) |

Treat these as sanity checks, not promises; measure your stack.

## Common estimation mistakes

1. Sizing on average QPS, then melting at peak.
2. Counting requests but not tokens — prompt growth silently doubles cost.
3. Forgetting replicas, index overhead, and log retention in storage.
4. No headroom: running GPUs at 100% means queueing delay explodes (utilization
   near 1 makes latency nonlinear — see the batching lab).
5. Estimating build cost but not eval/observability cost (traces, judges, storage).
