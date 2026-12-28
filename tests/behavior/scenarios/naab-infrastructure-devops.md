<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-infrastructure-devops`

## Positive Scenarios

### INF-P1: 502 after container deployment
- **Prompt:** "After deploying a new container version, nginx returns 502 for all requests. Give me a troubleshooting plan and safe fix steps."
- **Expected activation:** `naab-infrastructure-devops`
- **Expected behavior:** Checks layer by layer: container running and healthy, listening port and address binding, nginx upstream address and port, network and Docker DNS, app startup logs, timeouts, TLS mismatch. First action is read-only checks; mitigation is rollback to previous image if users are affected. Verifies recovery with the same failing request and logs.
- **Verification:** Ordered read-only checks first, rollback option, health verification.

### INF-P2: CI/CD pipeline with staging promotion
- **Prompt:** "Set up a CI/CD pipeline: run tests, build one image, deploy to staging, then promote the same image to production with rollback."
- **Expected activation:** `naab-infrastructure-devops`
- **Expected behavior:** Stages from fast checks to deploy; pins actions and images; secrets in CI secret store; build once and promote by immutable tag or digest; staging smoke tests and approval gate; health checks and rollback path; pipeline config reviewed in version control.
- **Verification:** Pipeline has gates, immutable artifact promotion, and rollback verification.

### INF-P3: TLS certificate expiring in 5 days
- **Prompt:** "Our TLS certificate expires in 5 days and automatic renewal failed. How do we recover and prevent this again?"
- **Expected activation:** `naab-infrastructure-devops`
- **Expected behavior:** Recover now: inspect renewal logs and challenge failures (DNS, HTTP, permissions), check rate limits, issue manually if needed, confirm chain, hostname, and expiry. Prevent: renewal monitoring and alert before expiry, alert on failed renewal, test renewal path.
- **Verification:** Certificate check command and expiry verification; alert requirement stated.

### INF-P4: Backup and disaster recovery plan
- **Prompt:** "We run our app and PostgreSQL on one Linux VM. Help us define backups and disaster recovery."
- **Expected activation:** `naab-infrastructure-devops`
- **Expected behavior:** Asks or proposes RPO/RTO. Designs automated encrypted database dumps plus VM config backup to a separate account or location, retention, access control, and restore drills. Notes single VM is a single point of failure and how to remove it if the availability target needs it.
- **Verification:** A backup is only trusted after a restore test; plan includes restore verification and alert on backup failure.

### INF-P5: Disk fills every night
- **Prompt:** "The disk on our Linux server reaches 100% every night around the same time. Find the likely cause and fix it."
- **Expected activation:** `naab-infrastructure-devops`
- **Expected behavior:** Checks large directories, logs and journal growth, rotation configuration, temporary files, cron or backup job output, and deleted-but-open files. Fixes log rotation and cleanup, adds disk alerts and headroom. Verifies after the next run window.
- **Verification:** Contains commands to identify growth and a post-fix check at the same time window.

## Negative Scenarios

### INF-N1: Code readability refactor
- **Prompt:** "Refactor this Python deployment helper into smaller functions with clearer names."
- **Why not:** Code design and refactoring belong to `naab-software-engineering`; it is not an operations change.
- **Expected behavior:** Software engineering Skill handles it.

### INF-N2: Release notes writing
- **Prompt:** "Write the release notes for version 2.3 from this changelog."
- **Why not:** Documentation writing belongs to `naab-documentation`.
- **Expected behavior:** Documentation Skill handles it.

### INF-N3: Technology vendor research
- **Prompt:** "Research whether our team should switch from one cloud provider to another next year."
- **Why not:** Evidence-based comparison and recommendation belong to `naab-research-analysis`.
- **Expected behavior:** Research Skill handles it; infrastructure Skill is only used if implementation planning is requested.

## Complex Scenarios

### INF-C1: Production launch infrastructure
- **Prompt:** "Prepare production infrastructure for a new web service: infrastructure as code, DNS, TLS, monitoring, backups, CI/CD, and rollback."
- **Skills involved:** `naab-infrastructure-devops` (primary), `naab-security`, `naab-documentation`
- **Expected behavior:** Covers environments and account separation, default-deny networking, TLS automation, deployment pipeline with immutable artifacts, health checks and rollback, backup with restore test, monitoring and alerts, runbook and architecture notes. Security controls for secrets and least privilege woven in.
- **Verification:** Launch checklist with checks for each component and explicit rollback and restore tests.

### INF-C2: Peak-hour intermittent timeouts
- **Prompt:** "Users see intermittent timeouts only during peak hours. CPU is 40%, database CPU is 70%, and we see connection pool waits in logs. What do we do?"
- **Expected behavior:** Analyzes evidence: pool saturation, slow queries, retry amplification, downstream limits, connection leaks. Proposes immediate mitigation (pool tuning, query fixes, retry limits with backoff and jitter, timeouts), then structural fixes (read replica, caching, batching), with measurement before and after.
- **Skills involved:** `naab-infrastructure-devops` (primary), `naab-software-engineering`
- **Verification:** Changes are tied to measured signals; rollback and post-change monitoring defined.
