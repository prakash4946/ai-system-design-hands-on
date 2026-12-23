"""Capacity estimation for AI workloads (docs/02-capacity-estimation.md).

Pure functions + a worked example. Synthetic assumptions, stated explicitly.
Run: python3 labs/capacity_estimator.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Estimate:
    avg_qps: float
    peak_qps: float
    peak_input_tokens_per_sec: float
    peak_output_tokens_per_sec: float
    embedding_gb: float
    index_gb_with_overhead_replicas: float
    replicas_needed: int
    monthly_token_cost_usd: float


def estimate(
    dau: int,
    requests_per_user_per_day: float,
    peak_factor: float = 3.0,
    input_tokens: int = 1200,
    output_tokens: int = 300,
    num_chunks: int = 20_000_000,
    embedding_dims: int = 1536,
    bytes_per_dim: int = 2,  # fp16
    index_overhead: float = 1.5,
    replicas: int = 2,
    output_tokens_per_sec_per_replica: float = 3000.0,
    headroom: float = 1.4,
    price_per_1k_input_usd: float = 0.001,
    price_per_1k_output_usd: float = 0.004,
) -> Estimate:
    daily = dau * requests_per_user_per_day
    avg_qps = daily / 86_400
    peak_qps = avg_qps * peak_factor
    peak_in = peak_qps * input_tokens
    peak_out = peak_qps * output_tokens
    embedding_gb = num_chunks * embedding_dims * bytes_per_dim / 1e9
    index_gb = embedding_gb * index_overhead * replicas
    replicas_needed = math.ceil(peak_out / output_tokens_per_sec_per_replica * headroom)
    monthly = daily * 30 * (
        input_tokens / 1000 * price_per_1k_input_usd
        + output_tokens / 1000 * price_per_1k_output_usd
    )
    return Estimate(avg_qps, peak_qps, peak_in, peak_out, embedding_gb,
                    index_gb, replicas_needed, monthly)


def littles_law_concurrency(arrival_per_sec: float, latency_sec: float) -> float:
    """Concurrency = arrival rate x latency. Sizes pools and queues."""
    return arrival_per_sec * latency_sec


def main() -> None:
    scenarios = [
        ("Enterprise RAG (50k employees)", dict(dau=50_000, requests_per_user_per_day=20,
                                                peak_factor=3.5, input_tokens=1500)),
        ("Consumer AI app (1M DAU)", dict(dau=1_000_000, requests_per_user_per_day=5)),
        ("Consumer AI app (10M DAU)", dict(dau=10_000_000, requests_per_user_per_day=5)),
    ]
    for name, kwargs in scenarios:
        e = estimate(**kwargs)
        print(f"\n{name}")
        print(f"  QPS avg/peak            : {e.avg_qps:,.1f} / {e.peak_qps:,.1f}")
        print(f"  Peak tokens/sec in/out  : {e.peak_input_tokens_per_sec:,.0f} / "
              f"{e.peak_output_tokens_per_sec:,.0f}")
        print(f"  Embedding storage       : {e.embedding_gb:,.1f} GB raw, "
              f"{e.index_gb_with_overhead_replicas:,.1f} GB with overhead+replicas")
        print(f"  GPU replicas (output)   : {e.replicas_needed} (incl. 40% headroom)")
        print(f"  Monthly API token cost  : ${e.monthly_token_cost_usd:,.0f}")
    print("\nLittle's Law: 100 sandbox tasks/day-peak arrival 0.2/s x 480s runtime "
          f"= {littles_law_concurrency(0.2, 480):.0f} concurrent sandboxes")


if __name__ == "__main__":
    main()
