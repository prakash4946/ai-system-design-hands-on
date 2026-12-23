# Use Case 3 — AI Coding Agent + Sandbox

**Prompt:** Design a system where a user describes a coding task, an agent
plans, writes code in an isolated sandbox, runs tests, repairs failures, and
returns a verified diff / pull request.

Labs: `labs/queue_backpressure.py` ·
Background: [05-agents-tools-and-sandboxes.md](../docs/05-agents-tools-and-sandboxes.md) ·
Related build: [universal-software-factory](https://github.com/prakash4946/universal-software-factory)

## Requirements

Functional:
- Submit task + repo → agent explores, plans, edits, runs tests/linters,
  self-repairs within budget, returns diff + test evidence + summary.
- Human approval gate before merge; agent never merges its own work by default.
- Full trajectory visible: plan, tool calls, test runs, cost.

Non-functional (assumptions):
- 5k tasks/day, median run 8 minutes, p95 30 minutes; async by design.
- Never-events: agent code escaping the sandbox; touching files outside the
  workspace; exfiltrating secrets; infinite loops burning budget.
- Quality: ≥ 60% of tasks pass the repo's own tests first submission
  (measured, improved over time — not assumed).

## Capacity estimation

- Concurrency (Little's Law): 5k/day ≈ 0.06 tasks/sec avg, ~0.2 peak;
  × 480 s median runtime ≈ **~100 concurrent sandboxes at peak**.
- Each sandbox: 2 vCPU / 4 GB → ~200 vCPU / 400 GB fleet for compute, plus
  model tokens: ~150k tokens/task × 5k = 750M tokens/day — model cost
  dominates; budget enforcement per task is a first-class feature.
- Queueing: interactive users wait minutes, so a bounded priority queue with
  position/ETA beats synchronous requests. Shed or defer low-priority
  (scheduled/batch) tasks first under overload.

## Architecture

```mermaid
flowchart TB
    U[User] --> API[Task API<br/>auth · budgets]
    API --> Q[(Priority queue<br/>bounded)]
    Q --> ORCH[Orchestrator<br/>planner · budgets · state]
    ORCH --> MODEL[Model gateway<br/>routing · caching]
    ORCH --> SB[Sandbox pool<br/>microVM per task]
    SB --> TOOLS[Tools: read/edit files<br/>run tests · search code]
    TOOLS --> VER[Verifier<br/>tests · lint · policy]
    VER -.pass/fail + evidence.-> ORCH
    ORCH --> OUT[Diff + evidence<br/>PR for human review]
    ORCH --> TRACE[Trajectory traces · cost ledger]
```

## Deep dives

### The verification loop (the core idea)

Generator and verifier are separate roles. The agent proposes changes; the
verifier runs the repo's real tests, type checks, and policy rules in the
sandbox and returns structured failures. Repair loops are **bounded**
(e.g. ≤ 5 attempts, ≤ token budget) and criteria are **read-only during
repair** — the agent cannot weaken tests to pass them. A task that cannot
verify escalates with its best diff + failure evidence, not a silent success.

### Sandbox isolation

MicroVM (or hardened container) per task: fresh filesystem from a repo
snapshot, workspace confinement with symlink-escape refusal, no network by
default with an egress allowlist (package registries only), CPU/memory/time
quotas, secrets never injected — CI credentials stay outside; the sandbox
gets a short-lived, repo-scoped, read-mostly token if it needs one at all.
Snapshot/restore makes warm starts fast; teardown is guaranteed by the pool
manager even if the agent crashes, and workspaces are wiped between tenants.

### Tool design

Small, typed tool surface: `read_file`, `edit_file` (patch-based, validated),
`search_code`, `run_command` (allowlisted commands, timeout, output cap),
`run_tests`. Every call schema-validated, logged, and permission-checked in
code — prompt instructions are not the security boundary. Destructive
operations (delete, force-push) simply do not exist as tools.

### State, checkpointing, cost control

Orchestrator checkpoints plan + diff + trajectory after each step; a crashed
worker resumes the task instead of restarting (and re-billing) it. Context
management: keep goal/constraints/verifier criteria verbatim, summarize
exploration history. Per-task token/step/time budgets enforced by the
orchestrator, with graceful stop + partial-result packaging.

### Queueing & fairness

Bounded priority queue (lab simulates shedding): interactive > scheduled >
bulk. Per-tenant concurrency caps so one team cannot occupy the whole sandbox
pool. Admission control estimates task cost from repo size/task type and
rejects or defers when the pool is saturated — a fast "queued, ETA 12 min"
beats a 30-minute timeout.

## Failure modes

| Failure | Behaviour |
|---|---|
| Sandbox escape attempt | Blocked by isolation; run killed, alert, trajectory preserved |
| Tests flaky | Re-run policy (≤2), mark flaky in evidence, do not loop forever |
| Model provider down | Failover via gateway; tasks pause at checkpoint, resume after |
| Agent loops without progress | No-progress detector (same failure ×3) → escalate early |
| Repo too large / build too slow | Admission limits; partial indexing; honest error |

## Evals & observability

Benchmark suite of real tasks with known-good outcomes, run on every
prompt/model/tool change: pass rate, steps, cost per solved task. Online:
merge rate of agent PRs, human edit distance after review, escalation rate,
sandbox incident count (target zero, alarmed). Every run's trajectory is
replayable for debugging.

## Trade-offs

- Stronger isolation (microVM) vs start latency → snapshot pool of warm images.
- More repair attempts: higher pass rate vs cost/latency → budget by task value.
- Bigger context (whole repo) vs retrieval over code → hybrid: repo map +
  targeted search, measured on the benchmark suite.

## Scaling path

10× tasks → shard sandbox pool by region, pre-warmed image caches per popular
repo/language, model routing (small model for exploration, frontier for
planning/repair), and result caching for repeated identical tasks.
