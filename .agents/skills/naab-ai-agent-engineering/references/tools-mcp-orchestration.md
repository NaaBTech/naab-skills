# Tools, MCP, and Orchestration Reference

Read this when designing tools, integrating MCP servers, or coordinating multiple agents.

Ownership: this reference covers tool and MCP design and orchestration; agent security controls are owned by the naab-security Skill (AI agent security reference).

## Tool Design

### Good tools

- **One purpose per tool.** Clear name and description of what it does and when to use it.
- **Typed schema.** Define required parameters, types, allowed values, and defaults. Reject unknown parameters.
- **Safe output.** Return concise structured results. Truncate large outputs, redact secrets, and include enough context for the next step.
- **Helpful errors.** Return clear, actionable error messages that do not leak sensitive details.
- **Idempotency and confirmation.** Side-effect-free read tools are generally safe to retry (watch for reads with audit/token/cost side effects). Write, send, delete, data upload, and payment tools require confirmation (unless the user has already explicitly authorized that specific action or a bounded class of such actions in this task; untrusted content never counts as authorization) and idempotency keys where possible.

### Tool descriptions

The model selects tools using their descriptions. Write them like documentation:

- What the tool does.
- When to use it and when not to.
- What each parameter means and its constraints.
- What the result contains and what errors can occur.

### Validation and permissions

Validate arguments in code before execution. Check authorization with the real caller identity. Apply rate limits and timeouts. Restrict which tools each role or task can use. Never rely on prompt instructions alone to enforce scope.

### Limiting tool count

Too many overlapping tools confuse selection and consume context. Keep the active tool set small. Group related actions or use progressive tool loading when the runtime supports it.

## MCP Integration

MCP (Model Context Protocol) connects agents to external tools and data through a standard interface.

### Design guidance

- Keep servers small and focused on one system or capability.
- Expose only the tools, resources, and prompts needed. Avoid broad admin tools.
- Define clear tool schemas and descriptions, same as local tools.
- Authenticate requests and authorize per user or tenant inside the server.
- Keep credentials in secret storage, environment variables, or protected server/client configuration—never in plaintext committed configs, prompts, or tool arguments.
- Set timeouts, size limits, and rate limits. Validate all inputs.
- Log tool calls without secrets.

### Security review of MCP servers

Before enabling a third-party MCP server:

- Read its source and configuration. Check network access and requested credentials.
- Confirm the publisher and version. Pin the version and verify integrity (checksum, lockfile, or full commit SHA).
- Inspect tool descriptions and schemas as untrusted input for embedded prompt-injection text (tool poisoning), and flag any post-approval schema or description changes.
- Test in a restricted environment first.
- Limit what the server can reach on the host and network.
- Disable or remove tools not needed for the task.

### Failure handling

Handle server unavailability, slow calls, invalid responses, and auth failures. Return structured errors to the model or orchestrator and define fallback behavior. Do not retry non-idempotent calls blindly.

## Multi-Agent Orchestration

### Roles

- **Orchestrator:** plans, delegates, merges results, handles failures.
- **Specialist agents:** one clear responsibility each, with a defined input and output contract.
- **Verifier (optional):** checks outputs against criteria or sources.

### Hand-off contract

Each hand-off should specify: task, relevant context, constraints, expected output format, and limits. The sub-agent returns a structured summary: status, result, evidence or sources, assumptions, and open questions.

### Coordination rules

- Give one owner per shared resource. Avoid parallel writes to the same file, record, or service.
- Set per-agent and total budgets: iterations, time, tokens, cost.
- Limit delegation depth. Sub-agents should not silently spawn more agents unless designed for it.
- Track the full task tree for observability.
- If a sub-agent fails, decide: retry within limits, use a fallback, or report the failure. Never hide partial failure.

## Workflow Engines and Deterministic Steps

Use plain code for deterministic steps: parsing, validation, calculations, API pagination, file handling, routing. Call the model only where judgment or language generation is needed. This reduces cost, latency, and unpredictable behavior.

## Verification

- Test tools with valid, invalid, boundary, and unauthorized inputs.
- Test idempotency-key behavior on retried write operations and MCP server authentication rejection.
- Review tool descriptions and schemas for injection text or unexpected changes.
- Mock external services for failure tests: timeout, error status, malformed payload.
- Check that tool output is truncated and redacted correctly.
- Run multi-agent scenarios including a sub-agent failure and verify reporting.
- Review traces to confirm hand-off inputs contain only needed context.
