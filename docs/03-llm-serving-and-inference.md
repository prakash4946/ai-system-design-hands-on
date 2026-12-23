# 03 — LLM Serving & Inference Optimization

Why serving an LLM is not "just another API", and the levers that move
latency, throughput, and cost. Lab: `labs/inference_batching.py`.

## Prefill vs decode — two different workloads

Generating text has two phases:

- **Prefill**: process the whole prompt at once. Compute-bound, parallel,
  builds the KV cache. Long prompts = slow time-to-first-token (TTFT).
- **Decode**: generate one token at a time, each step reading the full model
  weights + KV cache from GPU memory. Memory-bandwidth-bound.

This split explains most serving behaviour: TTFT scales with prompt length;
tokens/sec per stream is limited by memory bandwidth; batching many decode
streams together amortizes the weight reads, so throughput rises sharply
while per-stream latency rises slowly — up to a point.

## KV cache

Attention needs keys/values for every previous token. Caching them avoids
recomputing, at the cost of GPU memory:

```
KV bytes ≈ 2 × layers × hidden_dim × seq_len × bytes_per_value  (per request)
```

Long contexts × many concurrent requests = KV cache becomes the real capacity
limit, often before compute does. Techniques: paged attention (allocate KV in
blocks, avoid fragmentation), prefix caching (share KV for identical prompt
prefixes — system prompts, few-shot examples, shared RAG context), KV
quantization, and sliding-window attention for very long contexts.

## Batching

- **Static batching**: wait to fill a batch, run to completion. Simple;
  short requests wait for long ones (head-of-line blocking).
- **Continuous (in-flight) batching**: requests join/leave the batch at every
  decode step. A finished sequence frees its slot immediately. This is the
  single biggest throughput win in modern serving stacks.
- Trade-off knob: bigger batches → higher throughput, worse per-request
  latency. Interactive traffic wants small batches + latency SLO; offline
  jobs want huge batches. Separate pools beat one compromise pool.

Run the lab: it simulates static vs continuous batching on the same synthetic
workload and prints throughput and p95 latency for both.

## Model routing — not every request needs the biggest model

Route by difficulty: classification, extraction, and short answers go to a
small/cheap model; hard reasoning goes to the large model. Signals: task type,
input length, a cheap classifier, or *cascade* — try small, check confidence
or a verifier, escalate only failures. Routing is where cost per successful
task is won or lost; measure quality per route, not just spend.

## Quantization & distillation

- **Quantization** (int8/int4 weights): smaller memory, faster decode, small
  quality loss — validate on your eval set, not the vendor's benchmark.
- **Distillation**: train a small model on the large model's outputs for your
  task distribution. Big win when traffic is narrow and high-volume.
- **Speculative decoding**: a small draft model proposes tokens, the large
  model verifies in parallel. Same outputs, lower latency, more complexity.

## Streaming

Stream tokens to the user (SSE/WebSocket). Perceived latency becomes TTFT,
not total generation time. Design consequences: partial answers must be
handleable (user disconnects mid-stream — cancel the GPU work), citations and
guardrail checks may need to run on the full text, so decide what can stream
immediately vs what is buffered and checked.

## Autoscaling GPUs

GPU replicas start slowly (image pull + model load can take minutes), so
autoscaling reacts late. Mitigations: keep warm headroom, scale on queue
depth / tokens-per-second rather than CPU, pre-warm for known peaks, and
shed or queue low-priority traffic instead of letting interactive p95 die.
Spot/preemptible GPUs fit batch work; interactive serving usually needs
on-demand capacity with multi-AZ replicas.

## Failure & degradation ladder

Design the ladder before you need it:

1. Full quality: large model + retrieval + re-ranking.
2. Degraded: smaller model, shorter context, no re-ranking.
3. Minimal: cached/extractive answer, or "queued, we'll notify you".
4. Honest failure: clear error + retry guidance — never a fabricated answer.

Each rung needs a trigger (queue depth, error rate, budget burn) and a metric
proving it engaged.
