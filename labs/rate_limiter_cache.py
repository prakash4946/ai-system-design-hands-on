"""Token-bucket rate limiter + LRU/TTL cache (docs/01-foundations.md).

Run: python3 labs/rate_limiter_cache.py
"""
from __future__ import annotations

import random
import time
from collections import OrderedDict


class TokenBucket:
    """Refills at `rate` tokens/sec up to `capacity` (burst size)."""

    def __init__(self, rate: float, capacity: float, now: float | None = None):
        self.rate, self.capacity = rate, capacity
        self.tokens = capacity
        self.updated = time.monotonic() if now is None else now

    def allow(self, cost: float = 1.0, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False


class LruTtlCache:
    """LRU eviction + per-entry TTL. Keys must include tenant scope in real systems."""

    def __init__(self, maxsize: int = 128, ttl_sec: float = 60.0):
        self.maxsize, self.ttl = maxsize, ttl_sec
        self.store: OrderedDict[str, tuple[float, object]] = OrderedDict()
        self.hits = self.misses = 0

    def get(self, key: str, now: float | None = None):
        now = time.monotonic() if now is None else now
        item = self.store.get(key)
        if item is None or now - item[0] > self.ttl:
            self.misses += 1
            self.store.pop(key, None)
            return None
        self.hits += 1
        self.store.move_to_end(key)
        return item[1]

    def put(self, key: str, value, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self.store[key] = (now, value)
        self.store.move_to_end(key)
        while len(self.store) > self.maxsize:
            self.store.popitem(last=False)

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0


def simulate_cache(ttl_sec: float, maxsize: int, requests: int = 5000, seed: int = 7) -> float:
    """Zipf-ish synthetic query stream: a few hot questions, long tail."""
    rng = random.Random(seed)
    cache = LruTtlCache(maxsize=maxsize, ttl_sec=ttl_sec)
    questions = [f"q{i}" for i in range(500)]
    weights = [1.0 / (i + 1) for i in range(500)]
    now = 0.0
    for _ in range(requests):
        now += rng.expovariate(1 / 0.5)  # ~2 req/sec
        q = rng.choices(questions, weights=weights)[0]
        if cache.get(q, now=now) is None:
            cache.put(q, f"answer:{q}", now=now)
    return cache.hit_rate


def main() -> None:
    bucket = TokenBucket(rate=10, capacity=20, now=0.0)
    allowed = sum(bucket.allow(now=0.0) for _ in range(30))
    print(f"Token bucket (10/s, burst 20): {allowed}/30 instant requests allowed")
    allowed = sum(bucket.allow(now=1.0) for _ in range(30))
    print(f"After 1s refill: {allowed}/30 allowed")

    for ttl, size in [(5, 50), (60, 50), (300, 50), (60, 200)]:
        print(f"Cache TTL={ttl:>3}s size={size:>3}: hit rate "
              f"{simulate_cache(ttl, size):.1%} on synthetic Zipf traffic")


if __name__ == "__main__":
    main()
