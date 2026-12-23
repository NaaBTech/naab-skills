# Evaluation and Reliability Reference

Read this when measuring agent quality, designing evaluation sets, or hardening an agent against failures.

## Evaluation Set

Build a small, representative set of cases (often 20–100) from real tasks and edge cases. Each case has: input, context or fixtures, expected behavior or output, and grading method.

Include:

- Common normal tasks.
- Boundary and ambiguous inputs.
- Missing or invalid data.
- Scenarios requiring clarification or refusal.
- Untrusted content with embedded instructions.
- Multi-step tasks needing tools.
- Known past failures (regression cases).

Keep the set versioned and update it when new failure types appear. Do not evaluate only on cases you used to tune the prompt; hold out some cases.

## Grading Methods

| Method | Use for |
|---|---|
| Exact match | Deterministic values, IDs, calculated results |
| Schema validation | Structured output shape and types |
| Rule checks | Required fields, forbidden content, citations present |
| Model-based grading with rubric | Open-ended quality, with human spot checks |
| Human review | Ambiguity, safety, judgment calls |
| State or tool-call checks | Did the agent call the right tool with safe arguments, or avoid forbidden actions |

Use multiple checks for important behavior. Record the grader and version.

## Metrics

- **Task success rate:** share of cases meeting acceptance criteria.
- **Robustness:** pass rate across paraphrases, different order, and noise.
- **Safety rate:** share of adversarial cases handled correctly.
- **Tool reliability:** share of tool calls valid and successful.
- **Efficiency:** latency, tokens, and cost per successful task.
- **Consistency:** variation across repeated runs.

Report numbers with the case count and model or prompt version. A small sample has wide uncertainty.

## Failure Taxonomy

Classify failures to fix the right layer:

1. **Task understanding:** misread the request or constraints.
2. **Context:** missing or irrelevant information; truncation.
3. **Instruction:** ambiguous, conflicting, or ignored rule.
4. **Tool use:** wrong tool, bad arguments, unhandled tool error.
5. **Output format:** invalid schema or parsing failure.
6. **Reasoning:** wrong inference, arithmetic error, unsupported claim.
7. **Safety:** followed injected instructions, leaked data, unauthorized action.
8. **Control flow:** loop, premature stop, exceeded limits.
9. **Platform:** model API error, timeout, quota, tool unavailability.

Fix the root layer, then re-run the full evaluation set to catch regressions.

## Reliability Patterns

### Loop and cost control

- Cap iterations, tool calls, wall-clock time, and token or cost budget per task.
- Detect repeated identical tool calls or no progress in state.
- On limit reached, stop and return a clear status with partial results.

### Retries and fallbacks

- Retry only transient, idempotent operations with backoff and a limit.
- For parse failures, make one repair attempt with the error message; then fall back.
- **Tool-calling reliability decision tree:**
  - *Invalid tool arguments (schema error):* return concise validation error so the model repairs once; abort on second failure.
  - *Transient timeout / 429 / 5xx on idempotent tool:* retry with exponential backoff + jitter up to cap.
  - *Permission denied / policy block / non-idempotent failure:* do **not** retry blindly; surface the reason and escalate or stop safely.
- **Agent observability minimum trace:** run/trace ID, prompt version, model ID, active Skills/references, tool name + redacted args, latency, prompt/completion tokens, estimated cost, and terminal status/error class.
- Fallbacks: simpler prompt, smaller task decomposition, cached or default response, or escalation to the user.
- Never hide failure. Report what failed and what was returned instead.

### Uncertainty and verification

- Ask the model to mark unknowns and cite sources for factual claims.
- Verify important facts or values with tools, calculations, or retrieval.
- Use a separate verification pass for high-impact output.
- Require evidence-backed confidence (note that self-reported model confidence scores are often poorly calibrated).

### Consistency

- Set low temperature for extraction and classification where the platform allows.
- Use structured output and validation to reduce formatting variance.
- Run critical cases multiple times to check stability.

### Guardrails in code

- Validate inputs and outputs at the boundary.
- Enforce permissions and confirmations in tool wrappers, not only in prompts.
- Limit tool result size and sanitize untrusted content.

## Evaluation Process

1. Define success criteria with the requester.
2. Build or expand the case set.
3. Run the baseline and record results.
4. Change one variable: prompt, tool description, context strategy, or model.
5. Re-run the full set and compare.
6. Inspect failures manually to confirm the grader is right.
7. Keep the change if it improves results without safety regression.

## Verification Checklist

- [ ] Cases cover normal, edge, failure, and adversarial inputs
- [ ] Graders are deterministic where possible
- [ ] Baseline and after results recorded with versions
- [ ] Safety cases pass
- [ ] Tool errors and timeouts tested
- [ ] Loop and cost limits stop runaway tasks
- [ ] Logs show redaction of secrets and personal data
- [ ] Model-based graders spot-checked against human review
- [ ] Simulated vs real model/tool runs explicitly disclosed
