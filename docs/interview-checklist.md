# Interview Checklist — The 45-Minute AI System Design Walkthrough

## Minutes 0–5: Clarify

- [ ] Users, scale (DAU, growth), interactive vs batch
- [ ] One successful task, defined precisely
- [ ] Latency target (TTFT + total, p95), quality bar, never-events
- [ ] Freshness requirement, cost ceiling, privacy/compliance constraints
- [ ] Assumptions written down where the interviewer can see them

## Minutes 5–10: Estimate

- [ ] Avg + peak QPS
- [ ] Tokens/sec (input + output separately)
- [ ] Storage: data, embeddings, index overhead, logs, replicas
- [ ] Rough monthly cost + cost per successful task
- [ ] Latency budget split across hops

## Minutes 10–15: API + data model

- [ ] Endpoints, streaming vs async, idempotency keys, error shapes
- [ ] Core entities and which store holds each (and why)
- [ ] Permission/tenant model — where it is enforced

## Minutes 15–25: Architecture

- [ ] Request path end to end, every box named with its job
- [ ] Offline pipelines (ingestion, embedding, training, eval) drawn separately
- [ ] Caches: what, key (incl. tenant), TTL, invalidation
- [ ] Queues: bounded, priority lanes, dead-letter handling

## Minutes 25–40: Deep dives (pick 2–3 hardest)

- [ ] Retrieval quality / inference economics / agent safety / freshness
- [ ] Failure modes per box: slow, down, wrong — timeout, retry+jitter,
      circuit breaker, fallback ladder
- [ ] Evals: golden set, CI gates, online quality metrics, drift
- [ ] Security: injection, PII, secrets, least-privilege tools, sandboxing

## Minutes 40–45: Trade-offs + scaling

- [ ] What breaks first at 10×; what you shard/replicate/cache next
- [ ] Each major choice: what it trades, what metric would flip it
- [ ] Cost levers and the degradation ladder under overload/budget pressure

## Red flags to avoid

- Boxes with no numbers; averages instead of p95; "the LLM handles it".
- Permission filtering after generation; unbounded queues; retries without jitter.
- No eval story; no refusal/fallback path; caching without tenant in the key.
- Claiming strong consistency everywhere (or nowhere) without saying why.
