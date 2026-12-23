# 01 — Foundations: Scaling, Caching, Queues, Consistency

The classic building blocks, explained through AI workloads. Labs:
`labs/rate_limiter_cache.py` and `labs/queue_backpressure.py`.

## Vertical vs horizontal scaling

- **Vertical** (bigger machine): simple, hard ceiling. A bigger GPU fits a
  bigger model — sometimes the only option for a single model replica.
- **Horizontal** (more machines): needs stateless services or sharded state.
  API/orchestrator tiers scale horizontally easily; inference scales by adding
  replicas behind a load balancer; a vector index scales by sharding.

Rule of thumb: make everything stateless except the stores designed to hold
state, then horizontal scaling is mostly a load-balancer problem.

## Load balancing

- **Round-robin / least-connections** for uniform requests.
- AI requests are *not* uniform: a 200-token answer and a 4,000-token answer
  differ 20× in GPU time. Prefer **least-loaded / queue-aware** routing for
  inference, and route by model/size class (small model pool vs large).
- **Sticky sessions** only when state truly lives on the server (e.g. a warm
  KV-cache prefix); otherwise they fight balancing.

## Caching — the cheapest latency and cost cut

| Cache | Key | Wins | Risks |
|---|---|---|---|
| Exact-match response cache | hash(prompt + model + params) | Repeated identical queries | Stale answers; tenant leakage if key omits tenant |
| Semantic cache | embedding similarity ≥ threshold | Paraphrased repeats | False hits — a similar question with a different answer |
| Prefix / KV cache | shared prompt prefix | System prompts, few-shot, RAG context reuse | Memory pressure on GPU |
| Retrieval cache | query → top-k doc ids | Hot queries | Index updates make it stale |
| CDN / edge | static assets, model files | Bandwidth, latency | Invalidation delay |

Design rules:

1. **Tenant and permission scope belong in the key.** A cache that ignores
   permissions is a data-leak with good latency.
2. Every entry needs a **TTL and an invalidation story** (document updated →
   purge its chunks; model upgraded → bump cache namespace).
3. Measure **hit rate and false-hit rate** separately. A semantic cache with
   40% hits and 3% wrong answers may be a net loss.
4. Cache stampede: when a hot key expires, 1,000 requests recompute it at once.
   Fix with request coalescing / single-flight and stale-while-revalidate.

The lab implements an LRU + TTL cache and a token-bucket rate limiter; run it
and watch hit rate vs TTL.

## Queues and backpressure

Queues decouple producers from consumers and absorb bursts — ingestion
pipelines, embedding jobs, agent tasks, batch inference.

- **Bounded queues** are a feature: an unbounded queue just moves the failure
  to memory and latency. When full, choose: block, drop, or shed by priority.
- **Backpressure** = the consumer signals "slow down" instead of silently
  falling behind. Without it, queueing delay destroys p95 while dashboards
  still show "processing".
- **At-least-once delivery** is the practical default: consumers must be
  idempotent (dedupe by job id / idempotency key), because redelivery happens.
- **Dead-letter queues** quarantine poison messages (the document that crashes
  the parser) so they do not block the line forever.
- Priority lanes: interactive requests must never wait behind a bulk re-embed.

Little's Law ties it together: `concurrency = arrival_rate × latency`.
If 100 req/s arrive and each takes 2 s, you need ~200 in flight — size worker
pools and queue depths from this, not from vibes. The queue lab simulates
load shedding and shows why rejecting early beats timing out late.

## Rate limiting

Protects downstream capacity (especially GPU/API budgets) and enforces fairness
between tenants. Token bucket is the standard algorithm: tokens refill at a
fixed rate, each request spends tokens; burst capacity = bucket size.
For AI APIs, limit on **tokens per minute** as well as requests per minute —
one tenant sending 100k-token prompts is not "one request".

## Consistency models

- **Strong consistency**: every read sees the latest write. Needed for
  permissions, billing, "delete my data" — expensive at scale.
- **Eventual consistency**: replicas converge soon. Fine for embeddings,
  search indexes, analytics — *if* you design for the staleness window
  (e.g. a just-uploaded document may take 30 s to become searchable; say so
  in the UI instead of pretending otherwise).
- **Read-your-writes**: the uploader sees their own document immediately,
  others may lag. Often the right middle ground for RAG ingestion.

Ask for each data type: *what breaks if this is 60 seconds stale?* If the
answer is "a security incident", it is strongly consistent. If "a slightly
old search result", eventual is fine and much cheaper.

## Sharding and replication

- **Replication** = copies for availability/read scale. **Sharding** = split
  data across nodes for write/storage scale.
- Vector indexes shard by tenant or by vector partition; queries fan out to
  shards and merge top-k — fan-out adds tail latency, so shard count is a
  latency decision too.
- Hot partitions (one huge tenant) need their own shard or rate limits.

## The tail-latency problem

p95/p99, not averages, decide user experience. Fan-out makes tails worse:
if one shard is slow 1% of the time and you query 20 shards, ~18% of requests
hit a slow shard. Mitigations: hedged requests, per-shard timeouts with
partial results, and keeping fan-out small.
