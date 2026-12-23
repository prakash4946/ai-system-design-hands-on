# 06 — Evals, Observability & Cost

You cannot improve — or safely ship — what you do not measure. For AI systems
"measure" means quality and cost alongside latency and uptime.

## The eval stack

1. **Golden sets**: curated inputs with expected behaviour (relevant chunks,
   correct answer, must-refuse, must-escalate). Small and high-quality beats
   huge and noisy. Grow them from real failures.
2. **Offline evals in CI**: run on every prompt/model/index change; block
   merges on regression beyond a threshold. Include adversarial cases
   (injection, PII, out-of-scope requests).
3. **LLM-as-judge**: scalable grading for groundedness/tone/helpfulness.
   Calibrate against human labels, watch judge bias (verbosity, self-preference),
   and never let the same model be sole judge of itself.
4. **Online metrics**: task success, user corrections/regenerations, escalation
   rate, refusal rate, latency, cost per successful task.
5. **Shadow & canary**: run the new model/prompt on mirrored traffic, compare,
   then roll out gradually with automatic rollback on quality or cost alarms.

## Quality SLOs

Pair every uptime SLO with a quality SLO, e.g.:

- Groundedness ≥ 98% of answers fully supported by citations.
- Retrieval recall@5 ≥ 0.90 on the golden set.
- Refusal precision: when we refuse, we were right ≥ 95% of the time.
- p95 TTFT ≤ 800 ms; cost per successful task ≤ $X.

Alert on quality burn the same way you alert on error budgets.

## Observability

- **Traces**: one trace per request/run, spans for retrieval, re-ranking,
  each model call (model, tokens, latency, cost), each tool call.
- **Logs**: structured, with tenant/request ids; prompts and outputs logged
  under a retention + redaction policy (they contain user data).
- **Dashboards**: latency percentiles, token throughput, cache hit/false-hit
  rates, queue depth, GPU utilization, quality metrics, cost by tenant/feature.
- **Drift**: input distribution, retrieval score distribution, and output
  quality over time. Models and data drift; silent quality decay is the norm
  without monitoring.

## Cost engineering

Levers, roughly in order of leverage:

1. **Cache** exact/semantic/prefix hits (free quality, big savings).
2. **Route** easy requests to small models; escalate only hard ones.
3. **Trim context**: fewer, better chunks; summarize history; cap output tokens.
4. **Batch** offline work; use smaller/quantized models where evals allow.
5. **Budget enforcement**: per-tenant token budgets, alerts at burn-rate
   thresholds, graceful degradation instead of a surprise bill.

Report cost as **cost per successful task** by feature and tenant. Token
prices alone hide retry loops, failed tasks, and human escalation cost.

## Data flywheel (carefully)

Production failures → new golden-set cases → better prompts/models → fewer
failures. Requires consent/privacy handling, PII scrubbing, and human review
of auto-collected labels. A flywheel without quality control just trains on
your own mistakes faster.
