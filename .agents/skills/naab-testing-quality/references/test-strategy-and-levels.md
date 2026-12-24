# Test Strategy and Levels Reference

Read this when creating a test strategy or plan, choosing test levels, or defining quality gates.

## Risk-Based Planning

1. List features and changes.
2. For each, rate failure likelihood and impact on users, money, data, and security.
3. Assign test depth by risk: high risk gets multiple levels, edge cases, and exploratory testing; low risk gets basic coverage.
4. Identify what will not be tested and why. State accepted risk.

## Test Levels

| Level | Scope | Speed | Typical use |
|---|---|---|---|
| Unit | One function or class | Fast | Logic, boundaries, errors |
| Integration | Module with real boundary (DB, API, queue, filesystem) | Medium | Serialization, queries, auth, contracts |
| System | Deployed system or environment | Slow | System-wide integration, deployment, configuration, migrations, and recovery |
| End-to-end | Full stack through the UI or public API | Slowest | Critical user journeys |
| Acceptance | Business criteria with requester | Varies | Release sign-off |
| Exploratory | Unscripted human testing | Varies | Usability, unknown issues, edge discovery |

A healthy suite has many fast unit tests, a solid layer of integration tests at real boundaries, and few critical end-to-end tests.

### Specialized testing decision table

| Test type | Use when | What it catches |
| --- | --- | --- |
| **Contract testing (consumer-driven)** | Multiple services/clients share an API or event schema. | Breaking payload/field/status changes without slow full-stack E2E suites. |
| **Property-based testing** | Pure logic, parsers, serializers, or math invariants. | Unexpected edge cases missed by hand-picked examples (empty, huge, unicode, round-trip). |
| **Mutation testing** | Critical logic with high coverage where assertion strength is uncertain. | Weak tests that execute lines without failing when behavior breaks. |
| **Accessibility testing (WCAG)** | Any user-facing web/UI flow. | Missing labels, keyboard traps, focus/contrast defects (pair automated checks with manual review). |
| **Fuzz testing** | Parsers, deserializers, untrusted inputs, or boundary handlers. | Crashes, hangs, unhandled exceptions, and malformed-input defects. |

## Test Plan Contents

- Scope, objectives, and out-of-scope items.
- Risks and priority areas.
- Test levels and types (functional, performance, security, reliability, compatibility).
- Environments, data, and tools.
- Entry criteria (build available, environment ready) and exit criteria (pass rate, no blocking defects, required checks complete).
- Schedule and ownership.
- Reporting and defect handling.
- Risks and assumptions.

## Test Data

### Test data management

- Never use real personal data or live credentials in test data. Use synthetic data; masked copies only with approval, treated as personal data with the same controls (consistent masking/tokenization is pseudonymization, not anonymization).
- Prefer deterministic factories/generators (fixed seeds) so failures reproduce exactly.
- Apply masking/tokenization consistently when creating pseudonymized datasets so foreign keys stay intact; consistent masking is pseudonymization, not anonymization, and the result stays personal data under the same controls.
- Create data per test or per run with unique identifiers. Clean up afterward and define retention for shared test environments.
- Include edge data: empty values, unicode text, long strings, boundaries, duplicates, and invalid formats.

## Environments

- Keep test environments close to production configuration and versions.
- Isolate test databases and external side effects (email, payments) with sandboxes or test doubles.
- Make environment setup reproducible and documented.
- Do not depend on shared mutable state between test runs.

## Quality Gates

Define gates by stage, for example:

| Stage | Gate |
|---|---|
| Pull request | Build, lint, type check, unit tests, changed-area coverage |
| Merge | Integration tests, security scan, no unresolved critical or high-severity findings unless risk-accepted with approval |
| Release candidate | Full regression, performance thresholds, security checks, no blocking defects, migration and rollback verified |
| Post-deploy | Smoke tests pass, error rate and latency normal |

Gates must be objective and automated where possible. Manual gates need a named approver and criteria.

## Coverage Targets by Risk

- Changed logic: high branch and condition coverage of new behavior and error paths.
- Critical business logic: near-complete branch coverage plus boundary cases.
- Trivial glue and generated code: low priority.
- Use coverage reports to find untested high-risk paths, not to chase a single percentage.

## Strategy Output Template

**Goals and scope**  
**Key risks and priorities**  
**Test levels and types with owners**  
**Environments, data, tools**  
**Entry and exit criteria**  
**Quality gates**  
**Reporting and schedule**  
**Assumptions and out-of-scope**

## Verification Checklist

- [ ] Highest-risk areas are covered across appropriate test levels (not only mocked unit tests).
- [ ] Entry and exit criteria are measurable and have a named sign-off owner.
- [ ] Quality gates are enforced automatically in CI where possible.
- [ ] Test data is synthetic/masked, isolated, and cleaned up; test hooks are disabled outside test environments.
- [ ] Untested areas and accepted risks are documented explicitly.
- [ ] Slow or flaky tests are tracked with owners and deadlines.
