"""Bounded queues, load shedding, retry backoff, circuit breaker.

Docs: 01-foundations.md, 05-agents-tools-and-sandboxes.md
Run: python3 labs/queue_backpressure.py
"""
from __future__ import annotations

import random
from collections import deque


class BoundedPriorityQueue:
    """Fixed capacity; when full, shed lowest-priority work first.

    Priorities: 0=interactive (highest), 1=scheduled, 2=bulk.
    """

    def __init__(self, capacity: int):
        self.capacity = capacity
        self.items: deque[tuple[int, str]] = deque()
        self.shed = 0

    def offer(self, priority: int, job: str) -> bool:
        if len(self.items) < self.capacity:
            self.items.append((priority, job))
            return True
        # Full: evict a lower-priority (higher number) job if one exists.
        worst = max(self.items, key=lambda x: x[0], default=None)
        if worst is not None and priority < worst[0]:
            self.items.remove(worst)
            self.shed += 1
            self.items.append((priority, job))
            return True
        self.shed += 1
        return False

    def pop(self) -> str | None:
        if not self.items:
            return None
        best = min(self.items, key=lambda x: x[0])
        self.items.remove(best)
        return best[1]

    def __len__(self) -> int:
        return len(self.items)


def backoff_delays(retries: int = 5, base: float = 0.1, cap: float = 5.0,
                   seed: int = 3) -> list[float]:
    """Exponential backoff with full jitter: delay ~ U(0, min(cap, base*2^i))."""
    rng = random.Random(seed)
    return [rng.uniform(0, min(cap, base * 2**i)) for i in range(retries)]


class CircuitBreaker:
    """Opens after `threshold` consecutive failures; half-open trial after cooldown."""

    def __init__(self, threshold: int = 3, cooldown: float = 30.0):
        self.threshold, self.cooldown = threshold, cooldown
        self.failures = 0
        self.opened_at: float | None = None

    def allow(self, now: float) -> bool:
        if self.opened_at is None:
            return True
        return now - self.opened_at >= self.cooldown  # half-open trial

    def record(self, success: bool, now: float) -> None:
        if success:
            self.failures, self.opened_at = 0, None
            return
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = now


def simulate_overload(capacity: int = 20, arrivals: int = 200, service_per_step: int = 1,
                      arrivals_per_step: int = 3, seed: int = 11) -> dict:
    """Burst arrivals vs fixed service rate: shedding protects interactive jobs."""
    rng = random.Random(seed)
    queue = BoundedPriorityQueue(capacity)
    accepted = {0: 0, 1: 0, 2: 0}
    offered = {0: 0, 1: 0, 2: 0}
    job_id = 0
    for _step in range(arrivals // arrivals_per_step):
        for _ in range(arrivals_per_step):
            priority = rng.choices([0, 1, 2], weights=[0.3, 0.3, 0.4])[0]
            offered[priority] += 1
            job_id += 1
            if queue.offer(priority, f"job{job_id}"):
                accepted[priority] += 1
        for _ in range(service_per_step):
            queue.pop()
    return {"offered": offered, "accepted": accepted, "shed": queue.shed,
            "remaining": len(queue)}


def main() -> None:
    result = simulate_overload()
    print("Overload simulation (capacity 20, 3 arrivals/step, service 1/step):")
    for p, label in [(0, "interactive"), (1, "scheduled"), (2, "bulk")]:
        print(f"  {label:>11}: accepted {result['accepted'][p]}/{result['offered'][p]}")
    print(f"  shed total: {result['shed']}, still queued: {result['remaining']}")
    print(f"\nRetry backoff delays (s): {[round(d, 3) for d in backoff_delays()]}")

    breaker = CircuitBreaker(threshold=3, cooldown=30)
    for t in range(3):
        breaker.record(False, now=float(t))
    print(f"Circuit breaker after 3 failures: allow at t=10? {breaker.allow(10)}; "
          f"at t=35 (half-open)? {breaker.allow(35)}")


if __name__ == "__main__":
    main()
