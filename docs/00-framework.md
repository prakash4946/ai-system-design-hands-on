# 00 — The AI System Design Framework

Use this order for every design, in an interview or on the job. Skipping steps
is how designs end up as box diagrams with no numbers and no failure story.

## Step 1 — Clarify the problem (5 min)

Separate **functional** requirements (what it does) from **non-functional**
(how well it must do it). For AI systems, always pin down:

- Who are the users, and what does one *successful task* look like?
- Read-heavy or write-heavy? Interactive (human waiting) or batch?
- Latency target: time-to-first-token and total response time, at p50 and p95.
- Quality bar: what error rate is tolerable? What must *never* happen
  (e.g. answer from another tenant's documents, execute unreviewed code)?
- Freshness: how stale can data/embeddings/features be — seconds, hours, days?
- Cost ceiling: per request, per user, per month.
- Constraints: data residency, privacy, which models/providers are allowed.

Write assumptions down. A design that states "assume 10M DAU, 5 queries/day"
is defensible; a silent guess is not.

## Step 2 — Capacity estimation (5 min)

Four numbers drive almost every decision:

1. **QPS** — average and peak (peak is usually 2–5× average).
2. **Tokens/sec** — input + output tokens per request × QPS. This, not QPS,
   sizes your GPU fleet and your API bill.
3. **Storage** — raw data, embeddings (vectors × dimensions × bytes), logs/traces.
4. **Bandwidth** — payload size × QPS, especially for streaming responses.

See [02-capacity-estimation.md](02-capacity-estimation.md) and run
`labs/capacity_estimator.py` until the arithmetic is automatic.

## Step 3 — API design (5 min)

Define the contract before the internals:

```http
POST /v1/ask
{ "tenant_id": "...", "question": "...", "stream": true, "idempotency_key": "..." }

200 OK  (streamed)
{ "answer_delta": "...", "citations": [...], "usage": {"input_tokens": 812, "output_tokens": 190} }
```

Decide: sync vs streaming vs async job, idempotency keys for retries,
pagination, versioning, and what errors look like (timeout ≠ empty answer).

## Step 4 — High-level architecture (10 min)

Draw the request path end to end. For AI apps the recurring boxes are:
gateway (auth, rate limit) → orchestrator (prompt assembly, tool calls, state)
→ cache → retrieval → inference → tools/sandbox → evals/observability.
Name the data store behind each box and say *why* that store fits the access
pattern (point lookup, vector similarity, append-only log, feature serving).

## Step 5 — Deep dives (15 min)

Pick the 2–3 hardest parts and go deep. In AI systems these are usually:

- **Retrieval quality** — chunking, hybrid search, re-ranking, permission filters.
- **Inference economics** — batching, KV cache, routing small vs large models.
- **Agent safety** — sandboxing, tool permissions, verification before action.
- **Freshness** — incremental indexing, feature pipelines, cache invalidation.
- **Evaluation** — golden sets, online metrics, drift and regression detection.

## Step 6 — Failure modes & scaling (5 min)

For each box: what if it is slow, down, or wrong?

- Timeouts everywhere; retries with exponential backoff + jitter, capped.
- Circuit breakers so one sick dependency does not cascade.
- Load shedding: reject low-priority work early instead of timing out everyone.
- Fallbacks: smaller model, cached answer, extractive answer, human handoff.
- Scaling path: what breaks first at 10×, and what you would shard/replicate.

## Step 7 — Trade-offs, stated out loud

Every choice trades something: latency vs quality (re-ranking), cost vs quality
(model routing), freshness vs cost (re-embedding), consistency vs availability.
A strong design names the trade-off and the metric that would change the decision.

## What makes AI system design different

| Classic systems | AI systems add |
|---|---|
| Deterministic outputs | Probabilistic outputs — quality is a distribution |
| CPU-bound scaling | GPU-bound, token-bound scaling |
| Cache invalidation | Embedding/model version invalidation |
| Uptime SLOs | Uptime **and** quality SLOs (groundedness, refusal rate) |
| Bad input → error | Bad input → prompt injection, data exfiltration attempts |
| Cost ≈ infra | Cost ≈ tokens + GPUs, varies per request by 100× |

Keep this table in mind; every use case in this repo revisits it.
