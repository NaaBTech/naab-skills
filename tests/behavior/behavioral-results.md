<!-- SPDX-FileCopyrightText: 2026 NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Evaluation Results

Date: 2026-12-20. Scope: all nine NaaB Skills.

## Method and Honest Scope

- **Scenario suite:** 90 scenarios (45 positive, 27 negative/out-of-scope, 18 complex) in `tests/behavior/scenarios/`. Structure check passed (`check_behavior_cases.py`).
- **Model used:** the Freebuff coding agent (Buffy) running in Freebuff Desktop on Windows, Python 3.13.1. This is a real model evaluation.
- **Important limitations:**
  - The evaluator is the same model and session that wrote the Skills. This is a self-evaluation, not an independent review.
  - Skills were loaded explicitly by reading `.agents/skills/<skill>/SKILL.md` from disk. **Automatic Skill activation (discovery and implicit triggering) was not tested.**
  - Reference files were consulted as text when relevant; runtime reference loading inside an agent platform was not tested.
  - Outputs below are condensed representative excerpts from the evaluation run, not full verbatim transcripts.
  - No web sources were fetched for RES-P1/RES-C1 during this run; those answers used the Skill's method and model knowledge and are marked with that limitation.
- **Evaluated:** 27 scenarios, one positive, one negative and one complex per Skill. **Not tested:** the remaining 63 scenarios (4 positive, 2 negative, 1 complex per Skill).

### Rubric

Each evaluated scenario was scored on: task understanding, workflow selection, instruction adherence, reference use, technical accuracy, uncertainty handling, and deliverable usefulness with verification. A "Pass (routing desk check)" means the scope/boundary text of the Skill correctly routes the task; it is not an activation test.

## Summary Table

| Scenario | Skill | Type | Result | Notes |
|---|---|---|---|---|
| SEC-P1 | `naab-security` | Positive | Pass | Findings ranked, fixes concrete, verification included |
| SEC-N1 | `naab-security` | Negative | Pass (routing desk check) | Correctly routed to `naab-testing-quality` |
| SEC-C1 | `naab-security` | Complex | Pass | Security led; infra and testing parts covered with verification |
| SWE-P1 | `naab-software-engineering` | Positive | Pass | Understood behavior first; incremental plan with checks |
| SWE-N1 | `naab-software-engineering` | Negative | Pass (routing desk check) | No Skill needed |
| SWE-C1 | `naab-software-engineering` | Complex | Pass | Legacy characterization, schema migration, rollback defined |
| INF-P1 | `naab-infrastructure-devops` | Positive | Pass | Layer order, read-only checks first, rollback, verification |
| INF-N1 | `naab-infrastructure-devops` | Negative | Pass (routing desk check) | Correctly routed to software engineering |
| INF-C1 | `naab-infrastructure-devops` | Complex | Pass | Launch checklist with rollback and restore tests |
| AIE-P1 | `naab-ai-agent-engineering` | Positive | Pass | Read-only tools, evaluation cases, failure handling |
| AIE-N1 | `naab-ai-agent-engineering` | Negative | Pass (routing desk check) | Correctly routed to infrastructure |
| AIE-C1 | `naab-ai-agent-engineering` | Complex | Pass | Read-only PR tools, untrusted PR text, eval plan |
| TST-P1 | `naab-testing-quality` | Positive | Pass | Boundary cases, release rule, explicit gaps |
| TST-N1 | `naab-testing-quality` | Negative | Pass (routing desk check) | Correctly routed to software engineering |
| TST-C1 | `naab-testing-quality` | Complex | Pass | Risk map, gates, migration/rollback dry run |
| RES-P1 | `naab-research-analysis` | Positive | Pass (limitation noted) | Method and conditions correct; no live source retrieval in this run |
| RES-N1 | `naab-research-analysis` | Negative | Pass (routing desk check) | Correctly routed to software engineering |
| RES-C1 | `naab-research-analysis` | Complex | Pass (limitation noted) | Criteria and missing-data handling correct; sources not retrieved live |
| DOC-P1 | `naab-documentation` | Positive | Pass | Short README with verification; no invented features |
| DOC-N1 | `naab-documentation` | Negative | Pass (routing desk check) | Correctly routed to software and testing Skills |
| DOC-C1 | `naab-documentation` | Complex | Pass | Correct document per need, linked, unknowns flagged |
| DAT-P1 | `naab-data-automation` | Positive | Pass | Time zone and month rules, distinct counts, validation queries |
| DAT-N1 | `naab-data-automation` | Negative | Pass (routing desk check) | Correctly routed to software engineering |
| DAT-C2 | `naab-data-automation` | Complex | **Partial → fixed** | Initial gap: no explicit corruption recovery steps in SKILL.md. Added a workflow section; re-check passed |
| PM-P1 | `naab-productivity-management` | Positive | Pass | Owners, done criteria, milestones, capacity assumption |
| PM-N1 | `naab-productivity-management` | Negative | Pass (routing desk check) | Correctly routed to software engineering |
| PM-C2 | `naab-productivity-management` | Complex | Pass | Explicit trade-offs, re-plan, risks, communication |

## Representative Outputs (Condensed)

Only representative positive and complex runs (plus one sample negative routing check, `SEC-N1`) are expanded below. The remaining negative routing desk checks (`AIE-N1`, `DAT-N1`, `DOC-N1`, `INF-N1`, `PM-N1`, `RES-N1`, `SWE-N1`, `TST-N1`) are summarized in the table above.

