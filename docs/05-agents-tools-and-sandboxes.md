# 05 — Agents, Tools & Sandboxes

An agent is a loop: **observe → plan → act (tool call) → verify → repeat**,
with a budget. System design for agents is mostly about bounding that loop:
state, permissions, isolation, and stopping conditions.

## The loop and its budgets

Every agent run needs hard limits, enforced outside the model:

- Max steps, max wall-clock time, max tokens/cost per run.
- Tool allowlist per task; arguments validated against a schema before execution.
- A verifier: tests, type checks, policy rules, or a second model — something
  that is not the generator grading its own homework.
- Stop conditions: goal met (verifier passes), budget exhausted, or human
  escalation. "The model decided to stop" is not a control.

## Tools as an API surface

Treat tools like production APIs, because they are:

- **Least privilege**: read-only by default; write tools scoped (this repo,
  this table, this tenant), never ambient credentials.
- **Idempotency**: retries happen; a tool that charges a card or sends an
  email must dedupe on an idempotency key.
- **Timeouts + structured errors**: return machine-readable failures the agent
  can react to, not stack traces or silent empty results.
- **Audit log**: every call, arguments, result, and who/what authorized it.

## Sandboxes — where untrusted actions run

Code execution, browsing, and file manipulation belong in isolation:

| Isolation | Strength | Cost/latency |
|---|---|---|
| Process + seccomp/landlock | Weak-medium | Lowest |
| Container (namespaces/cgroups) | Medium | Low |
| MicroVM (Firecracker-style) | Strong | Medium |
| Full VM / separate host | Strongest | Highest |

Design decisions: ephemeral per-task environments (fresh state, no cross-tenant
residue), no network by default with an egress allowlist, CPU/memory/time
quotas, snapshot/restore for fast starts, and deterministic teardown + cleanup
even when the agent crashes. Workspace confinement (the agent can only touch
its own directory, symlinks cannot escape) is a baseline, not a bonus.

## State & memory

- **Working state**: the current task's plan, files, tool results. Lives in
  the run; checkpoint it so a crash resumes instead of restarting.
- **Long-term memory**: retrieved facts/preferences across runs. This is RAG
  with write-back — it needs the same permission, freshness, and poisoning
  defences. Anything the agent writes to memory can be read back as "truth"
  later; validate before storing.
- **Context management**: summarize/compact history before it overflows;
  keep the goal, constraints, and verifier criteria verbatim — summaries drift.

## Multi-agent systems

Split roles (planner / worker / verifier) when specialization beats
coordination cost. The failure modes are coordination-shaped: duplicated work,
contradictory edits, infinite hand-offs. Mitigations: a shared task board with
ownership, structured hand-off artifacts (not free-text chat), and one
orchestrator that owns budgets and the final verification gate.

## Safety & prompt injection

Retrieved text, web pages, tool outputs, and files are **data, not
instructions** — but the model may treat them as instructions. Defence in depth:

1. Mark untrusted content boundaries in the prompt; instruct accordingly
   (necessary, not sufficient).
2. Enforce permissions in code: even if the model is fooled, the tool layer
   refuses out-of-scope actions.
3. Require human approval for irreversible/high-impact actions.
4. Scan outputs for secrets/PII before they leave the system.
5. Red-team with injection evals in CI, like any other regression suite.

## Observability for agents

Log the full trajectory: prompts, tool calls, observations, verifier results,
cost per step. Without traces, agent failures are un-debuggable anecdotes.
Track: task success rate, steps-to-success, cost per successful task,
escalation rate, and tool error rates.
