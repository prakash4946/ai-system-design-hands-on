# Use Case 5 — Real-Time Fraud Detection

**Prompt:** Design fraud scoring for payments: every transaction scored before
authorization completes, with rules + ML, and a review path for borderline cases.

Lab: `labs/fraud_stream.py`

## Requirements

Functional:
- Score each transaction (allow / review / block) with reason codes.
- Streaming features: velocity, device/account history, geo anomalies.
- Case management for analysts; confirmed fraud labels feed training.

Non-functional (assumptions):
- 50M transactions/day ≈ 580 avg TPS, ~2,000 peak TPS.
- p99 scoring latency ≤ 100 ms inside the payment path; if scoring times out,
  a pre-decided policy applies (allow-with-monitoring for low value, review
  for high value) — never an accidental default.
- Quality: fraud is ~0.1% of traffic. Precision matters (false blocks anger
  good customers) and recall matters (missed fraud costs money). Optimize
  expected loss, not accuracy — 99.9% accuracy is achievable by allowing all.

## Capacity & latency budget

| Hop | Budget |
|---|---|
| Gateway + auth | 10 ms |
| Feature fetch (online store) | 20 ms |
| Rules engine | 10 ms |
| ML model scoring | 20 ms |
| Decision + logging | 10 ms |
| Headroom | 30 ms |

Features must be **precomputed and waiting** — there is no time to scan
history during scoring. That single constraint shapes the whole design.

## Architecture

```mermaid
flowchart TB
    subgraph Streaming
        TXN[Transaction events] --> STREAM[Stream processor<br/>windowed aggregates]
        STREAM --> ONLINE[(Online feature store<br/>velocity · device · geo)]
        TXN --> LAKE[(Event log / lake<br/>training data)]
    end
    subgraph Scoring path
        PAY[Payment request] --> SCORE[Scoring service]
        SCORE --> ONLINE
        SCORE --> RULES[Rules engine]
        SCORE --> MODEL[ML model]
        RULES --> DECIDE[Decision<br/>allow · review · block]
        MODEL --> DECIDE
        DECIDE --> PAY
        DECIDE --> CASE[Analyst review queue]
    end
    CASE -.labels.-> TRAIN[Training pipeline]
    LAKE --> TRAIN
    TRAIN -.new model.-> MODEL
```

## Deep dives

### Streaming features

Windowed aggregates per account/device/card: count and amount in last
1m/10m/1h/24h, distinct merchants, geo distance from last transaction divided
by time (impossible-travel signal), failed-attempt counts. Stream processor
maintains these incrementally and writes to the online store; scoring does
point lookups only. Exactly-once semantics matter less than bounded staleness
(seconds) — but duplicate events must not double-count velocity, so dedupe by
transaction id.

### Rules + model, together

Rules catch known patterns fast and explainably (blocklisted device, velocity
hard cap) and can ship in minutes during an attack. The ML model catches
patterns nobody wrote a rule for. Combine: hard rules veto, model scores the
rest, thresholds split allow/review/block by expected loss:
`block if P(fraud) × amount > cost_of_false_block`. Thresholds vary by amount
and segment; a $5 coffee and a $5,000 wire do not share a threshold.

### Class imbalance & labels

Fraud labels arrive late (chargebacks weeks later) and only for transactions
that were allowed — blocked ones never reveal whether they were fraud
(selective labels). Handle with: delayed-label training windows, analyst
labels from the review queue, and careful offline evaluation that respects
label delay. Optimize precision/recall and expected loss on time-split data.

### Adversarial drift

Fraudsters probe and adapt; a static model decays. Monitor score/feature
distributions, attack-pattern alerts (sudden velocity from a new device
fingerprint), rapid rule deployment, and frequent retraining with champion/
challenger shadow scoring before promotion.

## Failure modes

| Failure | Behaviour |
|---|---|
| Feature store down | Score with rules + degraded model; tighten review threshold |
| Stream processor lag | Feature staleness metric alarms; velocity rules fall back to DB counts |
| Model service timeout | Pre-decided per-value policy (above), logged for review |
| Attack surge (10× TPS) | Load-shed review queue, never the scoring path; autoscale scorers |

## Evals & observability

Offline: PR-AUC, precision/recall at operating thresholds, expected-loss
simulation. Online: fraud loss rate, false-block rate, review-queue precision,
analyst overturn rate. Every decision logged with features + model version +
reason codes — disputes and audits require reconstructing *why*.

The lab simulates a transaction stream with sliding-window velocity features
and a rule+score decision, then reports precision/recall — change the
threshold and watch the trade-off move.

## Trade-offs

- Latency vs feature richness: precompute more, fetch less.
- Block vs review: review capacity is finite; thresholds must respect analyst
  throughput or the queue becomes the outage.
- Model complexity vs explainability: reason codes are a product requirement.

## Scaling path

Partition stream processing by account id; regional scoring close to payment
processors; feature store read replicas; model serving as stateless replicas
behind least-loaded balancing.
