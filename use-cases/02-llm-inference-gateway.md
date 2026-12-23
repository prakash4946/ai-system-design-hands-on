# Use Case 2 — LLM Inference Gateway

**Prompt:** Design one internal gateway through which every product team calls
LLMs (multiple providers + self-hosted models), with routing, caching, rate
limits, budgets, and observability.

Labs: `labs/inference_batching.py`, `labs/rate_limiter_cache.py` ·
Background: [03-llm-serving-and-inference.md](../docs/03-llm-serving-and-inference.md)

## Requirements

Functional:
- OpenAI-compatible API; teams pick a *capability tier* (fast / balanced /
  frontier / embedding), not a vendor model name.
- Routing: cheapest model that meets the tier's quality bar; failover across
  providers; self-hosted pool for sensitive/high-volume traffic.
- Per-team API keys, rate limits (RPM + tokens/min), monthly budgets with alerts.
- Exact + semantic caching where the caller opts in; streaming everywhere.

Non-functional (assumptions):
- 200 peak QPS interactive + batch jobs overnight; p95 gateway overhead ≤ 30 ms
  (excluding model time); 99.9% gateway availability.
- Never-events: one team exhausting shared capacity; a budget overrun with no
  alert; prompts leaking across tenants via cache.

## Capacity estimation

- Peak tokens: 200 QPS × (800 in + 250 out) ≈ 210k tokens/sec.
- If 70% routes to small models, frontier-model load ≈ 60k tokens/sec —
  routing policy is a capacity decision, reviewed with cost dashboards.
- Cache: assume 25% exact/semantic hit rate on eligible traffic → ~25% of
  model spend avoided; measure false hits, not just hits.

## Architecture

```mermaid
flowchart LR
    TEAMS[Product teams] --> GW[Gateway<br/>auth · limits · budgets]
    GW --> CACHE[(Exact + semantic cache<br/>tenant-scoped)]
    GW --> ROUTER[Router<br/>tier → model pool]
    ROUTER --> SMALL[Small models<br/>self-hosted GPU pool]
    ROUTER --> LARGE[Frontier models<br/>provider APIs]
    ROUTER --> EMB[Embedding pool]
    GW --> METER[Metering · traces · cost ledger]
    METER --> BUDGET[Budget alerts · degradation]
    BUDGET -.-> ROUTER
```

## Deep dives

### Routing & cascades

Static rules first (task type, context length, data sensitivity → pool).
Then cascades for quality-sensitive paths: small model answers, a verifier/
confidence check gates it, failures escalate to the frontier model. Track
**quality and cost per route**; a route change is a product change and goes
through eval gates like a model change. Pin model versions per tier —
providers silently updating a model is a regression source; version bumps are
canaried with shadow traffic.

### Rate limiting & budgets (fairness)

Token bucket per team on both requests/min and tokens/min (lab implements the
algorithm). Budgets: soft alert at 80%, degradation at 100% (route to cheaper
tier, queue batch work) rather than hard failure for interactive traffic —
decided per team in advance, not during the incident. Global concurrency caps
per provider pool prevent one team's burst from starving everyone; excess
interactive traffic gets a fast 429 with retry-after, batch traffic queues.

### Caching without leaking

Cache key = hash(tenant, tier, model version, normalized prompt, params).
Semantic cache only for opted-in, non-personalized endpoints, high similarity
threshold, and sampled human review of hits. Any prompt containing PII or
per-user data is uncacheable by policy flag. Model version in the key makes
upgrades self-invalidating.

### Self-hosted pool serving

Continuous batching, prefix caching for shared system prompts, queue-aware
load balancing (route to least-loaded replica, not round-robin — request
sizes vary 20×). Autoscale on queue depth + tokens/sec with warm headroom;
GPU cold starts are minutes, so scale *before* the peak you can predict.
Separate interactive and batch pools: batch gets huge batches and spot GPUs,
interactive gets latency SLOs.

### Failure handling

Per-provider circuit breakers; timeouts sized to TTFT vs total generation
separately; retries only before first token is streamed (after that, surface
the partial answer + error). Failover order per tier is preconfigured and
game-day tested. Provider 429s feed back into routing weights automatically.

## Evals & observability

Per-request trace: team, tier, model+version, tokens, latency split
(queue/prefill/decode), cache status, cost. Dashboards: cost per successful
task by team/feature, route quality from sampled judges + product feedback,
cache hit/false-hit, provider error rates. Weekly route review: is the cheap
tier still passing its quality bar on current traffic?

## Trade-offs

- Gateway as single point of failure vs single point of control → multi-AZ,
  stateless gateway tier, config cached locally so control-plane outage does
  not stop traffic.
- Semantic cache savings vs wrong-answer risk → opt-in, threshold, monitoring.
- Self-hosted control/cost at volume vs provider elasticity → hybrid, with
  routing shifting the mix as volume and prices move.

## Scaling path

10× traffic → more gateway replicas (stateless), sharded metering writes,
regional gateways to cut latency and satisfy residency, larger self-hosted
share for predictable base load with providers absorbing peaks.
