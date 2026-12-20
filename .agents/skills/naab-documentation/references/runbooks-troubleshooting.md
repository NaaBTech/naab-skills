# Runbooks and Troubleshooting Guides Reference

Read this when writing operational procedures, on-call runbooks, or troubleshooting guides.

## Runbook Standard

A runbook is used under pressure. Make it safe, direct, and complete.

### Structure

```markdown
# Runbook: <Task or Alert Name>

**Owner:** team or person  
**Last reviewed:** YYYY-MM-DD  
**Use when:** alert name, symptom, or scheduled task  
**Related alerts or dashboards:** ...

## Impact
What users experience and how urgent it is.

## Prerequisites
- Access or role needed
- Tools installed
- Special cautions

## Steps
1. Check current state: command -> expected output
2. Act: command or action
3. Verify: command -> expected output

## If It Does Not Work
- Condition -> next check or escalation

## Rollback
Steps to undo or return to the previous state.

## Escalation
Who to contact, when, and how.

## Post-Action
Follow-up records, notifications, or monitoring.
```

### Rules for steps

- Use copy-ready commands with placeholders in upper case: `<SERVICE_NAME>`.
- Show the expected output after important commands so the operator can compare.
- State how long an operation should take.
- Warn before steps that are destructive or affect production traffic.
- Do not include real secrets. Explain where the operator gets needed credentials.
- Verify the runbook by following it in a non-production environment or reviewing it with the on-call team.

## Common Runbook Types

- **Failover or restart:** move traffic or restart a component safely, verify health.
- **Scaling or capacity:** add capacity, confirm traffic distribution.
- **Certificate or secret rotation:** issue or generate, deploy, verify, revoke old value.
- **Backup and restore:** run or restore from backup, verify data, report outcome.
- **Deployment and rollback:** deploy a version, check health, roll back if needed.
- **Incident first response:** assess, contain, preserve evidence, notify, escalate.

## Troubleshooting Guide Standard

### Organize by symptom

Readers search for what they see: an error message, a status code, or a failure.

```markdown
# Troubleshooting: <Product or Task>

## Quick diagnostics
- How to collect logs, status, and version safely.

## <Error message or symptom>
**Cause:** ...
**How to confirm:** command or check
**Fix:** steps
**If not resolved:** ...

## <Next symptom>
...
```

### Rules

- Put the most common causes first.
- Use the exact error text as the heading so it is searchable.
- Explain how to confirm the cause before fixing.
- Keep diagnostic commands read-only where possible. Warn if a command changes state.
- Include how to collect information for support without exposing secrets or personal data.
- Add a short "still not working" path with escalation or next checks.

## Keeping Operational Docs Current

- Attach an owner and last reviewed date.
- Update runbooks when alerts, commands, services, or access change.
- Link alerts and dashboards to the runbook.
- Review after each incident: note gaps found and fix them.
- Remove obsolete steps instead of leaving conflicting instructions.

## Safety Language

Use explicit warnings:

- "This step changes production traffic. Confirm approval and announce in the incident channel."
- "Run this before the destructive step. It creates a snapshot."
- "This command prints configuration. Do not paste its output into public channels."

## Verification Checklist

- [ ] Owner, trigger, impact, and escalation present
- [ ] Commands tested or verified and use placeholders for secrets
- [ ] Verification step shows expected result
- [ ] Rollback and failure path included
- [ ] Warnings before destructive or production changes
- [ ] Symptoms and errors match real messages
- [ ] Last reviewed date is current
