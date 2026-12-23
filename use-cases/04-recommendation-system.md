# Use Case 4 — Recommendation System

**Prompt:** Design recommendations for a content/product feed: 100M users,
10M items, personalized home feed refreshed in near real time.

Lab: `labs/recommender.py`

## Requirements

Functional:
- For each user, return a ranked list of ~50 items per feed request.
- New items become recommendable within minutes; new users get sensible
  cold-start recommendations.
- Respect blocks, age gates, and policy filters — always, not as ranking hints.

Non-functional (assumptions):
- 20M DAU × 10 feed loads/day = 200M requests/day ≈ 2,300 avg QPS, ~7,000 peak.
- p95 ≤ 200 ms end to end. Availability 99.95% (feed must never be blank).
- Quality: measured by NDCG/recall offline, CTR + retention online — and
  guardrails on diversity and clickbait.

## The funnel (why it is shaped like this)

Scoring 10M items with a heavy model per request is impossible in 200 ms.
Every large recommender is a funnel:

```
10M items → retrieval (~1,000 candidates) → pre-ranking (~200)
          → ranking model (~50) → re-ranking/business rules → feed
```

Each stage is 10–50× cheaper per item than the next and must not lose the
good items (recall at each stage is measured, not assumed).

## Architecture

```mermaid
flowchart TB
    subgraph Offline / nearline
        EVENTS[User events<br/>clicks · views · purchases] --> FEAT[Feature pipelines]
        FEAT --> STORE[(Feature store<br/>offline + online)]
        EVENTS --> TRAIN[Training<br/>two-tower + ranker]
        TRAIN --> EMB[Item embeddings]
        EMB --> ANN[(ANN index)]
    end
    subgraph Online
        U[User] --> API[Feed API]
        API --> RET[Retrieval<br/>ANN + rules + fresh items]
        RET --> ANN
        RET --> RANK[Ranking model<br/>rich features]
        RANK --> STORE
        RANK --> RERANK[Re-rank<br/>diversity · policy · dedupe]
        RERANK --> U
    end
    EVENTS -.feedback.-> TRAIN
```

## Deep dives

### Retrieval: two-tower model + ANN

User tower and item tower produce embeddings; relevance ≈ dot product.
Item embeddings are precomputed and indexed (ANN); the user embedding is
computed per request (or cached and updated on events). Complement with
non-ML retrievers: trending, fresh items, followed creators, similar-to-last-
clicked. Multiple retrievers, merged and deduped, protect recall and diversity.

### Ranking: rich features, calibrated scores

Gradient-boosted trees or a deep network over user/item/context features
(history, freshness, author affinity, device, time). Predict multiple
objectives (click, dwell, purchase, hide/report) and combine with explicit
weights — the weights *are* product policy, versioned and reviewed.
Calibrate scores so thresholds and blends behave predictably.

### Features & training/serving skew

Online store serves the same feature definitions the trainer used offline
(point-in-time-correct joins for training data — features as they were at
event time, not as they are now). Skew between training and serving is the
classic silent quality killer; log served features and compare distributions.

### Cold start

- New user: onboarding picks, popularity by segment/locale, rapid adaptation
  from first interactions (nearline user embedding updates).
- New item: content-based embedding from text/image metadata so it is
  retrievable before it has engagement; exploration budget (small guaranteed
  impressions) to gather signal without flooding feeds.

### Feedback loops & exploration

The model shows what it believes; clicks confirm beliefs; rich items get
richer. Countermeasures: exploration (epsilon/bandit allocation), position-bias
correction in training (items shown higher get clicked more regardless of
quality), diversity re-ranking, and long-term holdouts measuring retention,
not just CTR.

## Failure modes

| Failure | Behaviour |
|---|---|
| Ranker down/slow | Serve retrieval order / cached feed; never blank |
| Feature store lag | Stale-feature flags; model trained to tolerate missing features |
| ANN index stale | Fresh-item retriever covers new content; rebuild cadence + delta index |
| Feedback loop spike (viral junk) | Policy filters + diversity caps + human review queue |

## Evals

Offline: recall@k per retriever, NDCG@50 for ranker, on time-split data
(train on past, test on future — random splits leak). Online: A/B tests with
retention and guardrail metrics, interleaving for sensitive ranking changes.
The lab implements retrieval + ranking with NDCG so the funnel mechanics and
metric are concrete on synthetic data.

## Trade-offs

- Latency vs model size: bigger ranker, fewer candidates scored.
- Personalization vs diversity/serendipity: re-ranking weights.
- Freshness vs cost: nearline feature updates for hot signals, batch for the rest.
- CTR vs long-term value: multi-objective weights + holdouts decide.

## Scaling path

Shard ANN by item partition with fan-out + merge; cache user embeddings and
even whole feeds for inactive users (invalidate on events); precompute
candidate sets for the head of the user distribution, compute live for the tail.
