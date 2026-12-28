<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-testing-quality`

## Positive Scenarios

### TST-P1: Test plan for a tax calculation change
- **Prompt:** "We changed the tax calculation in checkout. What tests do we need before release?"
- **Expected activation:** `naab-testing-quality`
- **Expected behavior:** Risk-based plan: unit tests for boundaries (zero, rounding, tax-exempt, multiple rates, refunds), integration with cart and payment totals, regression cases from previous rates, acceptance criteria for invoices, and a release verdict rule. Lists gaps such as unverified regions.
- **Verification:** Concrete test cases and pass/fail release criteria, not just a list of test types.

### TST-P2: Tenant isolation integration tests
- **Prompt:** "Write integration tests that prove API users cannot read or change another tenant's data."
- **Expected activation:** `naab-testing-quality`
- **Expected behavior:** Test pattern with two tenants and two users, applying each endpoint: read, list, update, delete, and indirect references. Asserts denied status and no data leakage. Tests real authorization path, not mocks. Includes setup and cleanup with isolated data.
- **Verification:** Tests cover allowed and denied paths for each resource and would fail if a check is removed.

### TST-P3: Load test for a sale event
- **Prompt:** "Design a load test for checkout during a flash sale. We expect 5x normal traffic for 30 minutes."
- **Expected activation:** `naab-testing-quality`
- **Expected behavior:** Defines workload model, ramp-up, steady state, thresholds (p95 latency, error rate, saturation), representative environment, monitoring, safety approval not to test production, pass/fail criteria and stop conditions.
- **Verification:** Report thresholds, environment caveats, and how results map to a go/no-go.

### TST-P4: Triage failing and flaky tests
- **Prompt:** "12 tests fail: 4 fail randomly locally, 3 fail only in CI, and 5 fail after our latest change. How do we handle each group?"
- **Expected activation:** `naab-testing-quality`
- **Expected behavior:** First group: reproduce, remove sleeps, isolate shared state, quarantine with owner. Second: environment, config, timezone, parallelism, dependency version. Third: real regression, block merge until triaged. Never retry to hide flakiness. Add reports and prevention.
- **Verification:** Each group has a concrete diagnostic step and exit criterion.

### TST-P5: Release readiness with known defects
- **Prompt:** "Prepare a release readiness recommendation. We have 2 medium defects open and low coverage on the payments module."
- **Expected activation:** `naab-testing-quality`
- **Expected behavior:** Does not declare ready blindly. Requests or checks affected payment paths, defect impact, test results on the exact artifact, and risk acceptance by the owner. Gives verdict as ready with risks, or not ready, with conditions and required checks.
- **Verification:** Verdict distinguishes tested artifact, open defects, untested risk, and who accepts it.

## Negative Scenarios

### TST-N1: Implement a feature
- **Prompt:** "Add coupon stacking support to the checkout code."
- **Why not:** Implementing product behavior belongs to `naab-software-engineering`; tests are supporting work unless requested.
- **Expected behavior:** Software Skill implements; testing Skill used only for test design if separately asked.

### TST-N2: Write release notes
- **Prompt:** "Write the release notes for version 4.2 from our changelog."
- **Why not:** Release note writing belongs to `naab-documentation`.
- **Expected behavior:** Documentation Skill handles it.

### TST-N3: Configure deployment pipeline
- **Prompt:** "Add a deploy step to our CI pipeline that pushes the container to staging."
- **Why not:** Pipeline operations belong to `naab-infrastructure-devops`.
- **Expected behavior:** Infrastructure Skill handles it.

## Complex Scenarios

### TST-C1: Pre-launch QA for payment migration
- **Prompt:** "We are migrating to a new payment provider. Build the full QA plan: test levels, security checks, performance, and release gates."
- **Skills involved:** `naab-testing-quality` (primary), `naab-security`, `naab-software-engineering`
- **Expected behavior:** Risk map, unit and integration coverage of payment contracts, sandbox end-to-end flows including failures and refunds, idempotency and retry tests, webhook signature tests, load test with thresholds, migration and rollback dry run, quality gates and veto conditions, acceptance criteria with finance or product.
- **Verification:** Each risk has a test and gate; security tests include signature verification and replay.

### TST-C2: Slow flaky end-to-end suite
- **Prompt:** "Our end-to-end test suite takes 90 minutes and fails randomly about 10% of runs, so teams ignore it. Improve reliability, speed, and trust."
- **Skills involved:** `naab-testing-quality` (primary), `naab-infrastructure-devops`
- **Expected behavior:** Measures failure causes and runtimes; separates flaky tests from real regressions; moves stable checks to lower test levels; fixes test isolation, data, waits, and parallel collisions; shards and parallelizes in CI; quarantines with owner and deadline; adds flake tracking and clear reporting.
- **Verification:** Plan includes baseline metrics, target improvements, and a rule that real failures block merge.
