# CI/CD, Monitoring, and Reliability Reference

Read this for pipeline design, observability, backup and disaster recovery, and availability planning.

## CI/CD Pipelines

### Pipeline stages

Order stages from fast feedback to slow verification:

1. Validate configuration and syntax, lint, format check.
2. Fast security checks (secret scan, dependency audit) and unit tests.
3. Build and package the artifact once with a unique version.
4. Integration tests and artifact/image scan.
5. Deploy to staging and run smoke tests.
6. Publish or promote the verified artifact.
7. Manual or automated approval, then deploy to production.

### Practices

- Pin tool, action, and base image versions. Avoid mutable references.
- Use separate credentials per environment and keep them in the CI secret store. Never echo secrets.
- Cache dependencies carefully by lockfile hash; do not cache secrets or build output that hides changes.
- Make pipelines deterministic and reproducible. Avoid manual steps that only one person can do.
- Build once; deploy that same artifact to staging first, then promote it unchanged to production.
- Fail fast. Keep logs readable and store test artifacts, reports, and screenshots.
- Keep pipeline configuration in version control with review and branch protection.
- Clean up preview or temporary environments after use.

## Monitoring and Observability

### Signals

- **Metrics (golden signals):** latency (percentiles), traffic (request rate), errors (error rate), and saturation (CPU, memory, disk, connections, queue depth).
- **Logs:** structured, correlated with request IDs, sensitive data redacted, retained per policy.
- **Traces:** request path across services for latency and error localization.
- **Events:** deployments, configuration changes, autoscaling events. Derive alerts from the golden signals and user-visible symptoms, not from raw event volume.
- **Vendor-neutral instrumentation:** prefer standard telemetry interfaces (for example OpenTelemetry SDKs and OTLP export) so metrics, logs, and traces stay portable across backends. Verify current SDK conventions against official docs before adopting new attributes.

### Alerting

- Alert on symptoms users feel: high error rate, high latency, failure of critical flows, backup failure, certificate expiry, disk nearly full.
- Set thresholds that need action and include a runbook link. Reduce noise to avoid alert fatigue.
- Use multi-window or burn-rate style alerts for service-level objectives where available.
- Test alert paths regularly, including notification delivery.

### Dashboards

- Show service health, traffic, errors, latency, and saturation on the top panel.
- Group by service or user journey. Link dashboards to runbooks and deployment history.
- Annotate dashboards with deploys and incidents to correlate cause and effect.

## Service Reliability

### SLO basics

- Define service-level indicators from the user's point of view (availability, latency, correctness).
- Set targets based on user expectations and current performance. Use an error budget to balance reliability and change.
- Track SLOs over time and review misses in incidents and planning.

### Availability design

- Remove single points of failure in network, data, and deployment paths where the target justifies it.
- Use redundancy across zones or hosts for critical components. Add health checks and automatic failover only when tested.
- Use graceful degradation for non-critical features so the core flow keeps working.
- Bound retries, queues, and resource use to prevent cascading failure.
- Use circuit breakers or timeouts for unreliable dependencies.

### Change safety

- Use feature flags for risky changes; roll out gradually and monitor.
- Keep rollback simple: previous artifact available, migrations backward compatible, and a documented step.
- Schedule changes with awareness of dependencies and peak traffic.

## Backup and Disaster Recovery

### Define targets

- **RPO:** acceptable data loss (how old the latest recoverable copy may be).
- **RTO:** acceptable time to restore service.
- Identify critical data and systems from those values, not the other way around.

### Backup design

- Back up databases, configuration, object storage data and metadata (unless replicated or versioned), and secrets needed for recovery (encrypted with a separately held recovery key).
- Use separate credentials and failure domains for backup storage. Protect against deletion (retention lock or versioning).
- Encrypt backups and test restoring from them.
- Automate and alert on backup failures. Check that backups complete and have expected size.
- Document the restore procedure and perform restore drills on a schedule. Record the actual RPO and RTO measured.

### Safe change, backup, and rollback workflow

For significant infrastructure or data-bearing changes, execute in order:

1. **Identify affected components:** services, configs, data stores, DNS, certificates, and downstream callers.
2. **Determine backup requirements:** confirm RPO/RTO targets and whether config, state, and data all need snapshots.
3. **Select an appropriate backup method:** immutable snapshot, versioned config export, or logical/physical DB dump.
4. **Verify backup integrity:** check artifact presence, checksum/size, and restore readability (not just job exit code).
5. **Apply the change:** stage first where possible; change one layer at a time with syntax/plan validation.
6. **Verify the result:** run health checks, smoke tests, error/latency checks, and expected-state queries.
7. **Define rollback conditions:** explicit triggers (error-rate spike, failed probe, data mismatch, timeout budget exceeded).
8. **Perform rollback when required:** revert to the previous artifact/config/snapshot immediately if triggers fire, and re-verify health.
9. **Document the outcome:** record what changed, verification evidence, rollback status, and follow-up actions.

### Disaster scenarios

- Single instance or host failure: restart or replace, fail over.
- Zone or region failure: restore or fail over to another zone or region.
- Data corruption or deletion: restore from backup to a clean state and reconcile.
- Lost credentials: recovery accounts and key recovery process available offline.

### Incident and maintenance

- Keep runbooks for known failure modes and link them from alerts.
- After incidents, record the root cause, resolution, and prevention actions.
- Patch regularly, review capacity trends, and remove unused resources.

## Verification

- Confirm the pipeline runs deterministically from clean state and rolls back cleanly on a failed staging check.
- Trigger a test alert and verify notification delivery and runbook links.
- Run scheduled restore drills and confirm measured RPO and RTO meet targets.
- Verify failover or graceful degradation paths in a non-production environment.
