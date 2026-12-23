# Use Cases

Detailed, end-to-end designs. Each one follows the
[framework](../docs/00-framework.md): requirements → capacity math → API →
architecture → deep dives → failure modes → evals → trade-offs, and links the
lab that makes its hardest mechanism runnable.

| # | Use case | Core lesson | Lab |
|---|----------|-------------|-----|
| 1 | [Enterprise RAG search](01-enterprise-rag-search.md) | Permissions + freshness + grounded refusal | `labs/rag_pipeline.py`, `labs/vector_search.py` |
| 2 | [LLM inference gateway](02-llm-inference-gateway.md) | Routing, caching, batching, token budgets | `labs/inference_batching.py`, `labs/rate_limiter_cache.py` |
| 3 | [AI coding agent + sandbox](03-ai-coding-agent-sandbox.md) | Isolation, verification loops, tool permissions | `labs/queue_backpressure.py` |
| 4 | [Recommendation system](04-recommendation-system.md) | Retrieval → ranking funnel, feedback loops | `labs/recommender.py` |
| 5 | [Real-time fraud detection](05-realtime-fraud-detection.md) | Streaming features inside a latency budget | `labs/fraud_stream.py` |
| 6 | [Support-ticket AI](06-support-ticket-ai.md) | Automation with a human handoff that works | `labs/rag_pipeline.py` |

Queued next: voice AI agent, semantic search at web scale, multi-agent
research system, feature store, model canary/shadow deployment, computer-use
agent infrastructure.
