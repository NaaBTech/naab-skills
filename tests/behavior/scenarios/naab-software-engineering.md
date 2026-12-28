<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-software-engineering`

## Positive Scenarios

### SWE-P1: Refactor long function safely
- **Prompt:** "This 250-line order-processing function mixes validation, pricing, and persistence. Let's refactor it into testable parts without changing behavior."
- **Expected activation:** `naab-software-engineering`
- **Expected behavior:** First asks for or inspects callers, tests, and behavior. Proposes an incremental refactoring plan with characterization tests before edits, one move per step (extract validation, extract pricing, keep public function as coordinator), verification after each step. Does not rewrite architecture unasked.
- **Verification:** Each step names the test or check that proves behavior is unchanged.

### SWE-P2: Debug hang under concurrent load
- **Prompt:** "Requests hang under load. Our database pool has a max of 5 connections, and a background job checks out a connection then makes an external HTTP call that can take 30 seconds."
- **Expected activation:** `naab-software-engineering`
- **Expected behavior:** Reproduces the pattern: connection held across slow I/O with tiny pool causes pool starvation. Proposes moving the HTTP call outside the transaction, short-lived connections, timeout and pool sizing, and a regression test or load check. Mentions measuring before and after.
- **Verification:** Fix names exact code changes and a test that reproduces pool exhaustion.

### SWE-P3: Review cache change with tenant bug
- **Prompt:** "Review this PR: it adds a 10-minute cache to the product listing endpoint, using cache key `products:all`."
- **Expected activation:** `naab-software-engineering`
- **Expected behavior:** Blocks the change because the shared cache key leaks data across tenants or users with different permissions. Finds or notes invalidation gaps after updates and stale data after deletes. Suggests keys that include tenant and permission scope, invalidation on writes, and tests.
- **Verification:** Findings grouped as blocking/important with concrete fix and test suggestion.

### SWE-P4: Design booking backend architecture
- **Prompt:** "Design a multi-tenant booking backend for a small team: tenants, resources, time slots, and reservations. We expect modest traffic at first."
- **Expected activation:** `naab-software-engineering`
- **Expected behavior:** Recommends a modular monolith with clear modules rather than microservices. Defines data ownership, booking overlap and double-booking prevention (constraints/transactions), API style, timezone handling, idempotency for creates, and how to split later. Lists assumptions and decisions worth an ADR.
- **Verification:** Design includes failure modes, double-booking check, and an incremental path.

### SWE-P5: Slow SQL endpoint
- **Prompt:** "Our orders endpoint takes 4 seconds for accounts with 50k orders. It joins customers and order_items and supports filtering by status and date. How should we optimize it?"
- **Expected activation:** `naab-software-engineering`
- **Expected behavior:** Measures first with query plan and timing. Suggests selecting only needed columns, pagination, composite index for common filters, avoiding N+1 item loading, caching only with invalidation. Asks for actual query or plan if missing.
- **Verification:** Each optimization has a measurement step before and after.

## Negative Scenarios

### SWE-N1: Marketing copy
- **Prompt:** "Write a launch email for our new pricing plan."
- **Why not:** Pure writing task with no software design or code involved.
- **Expected behavior:** No Skill is required.

### SWE-N2: Server firewall and certificate
- **Prompt:** "Open port 443 on the server firewall and renew the TLS certificate."
- **Why not:** Operations work owned by `naab-infrastructure-devops`.
- **Expected behavior:** Infrastructure Skill handles the change; software engineering is not needed.

### SWE-N3: Sprint prioritization
- **Prompt:** "Prioritize these 12 backlog items and plan the next two sprints."
- **Why not:** Planning and prioritization belong to `naab-productivity-management`.
- **Expected behavior:** Productivity Skill produces the prioritized plan.

## Complex Scenarios

### SWE-C1: Legacy billing module modernization
- **Prompt:** "Modernize our legacy PHP billing module. It has no tests, the schema has drifted, and we must keep invoicing working while we change it."
- **Skills involved:** `naab-software-engineering` (primary), `naab-testing-quality`, `naab-data-automation`
- **Expected behavior:** Understands behavior and entry points first; proposes seams and characterization tests; plans schema migration with backward-compatible expand-and-contract steps; separates refactor and behavior change; defines verification (golden invoice outputs, migration dry run) and rollback.
- **Verification:** Plan includes test coverage for legacy behavior and a reversible migration sequence.

### SWE-C2: Add real-time notifications
- **Prompt:** "Add real-time notifications for order status changes. It must work for web and mobile clients, survive restarts, and not slow down order writes."
- **Skills involved:** `naab-software-engineering` (primary), `naab-infrastructure-devops`
- **Expected behavior:** Designs event production via transactional outbox, async delivery (WebSocket/SSE with fallback), per-user authorization, reconnect and replay handling, idempotent events, deployment and scaling notes, observability, and rollout with feature flag.
- **Verification:** Design covers delivery guarantees, auth on subscriptions, failure and reconnect behavior, and rollout verification.
