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
| System | Deployed system or environment | Slow | Configuration, migrations, end-to-end behavior |
| End-to-end | Full stack through the UI or public API | Slowest | Critical user journeys |
| Acceptance | Business criteria with requester | Varies | Release sign-off |
| Exploratory | Unscripted human testing | Varies | Usability, unknown issues, edge discovery |

A healthy suite has many fast unit tests, a solid layer of integration tests at real boundaries, and few critical end-to-end tests.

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

- Use synthetic or anonymized data. Never use live personal data without authorization.
- Create data per test or per run with unique identifiers. Clean up afterward.
- Use factories or fixtures with clear defaults and explicit overrides.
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
| Merge | Integration tests, security scan, no new high-severity findings |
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

## Review Questions

- Are the highest-risk areas tested deeply enough?
- Are there real boundary tests that mocks cannot cover?
- Can a developer run the main checks quickly before pushing?
- Do gates block release on the right conditions?
- Is test data safe and isolated?
- Are slow or flaky tests handled with owners?