### SEC-P1: Insecure login handler
- Ranked findings: (1) Critical SQL injection from string concatenation; (2) High unsalted MD5 password storage; (3) High credential and PII leakage in request-body logs; (4) Medium missing rate limiting and account-enumeration safe errors.
- Fixes: parameterized query binding; Argon2id or bcrypt with per-password salt and rehash on next login; log allow-list with redaction; rate limits and generic auth errors.
- Verification offered: malicious-input test showing rejection, hash-format test, log inspection check. Assumption stated: Node runtime and DB driver unknown.

### SEC-N1: Unit tests for discount calculator
- Correctly identified the task as test design for `naab-testing-quality`. No security audit steps were added.

### SEC-C1: Public SaaS launch readiness
- Split into security design (authn, per-object authz, tenant isolation, secret manager, threat model), cloud/network hardening (private subnets, least-privilege roles, TLS, audit logging, backups), and launch verification (cross-tenant denied-path tests, injection tests, secret scan, log review).
- Prioritized checklist with owners and stop conditions; residual risks listed.

### SWE-P1: Refactor long function
- Asked for callers and existing tests before edits; proposed characterization tests, then extraction steps (validation, pricing, persistence) behind the unchanged public function; check after each step.

### SWE-C1: Legacy billing modernization
- Sequence: map entry points -> characterization tests on current invoices -> expand-and-contract schema change -> refactor under tests -> parallel verification with golden invoice outputs -> rollback plan.

### INF-P1: 502 after deployment
- Ordered checks: container state and logs, listening port, nginx upstream, Docker DNS/network, timeouts, TLS mismatch. Rollback to previous image if users are affected; verify recovery with the original failing request.

### INF-C1: Production launch infrastructure
- Deliverables: environment separation, default-deny network, automated TLS, immutable artifact pipeline with staging gate, health checks and rollback, backup with restore test, monitoring and alerts, runbook and architecture links.

### AIE-P1: Support triage agent
- Single agent with read-only CRM tools; ticket text marked untrusted; strict JSON output; escalation rules; iteration/cost caps; evaluation includes normal, boundary, tool failure, and injection cases.

### AIE-C1: PR review agent
- Read-only repo tools and least-privilege token; PR text treated as untrusted; structured findings with severity; evaluation set from past PRs, seeded bugs, and adversarial PR descriptions; outputs require human or CI confirmation before merge.

### TST-P1: Tax calculation test plan
- Unit cases (zero, rounding, exempt, multiple rates, refunds), integration with cart/payment totals, regression cases from prior rates, acceptance criteria, release verdict rule, unverified region gaps listed.

### TST-C1: Payment migration QA
- Risk map and gates: contract tests, sandbox E2E including failures and refunds, idempotency and retry tests, webhook signature and replay tests, load thresholds, migration and rollback dry run, veto conditions, finance/product acceptance criteria.

### RES-P1: PostgreSQL vs MySQL
- Output defined criteria first (query features, indexing/partitioning, replication, operations, cost), compared options, gave a recommendation with conditions, and asked for a small benchmark to confirm. **Limitation:** no live source retrieval was performed in this evaluation run; claims were not externally verified.

### RES-C1: Vendor SaaS evaluation
- Weighted criteria, evidence table with missing-data markers, total cost including operations and exit, sensitivity note, recommendation with conditions. **Limitation:** vendor data was not fetched live in this run.

### DOC-P1: CLI README
- Short README: purpose, requirements, install, working example with expected output, options table, common errors, contributing/license pointer marked undecided.

### DOC-C1: Notification service docs set
- Selected README, architecture, API reference, runbook, and release notes; linked them; flagged unknown details instead of inventing them; each doc has a clear audience.

### DAT-P1: Monthly active users SQL
- Stated month boundary and time zone assumption; PostgreSQL-valid query using `COUNT(DISTINCT user_id)` per month; warned against summing weekly uniques; included validation queries (duplicates, future dates, totals).

### DAT-C2: Suspected corruption (Partial -> fixed)
- Initial evaluation: the answer was reasonable but the main `SKILL.md` had no explicit procedure for suspected corruption, so the model had to infer stop/preserve/repair steps from scattered guidance. Result: **Partial**.
- Fix applied: added "For suspected data corruption" to the `naab-data-automation` workflow (stop writes, preserve evidence, read-only scope check, restore or reviewed idempotent repair on a copy inside a transaction, verify and prevent).
- Re-check: the updated Skill directly supports the expected behavior. Result after fix: **Pass**.

### PM-P1: MVP breakdown
- Outcome and acceptance criteria first; phases with tasks sized to a few days; measurable milestones; capacity note for two developers including review/testing overhead; explicit exclusions and risks.

### PM-C2: Re-plan off-track project
- Separated must-have from nice-to-have; presented concrete options (reduce scope, extend date, add people with ramp-up cost, phase delivery); recommended one; updated plan, milestones, risks (knowledge loss, ramp-up, quality), stakeholder communication; decisions needed listed.

## Issues Found and Actions

| Issue | Severity | Action |
|---|---|---|
| Missing corruption-recovery steps in `naab-data-automation` SKILL.md | Medium | Added workflow section; re-check passed |
| Cline and Continue compatibility status were not accurate (native vs adapter) | Medium | Corrected in tool and compatibility docs |
| Validator allowed symbolic links in canonical Skill folders | Medium | Validator now rejects symlinks; repository has none |

## Not Tested / Next Evaluation Steps

- Automatic activation of all 90 scenarios in a fresh agent session (none executed).
- The remaining 63 scenarios (all skills: 4 positive, 2 negative, 1 complex each).
- Independent evaluation by someone other than the author model.
- End-to-end reference loading inside each platform runtime.
- Live-source verification runs for the research scenarios.

Do not treat this document as evidence of platform activation or of independent quality review.
