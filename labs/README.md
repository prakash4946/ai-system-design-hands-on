# Labs

Runnable, dependency-free Python (3.10+ standard library only). Each lab
simulates one mechanism from the docs on **synthetic, seeded data** so results
are reproducible. Run any lab directly; change the parameters at the bottom
and re-run to see the trade-off move.

| Lab | Mechanism | Doc |
|-----|-----------|-----|
| `capacity_estimator.py` | QPS, tokens/sec, embedding storage, cost, replicas | [02-capacity-estimation](../docs/02-capacity-estimation.md) |
| `rate_limiter_cache.py` | Token-bucket rate limiter + LRU/TTL cache, hit rates | [01-foundations](../docs/01-foundations.md) |
| `queue_backpressure.py` | Bounded queue, load shedding, retry backoff+jitter, circuit breaker | [01-foundations](../docs/01-foundations.md) |
| `vector_search.py` | Exact vs IVF approximate search, recall@k vs speed | [04-rag-and-vector-search](../docs/04-rag-and-vector-search.md) |
| `rag_pipeline.py` | Chunk → retrieve → grounded extractive answer / refusal, recall@k | [04-rag-and-vector-search](../docs/04-rag-and-vector-search.md) |
| `inference_batching.py` | Static vs continuous batching: throughput vs p95 latency | [03-llm-serving](../docs/03-llm-serving-and-inference.md) |
| `recommender.py` | Retrieval → ranking funnel, NDCG@k | [Use case 4](../use-cases/04-recommendation-system.md) |
| `fraud_stream.py` | Sliding-window velocity features, rule+score, precision/recall | [Use case 5](../use-cases/05-realtime-fraud-detection.md) |

```bash
python3 labs/capacity_estimator.py
python3 -m unittest discover -s tests -v
```

Scale note: these are teaching simulations. Production versions differ in
scale and tooling (real ANN indexes, GPU serving stacks, stream processors),
not in the underlying trade-offs.
