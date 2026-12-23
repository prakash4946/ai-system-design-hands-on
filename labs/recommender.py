"""Recommendation funnel: retrieval -> ranking, NDCG@k evaluation.

Use case: 04-recommendation-system.md. Synthetic users/items, seeded.
Run: python3 labs/recommender.py
"""
from __future__ import annotations

import math
import random


def make_data(n_users: int = 200, n_items: int = 1000, dims: int = 16,
              seed: int = 21):
    rng = random.Random(seed)
    # Items belong to latent topics; users prefer a few topics.
    topics = [[rng.gauss(0, 1) for _ in range(dims)] for _ in range(10)]
    items = []
    for i in range(n_items):
        topic = topics[i % 10]
        items.append([x + rng.gauss(0, 0.4) for x in topic])
    users, relevance = [], []
    for _ in range(n_users):
        preferred = rng.sample(topics, 2)
        user = [sum(p[d] for p in preferred) / 2 + rng.gauss(0, 0.2)
                for d in range(dims)]
        users.append(user)
        # Ground-truth relevance: dot product + noise, graded 0..3.
        rel = {}
        for i, item in enumerate(items):
            score = sum(a * b for a, b in zip(user, item)) + rng.gauss(0, 1.5)
            rel[i] = 3 if score > 14 else 2 if score > 10 else 1 if score > 6 else 0
        relevance.append(rel)
    popularity = [rng.random() ** 3 for _ in range(n_items)]  # skewed
    freshness = [rng.random() for _ in range(n_items)]
    return users, items, relevance, popularity, freshness


def retrieve(user, items, popularity, n_candidates: int = 200) -> list[int]:
    """Stage 1: cheap scoring (dot product + popularity prior) over all items."""
    scored = sorted(range(len(items)),
                    key=lambda i: sum(a * b for a, b in zip(user, items[i]))
                    + 2.0 * popularity[i], reverse=True)
    return scored[:n_candidates]


def rank(user, items, candidates, popularity, freshness) -> list[int]:
    """Stage 2: richer scoring over candidates only."""
    def score(i):
        affinity = sum(a * b for a, b in zip(user, items[i]))
        return affinity + 1.0 * popularity[i] + 1.5 * freshness[i]
    return sorted(candidates, key=score, reverse=True)


def ndcg_at_k(ranked: list[int], relevance: dict[int, int], k: int = 10) -> float:
    dcg = sum((2 ** relevance[i] - 1) / math.log2(pos + 2)
              for pos, i in enumerate(ranked[:k]))
    ideal = sorted(relevance.values(), reverse=True)[:k]
    idcg = sum((2 ** rel - 1) / math.log2(pos + 2) for pos, rel in enumerate(ideal))
    return dcg / idcg if idcg else 0.0


def main() -> None:
    users, items, relevance, popularity, freshness = make_data()
    for n_candidates in (50, 200, 1000):
        scores, recalls = [], []
        for user, rel in zip(users, relevance):
            candidates = retrieve(user, items, popularity, n_candidates)
            ranked = rank(user, items, candidates, popularity, freshness)
            scores.append(ndcg_at_k(ranked, rel, k=10))
            relevant = {i for i, r in rel.items() if r >= 2}
            recalls.append(len(relevant & set(candidates)) / max(len(relevant), 1))
        print(f"candidates={n_candidates:>4}: NDCG@10 {sum(scores)/len(scores):.3f}, "
              f"retrieval recall of relevant {sum(recalls)/len(recalls):.3f}")
    # Popularity-only baseline (cold start).
    baseline = [ndcg_at_k(sorted(range(len(items)), key=lambda i: popularity[i],
                                 reverse=True), rel, k=10) for rel in relevance]
    print(f"popularity baseline: NDCG@10 {sum(baseline)/len(baseline):.3f}")


if __name__ == "__main__":
    main()
