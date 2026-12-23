# Use Case 6 — Support-Ticket AI

**Prompt:** Design AI assistance for a support operation: classify and route
incoming tickets, draft or send answers from the help centre, and hand off to
humans cleanly when unsure.

Lab: `labs/rag_pipeline.py` (retrieval + grounded answer + refusal mechanics)

## Requirements

Functional:
- Ingest tickets (email/chat/form); classify intent, urgency, language, sentiment.
- Auto-answer simple, well-documented questions with citations; draft replies
  for agents on the rest; route by skill/language/urgency.
- Human handoff with full context: summary, attempted answer, retrieved docs.
- Feedback loop: agent edits and resolutions become eval/training data.

Non-functional (assumptions):
- 100k tickets/day (~1.2/sec avg, bursty); auto-answer in < 1 minute,
  draft ready before an agent opens the ticket.
- Quality gates: auto-send only above a confidence threshold calibrated for
  ≥ 98% correctness; everything else is a draft or a route.
- Never-events: answering with another customer's data; promising refunds/
  actions the system cannot take; confident wrong answers on billing/security.

## Architecture

```mermaid
flowchart TB
    T[Ticket arrives] --> ING[Ingest + dedupe<br/>thread matching]
    ING --> CLS[Classify<br/>intent · urgency · language]
    CLS --> RET[RAG over help centre<br/>+ resolved tickets]
    RET --> DECIDE{Confidence +<br/>risk gate}
    DECIDE -->|high conf, low risk| AUTO[Auto-answer<br/>with citations]
    DECIDE -->|medium| DRAFT[Agent draft<br/>+ sources]
    DECIDE -->|low / sensitive| ROUTE[Route to human<br/>summary + context]
    AUTO --> CSAT[Resolution + CSAT tracking]
    DRAFT --> AGENT[Agent edits & sends]
    AGENT -.feedback.-> EVAL[Evals · golden set · retraining]
    CSAT -.feedback.-> EVAL
```

## Deep dives

### The confidence/risk gate is the product

Automation rate is vanity; **correct automation rate** is the metric. Gate on
both model confidence (retrieval score, classifier margin, groundedness
check) and topic risk: password-reset how-to can auto-send; billing disputes,
account security, and anything mentioning legal/churn always get a human.
Calibrate thresholds per intent on labelled data, and re-calibrate as docs
and models change. When in doubt, draft — an agent deleting a bad draft is
cheap; a customer receiving a wrong auto-answer is not.

### Retrieval sources & hygiene

Help-centre articles are the primary source (versioned, owned, reviewed).
Resolved tickets are gold but dangerous: they contain customer data and
sometimes wrong answers that happened to close the ticket. Use them only
after PII scrubbing, deduplication, and quality filtering — or mine them for
*questions* to write new help articles, which is often the higher-leverage move.
Stale articles are the top cause of wrong auto-answers: track article age vs
answer failure rate and flag owners.

### Classification & routing

Intent/urgency/language classifiers route to the right queue with SLAs;
urgency detection (outage, security, VIP, churn risk) jumps the queue and
pages humans regardless of automation. Duplicate/thread matching prevents
three auto-answers to the same customer emailing three times.

### Guardrails on actions

The AI may *propose* actions (refund, plan change) but execution goes through
the same permissioned tools and approval rules as a human agent — with
idempotency keys and audit logs. Generated text is scanned for PII, secrets,
and commitments the policy forbids before sending.

### Human handoff quality

A handoff includes: one-paragraph summary, customer sentiment/urgency,
what was already tried, retrieved sources, and a draft if one exists.
Agents rating handoffs ("useful / noise") is a first-class metric — bad
handoffs make agents ignore the system, and then nothing else matters.

## Failure modes

| Failure | Behaviour |
|---|---|
| Help centre changed, index stale | Freshness SLO + article-version checks; auto-send pauses for changed topics |
| Model/provider outage | Tickets queue and route normally; drafts resume after — support never blocks on AI |
| Ticket surge (outage event) | Detect spike by intent; switch to status-page macro + human surge routing |
| Prompt injection in ticket text | Ticket content is data; tool permissions enforced in code; output scanning |

## Evals & observability

Golden set per intent (ticket → expected route/answer/refusal). Online:
auto-answer correctness (sampled human review), CSAT by path (auto/draft/
human), agent edit distance on drafts, deflection that stays deflected
(no reopen within 7 days), cost per resolved ticket. Watch per-intent drift:
a product launch changes ticket mix overnight.

## Trade-offs

- Automation rate vs correctness: thresholds per intent/risk, reviewed monthly.
- Draft quality vs latency: bigger model for drafts (agent waits seconds),
  smaller/faster for classification.
- Using resolved tickets as knowledge vs privacy/quality risk: scrub, filter,
  or convert to articles.

## Scaling path

Queue-based ingestion absorbs bursts; classification/retrieval are stateless
and scale horizontally; per-language indexes and models; regional deployment
for data residency of ticket content.
