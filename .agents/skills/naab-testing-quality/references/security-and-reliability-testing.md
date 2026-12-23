# Security and Reliability Testing Reference

Read this when adding security tests to a test suite or verifying resilience, recovery, and failure behavior.

## Security Testing in the Test Suite

These tests verify defensive properties of the system under test. Use them only on systems you own or are authorized to test.

### Authentication and session tests

- Reject missing, malformed, expired, and wrong-signature tokens.
- Reject tokens for a different audience or issuer.
- Enforce session timeout and invalidation after logout or password change.
- Limit repeated failed logins and reset attempts without revealing whether an account exists.

### Authorization tests

For each role and resource:

- Allowed action succeeds.
- Disallowed action is denied with the correct status.
- Access to another user's or tenant's object is denied.
- Direct object identifier guessing does not bypass checks.
- Admin functions reject normal users.

The most valuable test pattern: create two users in different tenants and verify that user A cannot read, change, or delete user B's data through every relevant endpoint.

### Input handling tests

- Quotes, angle brackets, script text, and control characters are stored and returned safely; parameterized queries prevent SQL/command injection.
- Unknown/extra fields are rejected or ignored per contract, and privileged known fields (for example `role`, `isAdmin`, `tenantId`) cannot be mass-assigned by callers.
- Cookie-authenticated state-changing endpoints enforce CSRF protections (token or Origin/Referer checks).
- Oversized payloads and deeply nested data are rejected by limits.
- Invalid types and boundary values return clean validation errors.
- File uploads restrict type and size and do not allow path traversal.
- Outbound URL parameters reject internal or disallowed destinations (SSRF tests).

### Fuzz testing (authorized defensive scope)

- Target parsers, decoders, validators, and API handlers that accept untrusted input.
- Run only in isolated local or staging sandboxes with strict CPU, memory, and runtime caps (never against production).
- Seed with valid corpus examples, record failing seeds for reproducibility, minimize crashing inputs, deduplicate root causes, and convert every confirmed defect into a permanent regression test.

### Error and data exposure tests

- Error responses do not include stack traces, SQL, secrets, or internal paths.
- Logs do not contain passwords, tokens, or full personal identifiers.
- Debug endpoints and test hooks are disabled in production configuration.

### AI and untrusted content tests

- Content containing instructions does not change the agent's role or trigger disallowed tools.
- Tool arguments are validated against policy in code.
- Sensitive actions require confirmation.

### Automated checks

- Run dependency audit and static analysis in CI.
- Add project-appropriate security linters to the pipeline.
- Track findings and fail on new critical or high-severity issues for reachable code (triage manually whenever reachability is uncertain).

## Reliability and Resilience Testing

### Failure injection

Verify behavior when dependencies fail:

- Dependency returns errors or timeouts.
- Dependency is slow within and beyond timeout.
- Network is interrupted mid-operation.
- Database connection drops or becomes read-only.
- Disk fills or files are missing.
- Queue is delayed, duplicated, or out of order.
- One instance dies during a rolling deployment.

Check that retries are bounded, errors are reported, state stays consistent, and the system recovers when the dependency returns.

### Recovery tests

- Restart a service and confirm in-flight work is handled or safely retried.
- Restore from backup and verify data integrity and access.
- Fail over to a secondary instance or zone and measure recovery.
- Confirm health checks remove unhealthy instances from traffic.
- Confirm alerts fire when a dependency fails.

### Data consistency checks

- Repeated or duplicate requests do not create duplicate records.
- Partial failures in multi-step operations do not leave inconsistent state.
- Idempotency keys behave correctly on retry.
- Concurrent updates to the same record do not corrupt data.

### Idempotency test pattern

1. Send a create or payment request with an idempotency key.
2. Send the same request again.
3. Confirm one resource exists and the second response is consistent.
4. Send the same key with different parameters and confirm rejection.

## Chaos and Production Testing Boundaries

- Prefer staging or dedicated test environments for failure injection.
- In production, use controlled experiments per the organization's policy and explicit approval, with monitoring and a stop plan.
- Never run destructive experiments on shared systems.

## Recording Results

For each resilience or security test, record: scenario, setup, action, observed result, expected result, pass or fail, and follow-up action. Keep evidence such as logs or response bodies with secrets redacted.

## Verification Checklist

- [ ] Authentication and session tests reject invalid, expired, and cross-audience tokens
- [ ] Negative authorization cases covered for each role
- [ ] Input abuse, mass-assignment, CSRF (where cookie-auth applies), and limit tests present
- [ ] AI/untrusted-content prompt-injection tests run where applicable
- [ ] Error responses and logs checked for leaks
- [ ] Dependency failure modes, idempotency, and data consistency tested with timeouts and bounded retries
- [ ] Recovery and restore paths verified; injected faults and test hooks cleaned up
- [ ] No destructive tests run without authorization
