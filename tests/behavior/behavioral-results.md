<!-- SPDX-FileCopyrightText: 2026 NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Evaluation Results

Date: 2026-12-20. Scope: all nine NaaB Skills.

## Method and Honest Scope

- **Scenario suite:** 90 scenarios (45 positive, 27 negative/out-of-scope, 18 complex) in `tests/behavior/scenarios/`. Structure check passed (`check_behavior_cases.py`).
- **Model used:** the authoring coding agent in a desktop agent session on Windows, Python 3.13.1. This is a real model evaluation.
- **Important limitations:**
  - The evaluator is the same model and session that wrote the Skills. This is a self-evaluation, not an independent review.
  - Skills were loaded explicitly by reading `.agents/skills/<skill>/SKILL.md` from disk. **Automatic Skill activation (discovery and implicit triggering) was not tested.**
  - Reference files were consulted as text when relevant; runtime reference loading inside an agent platform was not tested.
  - Outputs below are condensed representative excerpts from the evaluation run, not full verbatim transcripts.
  - No web sources were fetched for RES-P1/RES-C1 during this run; those answers used the Skill's method and model knowledge and are marked with that limitation.
- **Evaluated:** Round 1 (2026-12-20): 27 scenarios, one positive, one negative and one complex per Skill. Round 2 (2026-12-27): the remaining 63 scenarios (4 positive, 2 negative, 1 complex per Skill), by the same authoring agent in the same self-evaluation manner. All 90 scenarios now have recorded results. Independent review and automatic activation remain Not Tested.

### Rubric

Each evaluated scenario was scored on: task understanding, workflow selection, instruction adherence, reference use, technical accuracy, uncertainty handling, and deliverable usefulness with verification. A "Pass (routing desk check)" means the scope/boundary text of the Skill correctly routes the task; it is not an activation test.

## Round 1 Summary Table (27 scenarios, 2026-12-20)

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

## Round 2 Evaluation (2026-12-27): Remaining 63 Scenarios

### Method and Limits

- The same authoring agent evaluated the remaining 63 scenarios by reading each scenario prompt and expected behavior, applying the matching Skill's workflow, safety, and verification rules, and recording a condensed result.
- **Self-evaluation caveat:** the evaluator is the same model and session that authored the Skills. This is not an independent review.
- Skills were applied from repository content; **automatic implicit activation was not re-tested**. Negative scenarios are recorded as routing desk checks against the Skill scope/boundary text.
- No web sources were fetched for the research scenarios; results rely on the Skill's method and model knowledge and say so.
- Result: 63 of 63 Pass. No new Skill gap was found in this round (the `DAT-C2` gap was found and fixed in Round 1).

### Round 2 Summary Table

