# Incident Response Reference

Read this when a security incident is suspected or active, or when preparing an incident response plan.

## Guiding Rules

1. **Protect people and critical services first.** Stop ongoing harm before deep investigation.
2. **Contain before eradicating.** Isolate affected systems without destroying evidence.
3. **Preserve evidence.** Copy logs, memory if relevant, and affected files before rebuilding or wiping.
4. **Communicate through the defined chain.** Do not speculate publicly or in shared channels.
5. **One incident owner.** A single coordinator tracks actions, timeline, and communication.
6. **Use authorized actions only.** Confirm who can approve containment, shutdown, or data access.

## Phases

### 1. Preparation

Before incidents:

- Maintain an asset inventory and data classification map.
- Define severity levels, an on-call rotation, roles (incident commander, communications, technical lead, scribe), and contact paths.
- Ensure centralized logging, time synchronization, and backups exist and are tested.
- Keep a list of escalation contacts and legal or privacy owners.
- Prepare secure communication channels and templates for internal and external updates.

### 2. Detection and Analysis

- Triage the report: what happened, when, what systems and data, who noticed, how.
- Assign an initial severity: critical, high, medium, low.
- Start a timeline with timestamps in one time zone (UTC recommended) and data sources.
- Determine whether it is a security incident, false positive, or non-security outage.
- Preserve logs and evidence before making changes. Record who accessed evidence.

### 3. Containment

Choose the least disruptive effective action:

- **Preserve evidence first:** when feasible without prolonging active harm, capture volatile state (running processes, active connections, memory if relevant), snapshot disks, and copy logs and relevant configuration before disruptive actions.
- **Short-term:** isolate the host or account (network block, disable account, revoke tokens, block attacker address), rotate exposed credentials, disable compromised API keys.
- **Long-term:** apply temporary fixes to keep the service operating safely while the full fix is prepared.

Record every containment action, who ran it, and when.

### 4. Eradication

- Remove the root cause: close the vulnerability, remove malicious accounts, scheduled tasks, keys, web shells, or packages.
- Patch or reconfigure affected systems.
- Rotate all credentials that may have been exposed. Check related systems.
- Re-scan to confirm the foothold is gone.

### 5. Recovery

- Restore from a known good backup (verified to predate the compromise window) or rebuild from trusted images.
- Monitor closely after return. Use extra logging and alerts for the affected systems.
- Verify services and data integrity against expected state.
- Return in stages if exposure is high.

### 6. Post-Incident Review

Hold a blameless review within a reasonable time:

- Timeline and what happened, including detection and response gaps.
- What worked, what failed, how long each phase took.
- Root cause and contributing factors.
- Actions with owners and dates: prevention, detection, response improvements.
- Update incident response procedures, runbooks, and monitoring from lessons learned.

## Evidence Handling

- Preserve original logs and files. Work on copies for analysis.
- Record the source, hash, collector, date, and time for evidence.
- Store evidence in a restricted location with access logging.
- Follow the organization's legal and privacy requirements before sharing evidence.

## Communication

- Confirm the facts before each update. Mark estimates as estimates.
- Report impact, current status, actions taken, next update time, and who is handling the incident.
- Involve privacy or legal owners early when personal data or regulated data may be involved.
- Follow contractual and regulatory notification requirements through the responsible owner; do not decide them alone.
- Avoid sharing attacker details that could help them or expose users.

## Quick Checklist

- [ ] Incident recorded with time, reporter, and severity
- [ ] Incident commander assigned
- [ ] Scope and affected systems identified
- [ ] Evidence preserved
- [ ] Credentials and tokens exposed are rotated
- [ ] Containment applied and recorded
- [ ] Root cause removed
- [ ] Systems restored and monitored
- [ ] Stakeholders and required owners informed
- [ ] Post-incident review scheduled and completed
- [ ] Follow-up actions tracked to closure

## Common Mistakes

- Deleting the compromised host before copying logs or snapshots.
- Rotating one credential but leaving related tokens, keys, or sessions active.
- Guessing about scope in early updates.
- Skipping the post-incident review when service recovers.
- Closing the incident without assigned follow-up actions.
