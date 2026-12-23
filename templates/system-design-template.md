# System Design: <name>

> Copy this file for every new design. Fill every section; "TBD" is a finding, not an answer.

## 1. Problem & requirements

- Users / scale:
- One successful task looks like:
- Functional requirements:
- Non-functional: latency (TTFT/total, p95), availability, quality bar, never-events
- Freshness:
- Cost ceiling:
- Constraints (privacy, residency, allowed models):

## 2. Capacity estimation

- DAU × requests/user/day = ___ req/day → avg QPS ___ , peak QPS ___
- Tokens/request (in/out): ___ → peak tokens/sec ___
- Storage: data ___ + embeddings ___ + index overhead ___ + logs ___ (× replicas)
- Monthly cost estimate; cost per successful task target:

## 3. API design

```http
POST /v1/...
```

- Streaming / async / sync, and why:
- Idempotency, versioning, error shapes:

## 4. Data model & stores

| Entity | Store | Why this store | Consistency | Retention |
|--------|-------|----------------|-------------|-----------|

## 5. Architecture

```mermaid
flowchart LR
    U[User] --> GW[Gateway] --> APP[Orchestrator] --> INF[Inference]
```

- Request path, step by step:
- Offline pipelines:
- Caches (key incl. tenant, TTL, invalidation):
- Queues (bounds, priorities, DLQ):

## 6. Deep dives

### 6.1 <hardest part>
### 6.2 <second hardest>
### 6.3 <third hardest>

## 7. Failure modes & degradation

| Component | Slow | Down | Wrong | Fallback |
|-----------|------|------|-------|----------|

- Timeouts / retries (backoff+jitter) / circuit breakers / load shedding:
- Degradation ladder:

## 8. Evals & observability

- Golden set, CI gates, online quality metrics, drift checks:
- Traces/logs/dashboards; quality SLOs; alerts:

## 9. Security & privacy

- AuthN/Z, tenant isolation, injection defences, PII/secrets handling, audit log:

## 10. Trade-offs & scaling path

- Key trade-offs and the metric that would flip each:
- What breaks first at 10×; next sharding/replication/caching step:
