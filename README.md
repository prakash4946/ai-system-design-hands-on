# AI System Design — Hands-On

**Prakash, AI Engineer — Agent Engineering & Sandbox Optimization**

A hands-on, build-in-public repo for learning **system design for AI applications**:
not just diagrams, but detailed explanations, capacity math, trade-offs, failure
modes, evals, cost thinking, and runnable Python labs you can break and fix.

> Classic system design asks: *can it handle 10M users?*
> AI system design also asks: *can it handle 10M tokens, GPU queues, stale
> embeddings, hallucinations, tool failures, and a model that changed last night?*

---

## How to use this repo

Each topic follows the same loop:

1. **Read** the detailed explanation (`docs/` or `use-cases/`).
2. **Run** the matching lab (`labs/`) — pure Python 3.10+ standard library, no installs.
3. **Break it** — change a parameter (batch size, cache TTL, chunk size, queue depth)
   and watch latency / recall / cost move.
4. **Explain it back** using the template in `templates/system-design-template.md`.
   If you cannot fill every section, that is the part to re-read.

```bash
git clone https://github.com/prakash4946/ai-system-design-hands-on.git
cd ai-system-design-hands-on
python3 labs/capacity_estimator.py
python3 labs/inference_batching.py
python3 -m unittest discover -s tests -v
```

All labs use **synthetic, labelled data** and small-scale simulations. They teach
the mechanism faithfully; each lab notes what changes at production scale.

---

## Roadmap

### Phase 1 — Foundations (start here)

| # | Topic | Doc | Lab |
|---|-------|-----|-----|
| 0 | The AI system design framework | [docs/00-framework.md](docs/00-framework.md) | — |
| 1 | Scaling, caching, queues, consistency | [docs/01-foundations.md](docs/01-foundations.md) | `labs/rate_limiter_cache.py`, `labs/queue_backpressure.py` |
| 2 | Capacity estimation for AI workloads | [docs/02-capacity-estimation.md](docs/02-capacity-estimation.md) | `labs/capacity_estimator.py` |
| 3 | LLM serving & inference optimization | [docs/03-llm-serving-and-inference.md](docs/03-llm-serving-and-inference.md) | `labs/inference_batching.py` |
| 4 | RAG & vector search internals | [docs/04-rag-and-vector-search.md](docs/04-rag-and-vector-search.md) | `labs/vector_search.py`, `labs/rag_pipeline.py` |
| 5 | Agents, tools & sandboxes | [docs/05-agents-tools-and-sandboxes.md](docs/05-agents-tools-and-sandboxes.md) | `labs/queue_backpressure.py` |
| 6 | Evals, observability & cost | [docs/06-evals-observability-cost.md](docs/06-evals-observability-cost.md) | `labs/rag_pipeline.py` (eval section) |

### Phase 2 — Use cases (detailed designs)

| # | Use case | The hard part it teaches |
|---|----------|--------------------------|
| 1 | [Enterprise RAG search](use-cases/01-enterprise-rag-search.md) | Permissions, freshness, grounded answers, retrieval evals |
| 2 | [LLM inference gateway](use-cases/02-llm-inference-gateway.md) | Routing, caching, batching, rate limits, multi-model cost |
| 3 | [AI coding agent + sandbox](use-cases/03-ai-coding-agent-sandbox.md) | Tool safety, isolation, verification loops, state |
| 4 | [Recommendation system](use-cases/04-recommendation-system.md) | Retrieval → ranking funnel, features, feedback loops |
| 5 | [Real-time fraud detection](use-cases/05-realtime-fraud-detection.md) | Streaming features, latency budgets, precision/recall |
| 6 | [Support-ticket AI](use-cases/06-support-ticket-ai.md) | Classification + RAG + human handoff, guardrails |

### Phase 3 — Next (queued)

- Voice AI agent (streaming ASR → LLM → TTS, barge-in, latency budget)
- Semantic search at web scale (sharding, ANN indexes, re-ranking)
- Multi-agent research system (planner/worker/verifier, shared state)
- ML feature store & training/serving skew
- Model deployment: canary, shadow, rollback for models
- Computer-use agent infrastructure

### Reference

- [Glossary](docs/glossary.md) — every term used here, in plain words
- [Interview checklist](docs/interview-checklist.md) — the 45-minute walkthrough
- [Design template](templates/system-design-template.md) — copy for any new design

---

## The one-page mental model

```mermaid
flowchart LR
    U[User] --> GW[API gateway<br/>auth · rate limit]
    GW --> APP[App / orchestrator<br/>prompts · tools · state]
    APP --> CACHE[(Cache<br/>exact + semantic)]
    APP --> RET[Retrieval<br/>vector + keyword]
    APP --> INF[Inference<br/>batching · routing]
    APP --> TOOLS[Tools / sandbox<br/>isolated execution]
    RET --> DATA[(Data<br/>docs · features · logs)]
    INF --> EVAL[Evals + observability<br/>traces · quality · cost]
    APP --> EVAL
    EVAL -.feedback.-> APP
```

Every AI application is some subset of these boxes. System design is deciding
**where each box lives, how big it is, what happens when it fails, and how you
know it is working** — with numbers.

## Principles used throughout

1. **Numbers before boxes.** Estimate QPS, tokens, storage, and cost first;
   the architecture follows from the arithmetic.
2. **Latency is a budget.** Split p95 across every hop; the slowest hop owns it.
3. **Quality is a system property.** Evals, guardrails, and fallbacks are
   architecture, not afterthoughts.
4. **Design the failure path.** Timeouts, retries with jitter, circuit breakers,
   load shedding, and graceful degradation are in every design here.
5. **Cost per successful task** — not cost per token — is the metric that matters.

## Measured lab results (synthetic data, seeded)

- **Continuous vs static batching** (batch 16, 300 requests): mean latency
  3.72s vs 79.17s, throughput 453 vs 165 tok/s — head-of-line blocking is real.
- **IVF vector search** (4,000 vectors): `nprobe=4` reaches recall@10 0.870
  scanning ~399 vectors instead of 4,000; `nprobe=8` → 0.934.
- **RAG lab**: golden-set retrieval recall@3 = 1.00, grounded answers cite
  sources, off-topic questions are refused.
- **Recommender funnel**: NDCG@10 0.728 vs 0.046 popularity baseline.
- **Fraud stream**: threshold 0.45 → precision 0.748, recall 0.693;
  "allow everything" would be 97.09% accurate and catch zero fraud.
- **Load shedding**: under 3× overload, 65/65 interactive jobs were admitted
  while bulk work was shed first.
- **Tests**: 16 unit tests cover every lab (`python3 -m unittest discover -s tests`).

## Related work

- Flagship: [universal-software-factory](https://github.com/prakash4946/universal-software-factory) — verifier-first agentic coding harness
- Portfolio: [36-project ML → AI portfolio](https://github.com/prakash4946/prakash4946)
- Sync hub: [ai-portfolio-sync](https://github.com/prakash4946/ai-portfolio-sync)
- Writing: [Hashnode](https://prakash4946.hashnode.dev) · [DEV](https://dev.to/prakash4946) · [Medium](https://medium.com/@prakash4946) · [Substack](https://prakash4946.substack.com)

## License

MIT — see [LICENSE](LICENSE). Built in public; corrections and issues welcome.