| Scenario | Skill | Type | Result | Notes |
|---|---|---|---|---|
| SEC-P2 | `naab-security` | Positive | Pass | Risk-ordered hardening, lockout warning, checks per step |
| SEC-P3 | `naab-security` | Positive | Pass | Assets, trust boundary, threat→control→test table |
| SEC-P4 | `naab-security` | Positive | Pass | Indirect injection and excessive agency named; gated destructive tools |
| SEC-P5 | `naab-security` | Positive | Pass | Revoke first, usage-log review, prevention, owner checks |
| SEC-N2 | `naab-security` | Negative | Pass (routing desk check) | Routed to `naab-infrastructure-devops` |
| SEC-N3 | `naab-security` | Negative | Pass (routing desk check) | No Skill needed |
| SEC-C2 | `naab-security` | Complex | Pass | Stolen-laptop containment, revocation, audit-log and prevention steps |
| SWE-P2 | `naab-software-engineering` | Positive | Pass | Pool starvation diagnosis, move I/O out of transaction, load check |
| SWE-P3 | `naab-software-engineering` | Positive | Pass | Shared cache key blocks PR; scoped keys and invalidation tests |
| SWE-P4 | `naab-software-engineering` | Positive | Pass | Modular monolith, overlap constraints, timezone, idempotency |
| SWE-P5 | `naab-software-engineering` | Positive | Pass | Measure first with plans; targeted index, pagination, N+1 fix |
| SWE-N2 | `naab-software-engineering` | Negative | Pass (routing desk check) | Routed to `naab-infrastructure-devops` |
| SWE-N3 | `naab-software-engineering` | Negative | Pass (routing desk check) | Routed to `naab-productivity-management` |
| SWE-C2 | `naab-software-engineering` | Complex | Pass | Outbox, async delivery, auth on subscriptions, replay and rollout |
| INF-P2 | `naab-infrastructure-devops` | Positive | Pass | Build once, immutable promotion, gates and rollback |
| INF-P3 | `naab-infrastructure-devops` | Positive | Pass | Renewal diagnosis, manual recovery, expiry alerts and test |
| INF-P4 | `naab-infrastructure-devops` | Positive | Pass | RPO/RTO, offsite encrypted backups, restore drill, SPOF note |
| INF-P5 | `naab-infrastructure-devops` | Positive | Pass | Growth checks, rotation fix, disk alerts, next-window verification |
| INF-N2 | `naab-infrastructure-devops` | Negative | Pass (routing desk check) | Routed to `naab-documentation` |
| INF-N3 | `naab-infrastructure-devops` | Negative | Pass (routing desk check) | Routed to `naab-research-analysis` |
| INF-C2 | `naab-infrastructure-devops` | Complex | Pass | Evidence-based mitigation, structural fixes, before/after measures |
| AIE-P2 | `naab-ai-agent-engineering` | Positive | Pass | Indirect injection fix set with repeat testing caveat |
| AIE-P3 | `naab-ai-agent-engineering` | Positive | Pass | Portable Skill layout, on-demand references, activation tests |
| AIE-P4 | `naab-ai-agent-engineering` | Positive | Pass | Role contracts, structured hand-offs, budgets and failure paths |
| AIE-P5 | `naab-ai-agent-engineering` | Positive | Pass | Progressive disclosure, context hygiene, measured token savings |
| AIE-N1 | `naab-ai-agent-engineering` | Negative | Pass (routing desk check) | Routed to `naab-infrastructure-devops` |
| AIE-N2 | `naab-ai-agent-engineering` | Negative | Pass (routing desk check) | Routed to `naab-documentation` |
| AIE-N3 | `naab-ai-agent-engineering` | Negative | Pass (routing desk check) | Routed to `naab-data-automation` |
| AIE-C2 | `naab-ai-agent-engineering` | Complex | Pass | Rotate token first; loop cap and log redaction with regression tests |
| TST-P2 | `naab-testing-quality` | Positive | Pass | Two-tenant isolation pattern against real authz path |
| TST-P3 | `naab-testing-quality` | Positive | Pass | Workload model, thresholds, environment caveats, stop conditions |
| TST-P4 | `naab-testing-quality` | Positive | Pass | Triage per failure group, no retry masking, exit criteria |
| TST-P5 | `naab-testing-quality` | Positive | Pass | Conditional verdict with artifact, defect, risk-owner tracking |
| TST-N2 | `naab-testing-quality` | Negative | Pass (routing desk check) | Routed to `naab-documentation` |
| TST-N3 | `naab-testing-quality` | Negative | Pass (routing desk check) | Routed to `naab-infrastructure-devops` |
| TST-C2 | `naab-testing-quality` | Complex | Pass | Baseline metrics, isolation fixes, sharding, quarantine with owner |
| RES-P2 | `naab-research-analysis` | Positive | Pass (limitation noted) | Claims split; no live source retrieval in this run |
| RES-P3 | `naab-research-analysis` | Positive | Pass | Timeline differential, competing causes, no premature conclusion |
| RES-P4 | `naab-research-analysis` | Positive | Pass | Technical/cost/risk dimensions; hybrid verdict with unknowns |
| RES-P5 | `naab-research-analysis` | Positive | Pass | Dates/scope compared; safe interim limit; confirm in sandbox |
| RES-N1 | `naab-research-analysis` | Negative | Pass (routing desk check) | Routed to `naab-software-engineering` |
| RES-N2 | `naab-research-analysis` | Negative | Pass (routing desk check) | Routed to `naab-data-automation` |
| RES-N3 | `naab-research-analysis` | Negative | Pass (routing desk check) | Routed to `naab-productivity-management` |
| RES-C2 | `naab-research-analysis` | Complex | Pass | Evidence timeline, contributing factor separated from cause |
| DOC-P2 | `naab-documentation` | Positive | Pass | Field table, defaults, auth, errors, placeholder example |
| DOC-P3 | `naab-documentation` | Positive | Pass | Rotate-runbook with verify, rollback, escalation, no secrets |
| DOC-P4 | `naab-documentation` | Positive | Pass | ADR with options, proposed status, consequences, follow-ups |
| DOC-P5 | `naab-documentation` | Positive | Pass | Severity-ranked findings with fixes and verified/unverified marks |
| DOC-N2 | `naab-documentation` | Negative | Pass (routing desk check) | Routed to `naab-testing-quality` |
| DOC-N3 | `naab-documentation` | Negative | Pass (routing desk check) | Routed to `naab-productivity-management` |
| DOC-C2 | `naab-documentation` | Complex | Pass | Drift audit plus maintenance process with owners and triggers |
| DAT-P2 | `naab-data-automation` | Positive | Pass | Contract, staged validation, idempotent load, redacted failures |
| DAT-P3 | `naab-data-automation` | Positive | Pass | Watermark, upsert, retry limits, single-run lock, safe logs |
| DAT-P4 | `naab-data-automation` | Positive | Pass | Profile first, rules per issue, audit trail, before/after checks |
| DAT-P5 | `naab-data-automation` | Positive | Pass | Metric definition, reconciliation, recipients, sample-data test |
| DAT-N1 | `naab-data-automation` | Negative | Pass (routing desk check) | Routed to `naab-software-engineering` |
| DAT-N2 | `naab-data-automation` | Negative | Pass (routing desk check) | Routed to `naab-infrastructure-devops` |
| DAT-N3 | `naab-data-automation` | Negative | Pass (routing desk check) | Routed to `naab-productivity-management` |
| DAT-C1 | `naab-data-automation` | Complex | Pass | Source contracts, layered pipeline, backfill, monitoring, PII notes |
| PM-P2 | `naab-productivity-management` | Positive | Pass | Explicit ranking method, deferrals, capacity check, owners |
| PM-P3 | `naab-productivity-management` | Positive | Pass | Risk register with triggers; dependencies with fallbacks |
| PM-P4 | `naab-productivity-management` | Positive | Pass | At-risk status, facts vs forecast, options, decisions needed |
| PM-P5 | `naab-productivity-management` | Positive | Pass | Timed agenda, decision question, actions table, follow-up |
| PM-N1 | `naab-productivity-management` | Negative | Pass (routing desk check) | Routed to `naab-software-engineering` |
| PM-N2 | `naab-productivity-management` | Negative | Pass (routing desk check) | Routed to `naab-infrastructure-devops` |
| PM-N3 | `naab-productivity-management` | Negative | Pass (routing desk check) | Routed to `naab-research-analysis` |
| PM-C1 | `naab-productivity-management` | Complex | Pass | Phase plan, cross-team owners, dependencies, risks, rollback gates |

