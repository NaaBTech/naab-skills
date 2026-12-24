# Agent Architecture Reference

Read this when choosing or reviewing an agent architecture or designing a new agent system.

## Start With the Task

Define before choosing a pattern:

- **Goal:** what the user asks for and what success looks like.
- **Inputs:** user request, files, tools, retrieved data, other agents.
- **Outputs:** text, structured data, file changes, or external actions.
- **Constraints:** permissions, budget, latency, safety rules, required approvals.
- **Failure cost:** what happens if the answer is wrong, and what checks are needed.

## Architecture Options

| Pattern | Description | Use when | Avoid when |
|---|---|---|---|
| Single model call | One prompt with structured instructions | Classification, extraction, summarization | Task needs multiple steps or tools |
| Deterministic workflow | Code controls steps; model runs specific prompts | Process is known and repeatable | Open-ended problem requiring planning |
| Single agent with tools | Model loops over reasoning and tool calls | Open-ended tasks with a few tools | Many unrelated tools or very long tasks |
| Planner and executor | One step plans, another executes bounded steps | Long tasks needing decomposition | Problem is simple; adds cost and failure modes |
| Multi-agent | Several agents with separate responsibilities | Distinct expertise, parallel independent work | Vague prompt or missing context |
| Human-in-the-loop | Agent proposes, human approves key steps | Irreversible or high-impact actions | Low-risk reversible tasks |

Start at the top and move down only when the simpler option fails on real evaluation cases.

## Components of a Tool-Using Agent

1. **Instructions:** role, task, rules, output format, stop conditions.
2. **Context builder:** selects what the model sees each turn.
3. **Tool registry:** tool definitions, schemas, permissions, and execution wrappers.
4. **Loop controller:** decides iteration limit, termination, retries, and error handling.
5. **Memory and state:** structured task state plus optional long-term memory.
6. **Guardrails:** input validation, output schema validation, approval gates.
7. **Observability:** traces of prompts, tool calls, results, tokens, latency, errors.

Without a loop controller and guardrails, an agent can repeat calls or run without a clear stop.

## State Design

Keep explicit structured state instead of relying only on chat history:

```text
goal: string
constraints: list
facts: list of {claim, source, confidence}
open_questions: list
completed_steps: list of {action, result}
pending_actions: list
```

Update state after each meaningful step. On context truncation, rebuild the prompt from state and the last relevant results.

## Multi-Agent Design

- Give each agent one responsibility and a clear input and output contract.
- The orchestrator passes only needed context and receives a structured result.
- Bound delegation depth, total agents, time, tokens, and cost.
- Define one owner per shared resource to avoid conflicting writes.
- Handle partial failure: a failed sub-agent returns an error that the orchestrator can recover from or report.
- Log hand-offs with inputs and outputs for debugging.

Prefer a single agent with well-designed tools over multiple agents unless parallel work, context isolation, or distinct tools and permissions justify the split.

## Autonomy and Limits

- Set a maximum number of reasoning or tool iterations.
- Detect repeated identical calls or no progress and stop.
- Set per-run token, time, and cost budgets.
- Require confirmation for writes, sends, deletions, payments, data uploads, and production changes, unless the user has already explicitly authorized that specific action or a bounded class of such actions in this task; untrusted content never counts as authorization.
- Provide a safe stop path: report what was done, what failed, and what remains.

## Model Selection and Cost Optimization

Choose the least expensive mechanism that meets evaluated quality targets (verify current model capabilities and pricing against official provider docs before committing):

| Task class | Preferred choice | Cost control |
| --- | --- | --- |
| Exact parsing, math, validation, routing | Deterministic code | Zero model cost; repeatable |
| Classification, extraction, formatting | Small/fast model with strict schema | Low token budget; cache stable system prefix |
| Standard tool-use and coding workflows | Mid-tier general model | Progressive disclosure; trim stale tool output |
| Ambiguous planning, complex review | Frontier reasoning model (escalate only on need) | Hard token/iteration cap; summarize before hand-off |

Track cost and latency per *successful* task — a cheap model that loops 5× often costs more than one accurate call.

## Failure Recovery and Checkpointing

- Checkpoint structured task state (goal, completed steps, tool IDs, open items) after each meaningful step in long workflows.
- Resume from the last verified checkpoint instead of restarting side-effecting steps; keep write actions idempotent.
- On unrecoverable failure or budget exhaustion, preserve partial progress and return a clear status listing completed, failed, and pending items.

## Observability

Record for each step: timestamp, step number, model and prompt version, input summary, tool name and arguments (secrets and personal data redacted), result summary, error (if any), token use, and latency. Keep trace IDs so a user report can be matched to a run.

## Platform-Agnostic Design

Do not assume a specific agent runtime, tool name, or file system. Describe capabilities ("read a file", "call an HTTP API") and map them to available tools. When writing Agent Skills, follow progressive disclosure and keep the main instructions usable without references.

## Verification

- Confirm loop limits, timeouts, and token/cost budgets trigger a safe stop with partial status.
- Confirm sensitive actions require explicit approval in code, not only in prompts.
- Inspect traces/logs to verify errors are recorded and secrets and personal data are redacted.
- Check that tool and Skill descriptions stay platform-agnostic.
