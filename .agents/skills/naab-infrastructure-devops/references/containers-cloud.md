# Containers and Cloud Reference

Read this for Docker and Kubernetes practices, image management, and cloud resource deployment.

Ownership: this reference covers container and cloud operations; security controls for the same platforms are owned by the naab-security Skill (cloud and container security reference).

## Container Images

### Dockerfile practices

- Start from a minimal, trusted base image. Pin by exact version or digest.
- Use multi-stage builds to keep compilers and build tools out of the final image.
- Combine related package install and cache cleanup in one layer. Order layers so dependency changes rebuild less often.
- Create and use a non-root user. Set explicit user in the image.
- Use a clear `ENTRYPOINT` and default `CMD` in exec form (JSON array) or with an init process so PID 1 receives signals and stops gracefully.
- Add a `HEALTHCHECK` or health endpoint for the orchestrator (note that Kubernetes ignores Dockerfile `HEALTHCHECK` and uses `livenessProbe`, `readinessProbe`, and `startupProbe`).
- Do not copy repository secrets or environment files into the image. Use runtime injection.
- Add a `.dockerignore` to exclude source control, build output, and local secrets.

### Runtime practices

- Run containers with read-only root filesystem where possible and mount writable paths explicitly.
- Drop unnecessary Linux capabilities and avoid privileged mode, host networking, and host path mounts.
- Set CPU and memory limits and health probes.
- Log to stdout and stderr in a structured format. Do not write logs only to files inside the container.
- Keep container state outside the container. Treat containers as replaceable.
- Scan images before deploy and on a schedule. Rebuild for base image updates.

### Registry and tags

- Use immutable version tags or digests in deployment configuration. Avoid `latest` in production.
- Restrict push access per environment. Keep development and production artifacts identified.
- Retain required versions for rollback.

## Kubernetes Essentials

- Organize with namespaces per environment or team and apply quotas.
- Define resource requests and limits, liveness and readiness probes, and pod disruption budgets for critical services.
- Use ConfigMaps for non-secret settings and Secret objects (with encryption at rest enabled) or an external secret manager for credentials. Note that Kubernetes `Secret` objects are only base64-encoded by default.
- Apply network policies with default deny and explicit allowed flows.
- Apply least-privilege role-based access control. Avoid cluster-admin for workloads.
- Use rolling updates with health probes, and keep previous revisions for rollback.
- Inspect failing pods with status, events, describe, and logs in that order.
- Avoid storing state in pods; use managed databases or persistent volumes with backups.

## Cloud Infrastructure

### Identity and access

- Use workload identity roles or service identities instead of static keys.
- Scope permissions to specific resources and actions. Review unused permissions.
- Separate environments by account or project. Require MFA for human administrators.
- Audit identity and policy changes and alert on high-risk edits.

### Storage and networking

- Block public storage by default. Encrypt data at rest and require TLS in transit.
- Put internal services in private subnets. Use load balancers or gateways for public entry.
- Security groups and network policies default deny. Restrict outbound traffic where practical.
- Use managed secrets, managed databases, and managed key services where they fit.

### Infrastructure as code

- Manage resources with versioned code and review changes like application code.
- Inspect the plan before applying. Watch for deletions, replacements, public access, and broad permissions.
- Keep state encrypted and access-controlled (for state-file IaC tools). Lock state during apply.
- Tag resources by owner, environment, and cost center.
- **Configuration drift detection:** run scheduled read-only plan/diff checks to surface manual console edits. Reconcile drift by importing approved changes into code or reverting unauthorized edits — never mask drift by ignoring diffs blindly.
- **Reproducibility:** pin provider/module versions, CLI versions, and base image digests so identical commits produce equivalent environments.

### Cloud cost optimization (FinOps basics)

- Tag every resource with `owner`, `environment`, and `service` so spend can be attributed before optimizing.
- Rightsize compute and databases from measured utilization (CPU, memory, IOPS), not peak guesses; remove idle volumes, unattached IPs, stale snapshots, and abandoned dev environments.
- Watch hidden drivers: cross-zone/egress data transfer, high-cardinality logs/metrics, over-retained backups, and NAT gateway throughput.
- Configure budget alerts with actionable thresholds and review anomalies monthly.
- Re-check provider pricing and discount options against current official documentation before making long-term commitments.

## Deployment Patterns

- **Rolling:** replace instances in small batches and check health between batches.
- **Blue-green:** switch traffic between two environments for fast rollback.
- **Canary:** send a small portion of traffic to the new version and compare error rate and latency before expanding.
- Always separate database migrations from application rollout so rollback remains possible.

## Verification Checklist

- [ ] Image runs as non-root with limits and health checks
- [ ] Deployment uses an immutable tag or digest
- [ ] Readiness and liveness probes pass
- [ ] Logs and metrics arrive from the new version
- [ ] Rollback path is known and tested
- [ ] Cloud resource plan reviewed with no unexpected deletions
- [ ] Access uses least privilege, network policies/RBAC restrict traffic, and no static workload keys exist
- [ ] Database migrations remain backward compatible with rollback