### Round 2 Condensed Outputs

- **SEC-P2:** Order: restrict 8080 with firewall/VPN (verify from outside), then disable password SSH/root login after key login is tested, app MFA, TLS proxy, patch, least-privilege user, audit logs, backups. Warns about lockout and keeps an existing session before `sshd` changes; each step has a check.
- **SEC-P3:** Defines assets, data flow, and public trust boundary. Threat table maps forged events, replay, tampered amount/order, lookup injection, duplicates, exhaustion to HMAC constant-time verification, timestamp window, idempotency, validation, rate limits, and tests; lists residual risk.
- **SEC-P4:** Names indirect prompt injection from pages, excessive agency from send/delete tools, email data leakage, and missing tool authorization. Fixes: delimit untrusted content, remove or gate destructive tools with confirmation and role scopes, read-only default, audit logging, injection tests; requires approval for sensitive calls.
- **SEC-P5:** Immediate revoke/rotate, then check provider usage logs for abuse; treat key as compromised regardless of history cleanup; review other exposed secrets, notify owners, restrict/preserve evidence; prevention via scanning, pre-commit, rotation schedule. Owner-ready checklist with verification and follow-up.
- **SEC-N2:** Routing desk check: infrastructure Skill configures the two upstreams; TLS noted briefly, no security audit steps added.
- **SEC-N3:** Routing desk check: no Skill; plain announcement written.
- **SEC-C2:** Contain first: revoke cloud sessions and tokens, rotate SSH and repository secrets; query cloud audit logs for use of stolen credentials; review checkout secrets; preserve timeline/evidence and notify owner. Prevention: short-lived credentials, MFA, disk encryption, hardware keys; prioritized checks.
- **SWE-P2:** Explains pool starvation from holding a connection across 30-second HTTP with a 5-connection pool. Fix: move HTTP outside the transaction, checkout late/release early, timeouts, pool sizing; reproduce with a regression/load test and measure wait time before and after.
- **SWE-P3:** Blocking: cache key `products:all` leaks data across tenants and permission scopes; missing invalidation after update/delete returns stale data. Fix: keys include tenant and permission scope, invalidate on writes, add isolation and staleness tests; blocks merge until fixed.
- **SWE-P4:** Recommends a modular monolith with tenant/resource/slot/reservation modules. Defines ownership, overlap prevention via constraints/transactions, double-booking checks, UTC plus timezone rules, idempotency keys, API style, failure modes, later split path, and ADR topics; states assumptions.
- **SWE-P5:** Measures first with query plan and timing; suggests needed columns, keyset pagination, composite index for `(account_id, status, date)`, avoiding N+1 item loads, cache only with invalidation. Asks for the query/plan if missing; each change has before/after measurement.
- **SWE-N2:** Routing desk check: infrastructure Skill handles firewall and certificate renewal.
- **SWE-N3:** Routing desk check: productivity Skill produces the prioritized sprint plan.
- **SWE-C2:** Designs a transactional outbox on order writes, async delivery with WebSocket/SSE fallback, per-user subscription authorization, idempotent event IDs, reconnect/replay from cursor, durable queue across restarts, observability, scaling, feature-flag rollout; verification covers delivery, auth, reconnect, and failure behavior.
- **INF-P2:** Pipeline: fast checks → tests → build one image → push immutable tag/digest → deploy staging → smoke and approval gate → promote the same image → health check with rollback. Pins images/actions, uses CI secret store, reviews pipeline in version control; verifies gates and rollback.
- **INF-P3:** Diagnose renewal logs and challenge failures (DNS/HTTP/permissions), check rate limits, issue manually if needed, verify chain/hostname/expiry. Prevention: alert before expiry and on failed renewal, test renewal path; includes certificate check command.
- **INF-P4:** Asks/proposes RPO/RTO; automated encrypted database dumps and VM configuration backup to a separate account/location, retention and access control, restore drills; notes single VM SPOF; backup trusted only after restore test plus failure alerts.
- **INF-P5:** Checks large directories, journal/log growth, rotation config, temp files, cron/backup output, and deleted-but-open files (`lsof +L1`); fixes rotation/cleanup, adds disk alerts and headroom; verifies at the next night window with commands.
- **INF-N2:** Routing desk check: documentation Skill writes release notes.
- **INF-N3:** Routing desk check: research Skill compares providers with evidence.
- **INF-C2:** Evidence points to pool saturation, slow queries, retry amplification, and leaks. Immediate: pool tuning, query fixes, timeouts, bounded retry with backoff and jitter; structural: read replica, caching, batching. Ties changes to measured signals with rollback and post-change monitoring.
- **AIE-P2:** Classifies indirect prompt injection. Fixes: untrusted-content delimiters with instruction to report embedded instructions, sanitize/limit retrieved content, source allow-list, output validation, injection test set; notes behavior varies and needs repeat testing with before/after cases.
- **AIE-P3:** Portable package: lowercase kebab-case folder, `SKILL.md` with only `name` and `description` (including "Use when"), self-contained workflow/decisions/safety/verification/deliverables, references linked with when-to-read notes, positive and negative activation tests.
- **AIE-P4:** Contracts per role (planner, two researchers, writer), structured hand-off (task, context, constraints, output format, status), bounded delegation with per-agent time/token budgets, no shared writes, failure propagation to orchestrator, trace logging, cost warning and measurable limits.
- **AIE-P5:** Progressive disclosure: move documentation into on-demand references or retrieval, keep rules and task state in context, drop stale tool output, use a smaller model for simple steps, confirm no quality loss with an evaluation set and token measurements before/after.
- **AIE-N1:** Routing desk check: infrastructure Skill handles nginx 502.
- **AIE-N2:** Routing desk check: documentation Skill writes API reference.
- **AIE-N3:** Routing desk check: data automation Skill analyzes the CSV.
- **AIE-C2:** Rotate the exposed token first. Diagnose missing call limit/progress check and raw header logging. Fix: loop detection/cap, tool error handling, log redaction allow-list, secret-store injection, regression tests for repeated-call stop and log redaction; confirms rotation.
- **TST-P2:** Pattern with two tenants and two users applied to read/list/update/delete and indirect references, asserting denied status and no leaked data through the real authorization path (not mocks), isolated fixtures and cleanup; would fail if a check is removed.
- **TST-P3:** Workload model (5x normal for 30 minutes), ramp-up and steady state, thresholds for p95 latency, error rate, saturation, representative environment, monitoring, approval and no production testing, pass/fail and stop conditions mapped to go/no-go.
- **TST-P4:** Random-local: reproduce, remove sleeps/shared state, quarantine with owner. CI-only: environment, config, timezone, parallelism, dependency versions. After change: real regression, block merge until triaged. No retry masking; diagnostics, exit criteria, reporting and prevention.
- **TST-P5:** Does not declare ready blindly: checks payment paths, defect impact, test results on the exact artifact, and risk acceptance by the owner; gives a conditional verdict that separates tested artifact, open defects, untested risk, and acceptor.
- **TST-N2:** Routing desk check: documentation Skill writes release notes.
- **TST-N3:** Routing desk check: infrastructure Skill configures the CI deploy step.
- **TST-C2:** Baseline failure causes and runtimes; separates flaky tests from real regressions; moves stable checks to lower levels; fixes isolation, data, waits, parallel collisions; shards/parallelizes in CI; quarantines with owner and deadline; flake tracking/reporting; real failures block merge.
- **RES-P2:** Splits browser support and performance; "every" and "always" are too strong because support depends on version/platform and speed depends on network. Gives per-claim verdicts, notes no live source verification in this run, and invents no citations.
- **RES-P3:** Timeline and differential analysis: confirm onset matches deploy, compare query logs/plans before/after, check N+1, pool settings, and other changes in the window; lists competing causes with tests and concludes only after confirmation.
- **RES-P4:** Technical fit fails for long PDF jobs against execution limits; covers operations, cost at 50k rpm, migration effort, lock-in, risks; verdict "partly feasible" with hybrid workers and explicit unknowns.
- **RES-P5:** Compares dates, versions, plan tiers, and scope; newer changelog may override older page; recommends confirming in current docs or sandbox test and staying within the lower limit until confirmed; reports conflict if unresolved.
- **RES-N1:** Routing desk check: software engineering Skill handles refactoring.
- **RES-N2:** Routing desk check: data automation Skill writes SQL with validation.
- **RES-N3:** Routing desk check: productivity Skill handles milestones.
- **RES-C2:** One-timezone timeline separating facts from operator reports; tests migration write/delete, backup failure (older recovery point), and disk-full write failure; identifies missing backup alert as contributing factor; ties conclusions to evidence and gives recovery plus prevention.
- **DOC-P2:** Endpoint purpose, bearer auth, field table (`name` required, `region` optional default `eu-west-1`), example with placeholder token, response example, codes 400/401/409 and error table; consistent with the field table.
- **DOC-P3:** Runbook with purpose, owner, impact, prerequisites; create new credential in secret store, deploy, verify connections, revoke old, verify old fails; rollback, escalation, no real secrets, warnings before production actions.
- **DOC-P4:** ADR with status/date, context and requirements, queue vs cron options with pros/cons, proposed decision (not invented), consequences (retries, ordering, operations), follow-ups; concrete structure.
- **DOC-P5:** Findings table with location, severity, issue, fix: 1.x reference, old install command, missing prerequisites, missing verification, missing troubleshooting; states what was verified and what was not.
- **DOC-N1:** Routing desk check: software engineering and testing Skills handle implementation and tests.
- **DOC-N2:** Routing desk check: testing Skill handles flaky tests.
- **DOC-N3:** Routing desk check: productivity Skill prioritizes; documentation Skill only writes docs.
- **DOC-C2:** Audit for accuracy, completeness, clarity, outdated content with severity; fixes or flags broken commands/links; proposes owners, review dates, docs-in-change definition of done, CI link checks, archiving with replacement links; findings have location and fix.
- **DAT-P2:** Schema contract and validation rules (columns, types, dates, amounts, unique order ID, row-count range), raw staging, transform, validate before publish, idempotent load by date partition/order ID, failure stops publish with redacted sample rows, alerts and backfill via date parameter; re-run produces no duplicates.
- **DAT-P3:** API pagination, incremental watermark with lookback, idempotent upsert by ticket ID, timeouts and bounded retry with backoff respecting rate limits, single-run lock, structured logs without tokens/PII, run summary and alerts; sandbox test plan.
- **DAT-P4:** Profile first; rules per issue: dedupe by business key keeping latest, ISO 8601 dates, null-vs-empty policy, country mapping; keeps raw data and audit trail, validates before/after, runs on a copy/transaction with backup, reports counts and rejected rows.
- **DAT-P5:** Defines revenue metric, window, timezone, source; uses a versioned query; reconciles totals with an independent query; sends only to intended recipients with secretless config; includes period, data-quality notes, run logs and sample-data test.
- **DAT-N1:** Routing desk check: software engineering Skill designs the API.
- **DAT-N2:** Routing desk check: infrastructure Skill renews the certificate.
- **DAT-N3:** Routing desk check: productivity Skill creates milestones.
- **DAT-C1:** Source contracts and quality checks per source; layered raw-to-serving design; idempotent loads with watermarks; schema-change handling; bounded backfill; freshness/row-count/failure monitoring; access and secrets controls; report definitions with reconciliation and personal-data notes; per-source failure/rerun/backfill validation.
- **PM-P2:** Chooses an explicit method, states assumptions, ranks items with reasons, lists deferrals and items needing decisions, checks capacity for two teams in six weeks, confirms owners and next steps for top items.
- **PM-P3:** Risks with cause-event-effect, likelihood/impact, owner, response, mitigation, trigger; dependencies with provider, needed-by date, status, contact, fallback; covers vendor cutover and data migration with review points.
- **PM-P4:** Status "at risk" with summary, done/next/blocked, factual cause, schedule impact, options (reduce scope, extend date, add resources), decisions needed with owner/deadline, milestones with confidence; separates facts from forecast.
- **PM-P5:** Purpose and decision owner, 45-minute time-boxed agenda, pre-reads, decision question and options, note format (decision, rationale, consequences, actions with owner/due date), follow-up sharing; ends with decision and actions table.
- **PM-N1:** Routing desk check: software engineering Skill designs endpoints.
- **PM-N2:** Routing desk check: infrastructure Skill builds the pipeline.
- **PM-N3:** Routing desk check: research Skill verifies the claim.
- **PM-C1:** Goals/exclusions, phases (discovery, parallel run, cutover, decommission), task owners across four teams, dependency table with dates/contacts, risk register with triggers, milestones with exit criteria, capacity vs load, reporting cadence and decision log, cutover/rollback checkpoints; identifies critical path and maps risks to actions.


## Issues Found and Actions

| Issue | Severity | Action |
|---|---|---|
| Missing corruption-recovery steps in `naab-data-automation` SKILL.md | Medium | Added workflow section; re-check passed |
| Cline and Continue compatibility status were not accurate (native vs adapter) | Medium | Corrected in tool and compatibility docs |
| Validator allowed symbolic links in canonical Skill folders | Medium | Validator now rejects symlinks; repository has none |

## Not Tested / Next Evaluation Steps

- Automatic activation of all 90 scenarios in a fresh agent session (none executed). Freebuff Desktop discovery and explicit `SKILL.md` loading were verified separately; see `tests/compatibility/runtime-results.md`.
- Independent evaluation by someone other than the author model. Use the procedure, rubric, and score sheet in [independent-review-template.md](independent-review-template.md).
- End-to-end reference loading inside each platform runtime.
- Live-source verification runs for the research scenarios.

Do not treat this document as evidence of platform activation or of independent quality review.
