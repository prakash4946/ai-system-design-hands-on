"""Streaming fraud features: sliding-window velocity + rule/score decision.

Use case: 05-realtime-fraud-detection.md. Synthetic transactions, seeded.
Run: python3 labs/fraud_stream.py
"""
from __future__ import annotations

import random
from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass
class Transaction:
    account: str
    timestamp: float  # seconds
    amount: float
    country: str
    is_fraud: bool = False


def make_stream(n: int = 5000, seed: int = 13) -> list[Transaction]:
    rng = random.Random(seed)
    txns, t = [], 0.0
    accounts = [f"acct{i}" for i in range(300)]
    for _ in range(n):
        t += rng.expovariate(1 / 2.0)  # ~0.5 txn/sec overall
        txns.append(Transaction(rng.choice(accounts), t,
                                round(rng.lognormvariate(3.5, 0.8), 2),
                                rng.choice(["US"] * 9 + ["GB", "DE"])))
    # Inject fraud bursts: rapid small-then-large charges, foreign country.
    for burst in range(25):
        account = rng.choice(accounts)
        start = rng.uniform(0, t)
        for j in range(rng.randint(4, 8)):
            txns.append(Transaction(account, start + j * rng.uniform(5, 40),
                                    round(rng.uniform(50, 900), 2),
                                    rng.choice(["RU", "NG", "BR"]), is_fraud=True))
    return sorted(txns, key=lambda x: x.timestamp)


class VelocityFeatures:
    """Per-account sliding windows: count/amount in last 10 min, country set."""

    def __init__(self, window_sec: float = 600.0):
        self.window = window_sec
        self.history: dict[str, deque[Transaction]] = defaultdict(deque)

    def features_and_record(self, txn: Transaction) -> dict:
        hist = self.history[txn.account]
        while hist and txn.timestamp - hist[0].timestamp > self.window:
            hist.popleft()
        features = {
            "count_10m": len(hist),
            "amount_10m": sum(h.amount for h in hist),
            "new_country": bool(hist) and txn.country not in {h.country for h in hist},
            "amount": txn.amount,
        }
        hist.append(txn)
        return features


def score(features: dict) -> float:
    """Hand-weighted score in [0,1]-ish; production uses a trained model."""
    s = 0.0
    s += min(features["count_10m"] / 6, 1.0) * 0.45
    s += min(features["amount_10m"] / 2000, 1.0) * 0.25
    s += 0.2 if features["new_country"] else 0.0
    s += min(features["amount"] / 1000, 1.0) * 0.1
    return s


def evaluate(threshold: float, txns: list[Transaction]) -> dict:
    features = VelocityFeatures()
    tp = fp = fn = tn = 0
    for txn in txns:
        flagged = score(features.features_and_record(txn)) >= threshold
        if flagged and txn.is_fraud:
            tp += 1
        elif flagged:
            fp += 1
        elif txn.is_fraud:
            fn += 1
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": precision, "recall": recall, "tp": tp, "fp": fp, "fn": fn}


def main() -> None:
    txns = make_stream()
    fraud = sum(t.is_fraud for t in txns)
    print(f"Stream: {len(txns)} synthetic transactions, {fraud} fraud "
          f"({fraud / len(txns):.2%})")
    for threshold in (0.3, 0.45, 0.6, 0.75):
        r = evaluate(threshold, txns)
        print(f"threshold {threshold:.2f}: precision {r['precision']:.3f}, "
              f"recall {r['recall']:.3f} (tp={r['tp']}, fp={r['fp']}, fn={r['fn']})")
    print("\nNote: 'allow everything' would be "
          f"{1 - fraud / len(txns):.2%} accurate and catch zero fraud.")


if __name__ == "__main__":
    main()
