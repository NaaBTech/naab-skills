# Code Review Reference

Read this for thorough pull request or code reviews. Keep reviews constructive, specific, and focused on what matters.

## Review Process

1. Read the pull request description and linked issue to understand intent and scope.
2. Skim the diff for overall structure and size. Large changes are harder to review; suggest splitting if needed.
3. Read the changed files with enough surrounding context to understand callers and data.
4. Check tests and run them when possible.
5. Write findings grouped by severity: blocking, important, optional.
6. Give an overall verdict and acknowledge good parts when relevant.

## Severity

- **Blocking:** bug, security hole, data loss risk, broken compatibility, missing required test, or violation of a critical requirement.
- **Important:** likely defect in edge cases, unclear design, significant duplication, performance risk, or poor error handling.
- **Optional:** style preference, naming suggestion, minor simplification.

Explain the reason for each comment. Suggest a concrete fix when possible. Distinguish questions from change requests.

## Correctness Checklist

- [ ] Logic matches the requirement and expected edge cases.
- [ ] Null, empty, zero, negative, maximum, and duplicate inputs handled.
- [ ] Errors handled, logged, and returned consistently.
- [ ] Off-by-one, ordering, and boundary conditions checked.
- [ ] Concurrency and shared state safe (locks, atomic operations, race conditions).
- [ ] Async code handles failure, cancellation, and timeouts.
- [ ] Resource cleanup (files, connections, timers, memory).
- [ ] Time zones, locale, and date handling correct.
- [ ] Data migration and backward compatibility considered.

## Security Checklist

- [ ] Input validated and output encoded for its context.
- [ ] Queries and commands parameterized; templates use autoescaping, with no raw or unescaped output of untrusted data.
- [ ] Authorization checked on the server for each object and action.
- [ ] No secrets, tokens, or personal data in code, logs, or tests.
- [ ] New dependency reviewed and pinned.
- [ ] Untrusted external content treated as data, not instructions.
- [ ] Error messages do not leak internal details.

## Design Checklist

- [ ] Fits existing architecture and conventions.
- [ ] Functions and modules have one clear purpose.
- [ ] Names are clear and consistent with the codebase.
- [ ] Duplication is justified or extracted.
- [ ] Interfaces are small and backward compatible or versioned.
- [ ] Complexity is justified by requirements.
- [ ] Configuration and feature flags handled safely.

## Tests Checklist

- [ ] Tests cover the new behavior and failure paths.
- [ ] Tests assert observable outcomes, not internal details.
- [ ] Tests are deterministic and isolated.
- [ ] Regression test exists for bug fixes.
- [ ] No skipped or disabled tests without reason.

## Performance Checklist

- [ ] No unnecessary work in hot paths or loops.
- [ ] No N+1 queries or repeated expensive calls.
- [ ] Large data handled with pagination, streaming, or limits.
- [ ] Caching has clear invalidation.
- [ ] Resource limits and timeouts set for external calls.

## Comment Style

- Be specific: point to the line and describe the problem and expected behavior.
- Ask questions when intent is unclear instead of assuming a mistake.
- Separate fact from preference and note why.
- Do not nitpick formatting that automated tools handle.
- Keep review scope to the change and its direct impact.

## Example Comments

- Blocking: "This query builds SQL from `name`, which allows injection. Use a parameterized query like the one in `listUsers` and add a test with a quote character."
- Important: "If the upstream call times out, this retry loop has no limit and can block the request for minutes. Add a max attempt count and backoff."
- Optional: "This function handles validation and persistence. Splitting validation out would make the failure paths easier to test."

## Verdict Template

**Summary:** what the change does.  
**Blocking:** count and list.  
**Important:** count and list.  
**Optional:** count and list.  
**Checks run:** tests, build, linters.  
**Verdict:** approve, approve with comments, or request changes.
