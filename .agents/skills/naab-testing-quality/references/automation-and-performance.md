# Automation and Performance Testing Reference

Read this for test automation design, CI integration, flaky test handling, and performance or load testing.

## Writing Reliable Tests

### Structure

- Follow arrange, act, assert. Keep each phase short and clear.
- One behavior per test. Use descriptive names: "rejects expired token on protected route".
- Use factories with explicit values for the fields that matter to the test.
- Avoid shared mutable fixtures between tests. Create and clean up per test or per suite.

### Isolation

- Replace external services with test doubles only at the boundary. Prefer real databases or faithful containers for query tests (in-memory stand-ins may differ on SQL dialect, locking, and migrations).
- Control time with an injectable clock. Control randomness with a fixed seed.
- Avoid depending on test execution order. Run in random order periodically to detect coupling.
- Wait for conditions, not fixed sleeps. Use polling with a timeout.

### Assertions

- Assert observable outcomes and important side effects.
- Avoid asserting on private methods or call counts of internal helpers unless the interaction is the contract.
- Assert error type and message for failure paths where clients rely on them.
- Make failure messages useful: include inputs and actual values.

## Flaky Test Handling

Symptoms: passes locally but fails in CI, fails intermittently, depends on timing or order.

Common causes and fixes:

- Timing and sleeps: wait on conditions or events.
- Shared state or data: isolate per test with unique data.
- Uncontrolled time or randomness: inject or freeze.
- Test order dependency: remove shared setup and teardown state.
- External network: replace with a local double.
- Resource contention and parallel test collisions: use unique ports, databases, or namespaces.

Do not retry tests to hide flakiness. Quarantine with an owner and fix or remove within a deadline.

**Worked example — flaky integration test triage:**

1. *Symptom:* order-creation test passes locally, fails ~10% in parallel CI with duplicate key errors.
2. *Diagnosis:* fixed test IDs collided across shards; test also waited with a 500 ms sleep for an async event.
3. *Fix:* generate unique per-test IDs, replace fixed sleep with bounded polling on the persisted state, and re-run 20× in random order before un-quarantining.

### Accessibility automation and limits

- Run automated checks (semantic landmarks, form labels, ARIA attributes, contrast) in UI CI suites as a baseline.
- Automated tools catch only a subset of accessibility issues — pair them with manual keyboard-only navigation, focus-order checks, and screen-reader spot checks against current WCAG criteria.

## CI Test Integration

- Run fast checks on every push or pull request: lint, type check, unit tests.
- Run integration tests on pull requests or merges depending on runtime cost.
- Run end-to-end and full regression before release or on a schedule.
- Parallelize test suites by shard or module. Keep ordering deterministic where shared resources exist.
- Pin test tool versions and cache dependencies by lockfile hash; never cache test results blindly across changed inputs or environments (only via strict content-addressed input hashing if supported).
- Publish reports and artifacts (logs, screenshots, coverage) for failed runs.
- Fail the pipeline on test failures; do not allow silent skips.

## Performance Testing

### Define goals first

- Target metric: response time percentiles (p50, p95, p99), throughput, error rate, resource limits.
- Workload model: request mix, number of users, ramp-up, steady state, spike, and duration.
- Environment: hardware, data size, network, and dependencies must be representative. State differences from production.

### Test types

| Type | Question |
|---|---|
| Baseline | What is current performance for a defined workload? |
| Load test | Does the system meet targets at expected peak traffic? |
| Stress test | Where does it break, and how does it fail? |
| Spike test | How does it handle a sudden burst? |
| Soak test | Do leaks or degradation appear over time? |
| Scalability test | How does performance change as load or resources grow? |

### Procedure

1. Establish a baseline on the target build.
2. Run the test with one variable changed at a time.
3. Record latency percentiles, error rate, throughput, and server resource use.
4. Identify saturation points: CPU, memory, database, connection pool, network, queue.
5. Compare with targets and baseline. Report limitations of the environment.

### Safety

- Never load-test production without explicit approval and coordination.
- Use isolated environments with production-like data volume where possible.
- Monitor the target and stop the test if it affects shared systems.
- Redact secrets in test scripts and logs.

## Example Thresholds

Set targets explicitly with the requester, for example:

- p95 latency under 300 ms for a read endpoint at target traffic.
- Error rate under 0.1% during steady state.
- No unbounded or sustained upward memory growth after warm-up over a one-hour soak at normal load.
- Database connection pool stays below 80% during peak.

These are illustrative; real targets depend on the product requirements.

## Verification Checklist

- [ ] Tests run reliably in CI, locally, and in random order where supported
- [ ] No fixed sleeps in new tests
- [ ] New tests fail when the behavior is broken
- [ ] Performance test environment, workload, and production-capacity limitations documented
- [ ] Baseline and result recorded with percentiles and error rate
- [ ] Untested paths disclosed; flaky tests tracked with owner and deadline
