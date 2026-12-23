"""Static vs continuous batching simulation for LLM decode.

Docs: 03-llm-serving-and-inference.md. Synthetic request mix, seeded.
Model: each decode step takes step_ms regardless of batch size up to
max_batch (memory-bandwidth-bound decode); a request needs `output_tokens`
steps. Static batching runs a fixed batch to completion; continuous batching
admits a waiting request as soon as a slot frees.
Run: python3 labs/inference_batching.py
"""
from __future__ import annotations

import random
import statistics
from dataclasses import dataclass


@dataclass
class Request:
    arrival_step: int
    output_tokens: int
    finish_step: int = -1


def make_workload(n: int = 300, seed: int = 42) -> list[Request]:
    rng = random.Random(seed)
    requests, step = [], 0
    for _ in range(n):
        step += rng.choice([6, 9, 12, 18])  # arrivals every ~11 decode steps
        tokens = int(rng.lognormvariate(4.6, 0.9))  # median ~100, long tail
        requests.append(Request(step, max(10, min(tokens, 2000))))
    return requests


def simulate(requests: list[Request], max_batch: int = 16,
             continuous: bool = True) -> list[Request]:
    pending = sorted((Request(r.arrival_step, r.output_tokens) for r in requests),
                     key=lambda r: r.arrival_step)
    done: list[Request] = []
    active: list[list] = []  # [request, remaining_tokens]
    step = 0
    idx = 0
    while idx < len(pending) or active:
        # Admit arrivals.
        if continuous:
            while idx < len(pending) and pending[idx].arrival_step <= step \
                    and len(active) < max_batch:
                r = pending[idx]
                active.append([r, r.output_tokens])
                idx += 1
        elif not active:
            # Static: fill a batch from whoever has arrived (wait if none).
            while idx < len(pending) and len(active) < max_batch:
                if pending[idx].arrival_step > step and active:
                    break
                r = pending[idx]
                step = max(step, r.arrival_step) if not active else step
                active.append([r, r.output_tokens])
                idx += 1
        if not active:
            step = pending[idx].arrival_step
            continue
        # One decode step for the whole batch.
        step += 1
        still_active = []
        for r, remaining in active:
            remaining -= 1
            if remaining <= 0:
                r.finish_step = step
                done.append(r)
            else:
                still_active.append([r, remaining])
        active = still_active
    return done


def report(name: str, done: list[Request], step_ms: float = 25.0) -> None:
    latencies = [(r.finish_step - r.arrival_step) * step_ms / 1000 for r in done]
    total_tokens = sum(r.output_tokens for r in done)
    makespan = max(r.finish_step for r in done) * step_ms / 1000
    p95 = statistics.quantiles(latencies, n=20)[18]
    print(f"{name:>22}: throughput {total_tokens / makespan:,.0f} tok/s, "
          f"mean latency {statistics.mean(latencies):.2f}s, p95 {p95:.2f}s, "
          f"makespan {makespan:.1f}s")


def main() -> None:
    workload = make_workload()
    print(f"Workload: {len(workload)} synthetic requests, "
          f"{sum(r.output_tokens for r in workload):,} output tokens")
    for max_batch in (8, 16, 32):
        report(f"static batch={max_batch}",
               simulate(workload, max_batch=max_batch, continuous=False))
        report(f"continuous batch={max_batch}",
               simulate(workload, max_batch=max_batch, continuous=True))


if __name__ == "__main__":
    main()
