"""Tests for every lab. Run: python3 -m unittest discover -s tests -v"""
import importlib.util
import pathlib
import sys
import unittest

LABS = pathlib.Path(__file__).resolve().parent.parent / "labs"


def load(name):
    spec = importlib.util.spec_from_file_location(name, LABS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


capacity = load("capacity_estimator")
ratelimit = load("rate_limiter_cache")
queue_lab = load("queue_backpressure")
vector = load("vector_search")
rag = load("rag_pipeline")
batching = load("inference_batching")
recommender = load("recommender")
fraud = load("fraud_stream")


class TestCapacity(unittest.TestCase):
    def test_qps_math(self):
        e = capacity.estimate(dau=1_000_000, requests_per_user_per_day=5)
        self.assertAlmostEqual(e.avg_qps, 5_000_000 / 86_400, places=3)
        self.assertAlmostEqual(e.peak_qps, e.avg_qps * 3, places=3)
        self.assertGreater(e.replicas_needed, 0)

    def test_littles_law(self):
        self.assertEqual(capacity.littles_law_concurrency(0.2, 480), 96.0)


class TestRateLimiterCache(unittest.TestCase):
    def test_token_bucket_burst_and_refill(self):
        bucket = ratelimit.TokenBucket(rate=10, capacity=20, now=0.0)
        self.assertEqual(sum(bucket.allow(now=0.0) for _ in range(30)), 20)
        self.assertEqual(sum(bucket.allow(now=1.0) for _ in range(30)), 10)

    def test_cache_ttl_and_lru(self):
        cache = ratelimit.LruTtlCache(maxsize=2, ttl_sec=10)
        cache.put("a", 1, now=0)
        cache.put("b", 2, now=0)
        self.assertEqual(cache.get("a", now=1), 1)
        cache.put("c", 3, now=1)  # evicts b (least recently used)
        self.assertIsNone(cache.get("b", now=1))
        self.assertIsNone(cache.get("a", now=100))  # expired

    def test_cache_simulation_hit_rate(self):
        self.assertGreater(ratelimit.simulate_cache(300, 200), 0.5)


class TestQueue(unittest.TestCase):
    def test_sheds_bulk_before_interactive(self):
        q = queue_lab.BoundedPriorityQueue(capacity=2)
        q.offer(2, "bulk1")
        q.offer(2, "bulk2")
        self.assertTrue(q.offer(0, "interactive"))  # evicts a bulk job
        self.assertEqual(q.pop(), "interactive")
        self.assertFalse(q.offer(2, "bulk3") and len(q) > 2)

    def test_backoff_bounded(self):
        delays = queue_lab.backoff_delays(retries=6, base=0.1, cap=1.0)
        self.assertEqual(len(delays), 6)
        self.assertTrue(all(0 <= d <= 1.0 for d in delays))

    def test_circuit_breaker(self):
        breaker = queue_lab.CircuitBreaker(threshold=2, cooldown=30)
        breaker.record(False, now=0)
        breaker.record(False, now=1)
        self.assertFalse(breaker.allow(now=10))
        self.assertTrue(breaker.allow(now=40))
        breaker.record(True, now=40)
        self.assertTrue(breaker.allow(now=41))


class TestVectorSearch(unittest.TestCase):
    def test_ivf_recall_improves_with_nprobe(self):
        vectors, centers = vector.make_corpus(n=2000)
        index = vector.IvfIndex(vectors, centers)
        query = vectors[0]
        exact = vector.exact_search(vectors, query)
        low, scanned_low = index.search(query, nprobe=1)
        high, scanned_high = index.search(query, nprobe=8)
        self.assertGreaterEqual(vector.recall_at_k(high, exact),
                                vector.recall_at_k(low, exact))
        self.assertLess(scanned_low, len(vectors))
        self.assertGreater(scanned_high, scanned_low)


class TestRag(unittest.TestCase):
    def setUp(self):
        self.retriever = rag.Retriever(rag.chunk_docs(rag.DOCS))

    def test_golden_recall(self):
        self.assertEqual(rag.evaluate(self.retriever), 1.0)

    def test_grounded_answer_has_citation(self):
        result = rag.answer(self.retriever, "How do I reset my password?")
        self.assertFalse(result["refused"])
        self.assertEqual(result["citations"], ["password-reset"])

    def test_refuses_off_topic(self):
        result = rag.answer(self.retriever, "What is the capital of France?")
        self.assertTrue(result["refused"])
        self.assertEqual(result["citations"], [])


class TestBatching(unittest.TestCase):
    def test_continuous_beats_static_latency(self):
        workload = batching.make_workload(n=200)
        static = batching.simulate(workload, max_batch=16, continuous=False)
        continuous = batching.simulate(workload, max_batch=16, continuous=True)
        self.assertEqual(len(static), 200)
        self.assertEqual(len(continuous), 200)
        static_mean = sum(r.finish_step - r.arrival_step for r in static)
        cont_mean = sum(r.finish_step - r.arrival_step for r in continuous)
        self.assertLess(cont_mean, static_mean)


class TestRecommender(unittest.TestCase):
    def test_funnel_beats_popularity(self):
        users, items, relevance, popularity, freshness = recommender.make_data(
            n_users=50, n_items=500)
        funnel, baseline = [], []
        pop_ranked = sorted(range(len(items)), key=lambda i: popularity[i], reverse=True)
        for user, rel in zip(users, relevance):
            candidates = recommender.retrieve(user, items, popularity, 200)
            ranked = recommender.rank(user, items, candidates, popularity, freshness)
            funnel.append(recommender.ndcg_at_k(ranked, rel))
            baseline.append(recommender.ndcg_at_k(pop_ranked, rel))
        self.assertGreater(sum(funnel), sum(baseline))


class TestFraud(unittest.TestCase):
    def test_detector_catches_fraud_with_precision(self):
        txns = fraud.make_stream(n=3000)
        result = fraud.evaluate(0.45, txns)
        self.assertGreater(result["recall"], 0.5)
        self.assertGreater(result["precision"], 0.5)

    def test_higher_threshold_trades_recall_for_precision(self):
        txns = fraud.make_stream(n=3000)
        low = fraud.evaluate(0.3, txns)
        high = fraud.evaluate(0.75, txns)
        self.assertGreaterEqual(low["recall"], high["recall"])


if __name__ == "__main__":
    unittest.main()
