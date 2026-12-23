"""Exact vs IVF approximate vector search: recall@k vs work done.

Docs: 04-rag-and-vector-search.md. Synthetic clustered vectors, seeded.
Run: python3 labs/vector_search.py
"""
from __future__ import annotations

import math
import random
import time

Vector = list[float]


def normalize(v: Vector) -> Vector:
    norm = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norm for x in v]


def dot(a: Vector, b: Vector) -> float:
    return sum(x * y for x, y in zip(a, b))


def make_corpus(n: int = 4000, dims: int = 32, clusters: int = 40,
                seed: int = 5) -> tuple[list[Vector], list[Vector]]:
    rng = random.Random(seed)
    centers = [normalize([rng.gauss(0, 1) for _ in range(dims)]) for _ in range(clusters)]
    vectors = []
    for i in range(n):
        c = centers[i % clusters]
        vectors.append(normalize([x + rng.gauss(0, 0.35) for x in c]))
    return vectors, centers


def exact_search(vectors: list[Vector], query: Vector, k: int = 10) -> list[int]:
    scored = sorted(range(len(vectors)), key=lambda i: dot(vectors[i], query), reverse=True)
    return scored[:k]


class IvfIndex:
    """Cluster vectors around centroids; search only the nprobe nearest clusters."""

    def __init__(self, vectors: list[Vector], centroids: list[Vector]):
        self.vectors, self.centroids = vectors, centroids
        self.buckets: list[list[int]] = [[] for _ in centroids]
        for i, v in enumerate(vectors):
            best = max(range(len(centroids)), key=lambda c: dot(v, centroids[c]))
            self.buckets[best].append(i)

    def search(self, query: Vector, k: int = 10, nprobe: int = 2) -> tuple[list[int], int]:
        order = sorted(range(len(self.centroids)),
                       key=lambda c: dot(self.centroids[c], query), reverse=True)
        candidates: list[int] = []
        for c in order[:nprobe]:
            candidates.extend(self.buckets[c])
        ranked = sorted(candidates, key=lambda i: dot(self.vectors[i], query), reverse=True)
        return ranked[:k], len(candidates)


def recall_at_k(approx: list[int], exact: list[int]) -> float:
    return len(set(approx) & set(exact)) / len(exact) if exact else 0.0


def main() -> None:
    vectors, centers = make_corpus()
    index = IvfIndex(vectors, centers)
    rng = random.Random(99)
    queries = [normalize([x + rng.gauss(0, 0.2) for x in rng.choice(centers)])
               for _ in range(50)]

    start = time.perf_counter()
    exact = [exact_search(vectors, q) for q in queries]
    exact_ms = (time.perf_counter() - start) * 1000 / len(queries)
    print(f"Corpus: {len(vectors)} vectors x {len(vectors[0])} dims, {len(centers)} clusters")
    print(f"Exact search: {exact_ms:.2f} ms/query, scans {len(vectors)} vectors")
    for nprobe in (1, 2, 4, 8):
        start = time.perf_counter()
        recalls, scanned = [], []
        for q, ex in zip(queries, exact):
            approx, n = index.search(q, nprobe=nprobe)
            recalls.append(recall_at_k(approx, ex))
            scanned.append(n)
        ms = (time.perf_counter() - start) * 1000 / len(queries)
        print(f"IVF nprobe={nprobe}: recall@10 {sum(recalls)/len(recalls):.3f}, "
              f"scans ~{sum(scanned)/len(scanned):.0f} vectors, {ms:.2f} ms/query")


if __name__ == "__main__":
    main()
