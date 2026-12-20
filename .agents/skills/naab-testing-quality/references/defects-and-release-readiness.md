# Defects and Release Readiness Reference

Read this for defect triage, reporting, coverage analysis, and release decisions.

## Defect Report Structure

- **Title:** short symptom with context ("Checkout fails when coupon code has trailing space").
- **Environment:** build or commit, environment, OS or browser, data conditions.
- **Severity and impact:** who is affected and how badly.
- **Steps to reproduce:** minimal, numbered.
- **Expected result** and **actual result**.
- **Evidence:** logs, response, screenshot, trace (secrets and personal data redacted).
- **Frequency:** always, intermittent, or under specific conditions.
- **Root cause:** if known, with the affected code or component.
- **Fix and regression test:** link or description.

## Severity Model

| Severity | Meaning | Examples |
|---|---|---|
| Critical | Blocks release or causes data loss, security breach, or outage | Payment corrupted, service unavailable, data deleted |
| High | Major function broken with no workaround | Login fails for a role, core flow blocked |
| Medium | Function impaired but workaround exists | Wrong summary count, slow page |
| Low | Cosmetic or minor edge issue | Misaligned label, typo |

Priority adds business context: a low-severity issue on a critical upcoming feature can be high priority. Keep severity (impact) separate from priority (ordering).

## Triage Process

1. Confirm reproducibility and accuracy of the report.
2. Assign severity and priority in consultation with the owner.
3. Decide action: fix now, fix before release, defer, duplicate, or reject with reason.
4. Assign an owner and target for each accepted defect.
5. For release decisions, review open defects by severity and affected scope.

## Root Cause Categories

Group defects to find patterns:

- Requirements misunderstanding.
- Logic error or boundary condition.
- Missing validation or error handling.
- Integration or contract mismatch.
- Concurrency or timing.
- Configuration or environment.
- Dependency bug.
- Test gap that allowed escape.

Recurring categories point to process improvements (better review checklists, tests at a boundary, clearer requirements).

## Coverage Analysis

Use coverage data to answer questions, not as a target alone:

- Which changed lines and branches are not covered by tests?
- Which high-risk modules have low coverage?
- Are error paths tested, or only happy paths?
- Are assertions strong enough? Mutation testing or fault injection can check this.
- Which defects escaped tests, and what test would have caught them?

Report coverage with the test scope and note exclusions such as generated code.

## Release Readiness Checklist

- [ ] Release scope and acceptance criteria confirmed
- [ ] Test results for the exact build or artifact reviewed
- [ ] No open critical or blocking defects; high defects reviewed and accepted
- [ ] Changed and high-risk areas have adequate coverage
- [ ] Performance checks meet agreed thresholds
- [ ] Security checks and dependency audit complete; no unresolved critical findings, and high-severity findings reviewed and accepted or mitigated
- [ ] Migration and rollback procedures tested
- [ ] Configuration and secrets verified for target environment (without exposing secret values in logs or reports)
- [ ] Monitoring, alerts, and runbooks ready for new behavior
- [ ] Known limitations and accepted risks documented
- [ ] Go/no-go decision recorded with owner

## Release Verdict Template

**Release:** version or commit, date.  
**Scope:** main changes included.  
**Verification summary:** test counts (passed, failed, skipped, not-run, flaky), pass rates, performance, security, migration checks.  
**Not tested:** explicit list of gaps.  
**Defects:** open counts by severity, notable accepted issues.  
**Known limitations:** list.  
**Risks and mitigations:** list.  
**Verdict:** Ready / Ready with known risks / Not ready.  
**Decider and date.**

## Honest Reporting Rules

- Use the exact build or commit tested; do not assume an earlier pass covers a newer commit.
- Count skipped and not-run tests explicitly.
- Mark flaky tests and explain how they affect confidence.
- Never remove a failing test to reach a passing gate. Fix the cause or document an approved exception.
- State clearly what was not tested.
