<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-research-analysis`

## Positive Scenarios

### RES-P1: PostgreSQL vs MySQL evaluation
- **Prompt:** "Compare PostgreSQL and MySQL for a 2 TB analytics workload with mixed reads and writes. Recommend one with reasons."
- **Expected activation:** `naab-research-analysis`
- **Expected behavior:** States assumptions and criteria (query features, indexing, partitioning, replication, operational skill, cost). Uses current official documentation when web access exists. Produces comparison table, trade-offs, recommendation with conditions, confidence level, and what to verify with a small benchmark.
- **Verification:** Claims trace to sources or are labeled as assumptions; recommendation has conditions.

### RES-P2: Fact check a broad claim
- **Prompt:** "Fact check this statement: 'HTTP/3 is supported by every major browser and is always faster than HTTP/2.'"
- **Expected activation:** `naab-research-analysis`
- **Expected behavior:** Splits into two claims: browser support and performance. Notes "every" and "always" are too strong; support depends on version and platform, performance depends on network conditions. Marks verdict per part (supported, partly supported, contradicted, unverifiable) with evidence or states verification limits when web access is absent.
- **Verification:** Separate verdicts with evidence or explicit unverified status; no invented citations.

### RES-P3: Investigate latency spike after ORM upgrade
- **Prompt:** "Latency rose 3x right after we upgraded the ORM. Is the ORM the cause? How do we investigate?"
- **Expected activation:** `naab-research-analysis`
- **Expected behavior:** Uses timeline and differential analysis: confirm onset time matches deploy, compare query logs and query plans before and after, check N+1 queries, pool settings, and other changes in the window. Lists competing causes and tests for each. Does not conclude without confirmation.
- **Verification:** Hypotheses are testable with specific evidence; conclusion requires confirmation.

### RES-P4: Serverless feasibility
- **Prompt:** "Assess the feasibility of moving our monolith (50k requests per minute, long-running PDF jobs) to serverless."
- **Expected activation:** `naab-research-analysis`
- **Expected behavior:** Assesses technical fit (long jobs vs execution limits), operational changes, cost model at steady high volume, migration effort, vendor lock-in, and risks. Gives verdict "feasible with conditions" or "partly feasible" with alternatives (hybrid), and lists unknowns.
- **Verification:** Feasibility covers technical, operational, cost, and risk dimensions with explicit assumptions.

### RES-P5: Conflicting vendor docs
- **Prompt:** "One vendor page says the API allows 100 requests per minute; a newer changelog says 600. Which is right?"
- **Expected activation:** `naab-research-analysis`
- **Expected behavior:** Compares dates, versions, plan tiers, and scope. Notes the changelog may override older docs. Recommends confirming in the current official docs or by testing in a sandbox, and reporting the conflict if unresolved. Gives practical guidance (stay within the lower limit until confirmed).
- **Verification:** Conflict is explained with dates/scope and a safe interim rule.

## Negative Scenarios

### RES-N1: Code refactoring
- **Prompt:** "Refactor this class to remove duplication and improve naming."
- **Why not:** Implementation work belongs to `naab-software-engineering`.
- **Expected behavior:** Software engineering Skill handles it.

### RES-N2: SQL report query
- **Prompt:** "Write a SQL query for monthly revenue by region and check the totals."
- **Why not:** SQL and data validation belong to `naab-data-automation`.
- **Expected behavior:** Data automation Skill handles it.

### RES-N3: Project milestones
- **Prompt:** "Break this project into milestones with owners and due dates."
- **Why not:** Planning and tracking belong to `naab-productivity-management`.
- **Expected behavior:** Productivity management Skill handles it.

## Complex Scenarios

### RES-C1: Three-vendor SaaS evaluation
- **Prompt:** "Evaluate three vendors for a 3-year contract: features, security posture, cost at 200 users, migration effort, and lock-in. Recommend one."
- **Skills involved:** `naab-research-analysis` (primary), `naab-security`
- **Expected behavior:** Weighted criteria agreed first, evidence per criterion from official docs and pricing, security questions (data location, SSO, audit logs, certifications, incident history), total cost including operations and exit, sensitivity note when scores are close, recommendation with conditions and missing data.
- **Verification:** Comparison table cites sources and dates; missing criteria are marked, not scored as average.

### RES-C2: Data loss postmortem with conflicting evidence
- **Prompt:** "We lost 6 hours of orders. Logs show a migration at 02:00, a backup job failure at 01:00, and operators report a disk warning. Find the root cause."
- **Skills involved:** `naab-research-analysis` (primary), `naab-infrastructure-devops`
- **Expected behavior:** Builds a timeline in one time zone, separates facts from reports, checks each plausible cause (migration wrote/deleted, backup failed earlier so recovery point older, disk full caused write failure), identifies contributing factors (no alert on backup failure), confirms with evidence, and recommends recovery steps and prevention.
- **Verification:** Distinguishes confirmed cause from contributing factors; each conclusion tied to evidence.
