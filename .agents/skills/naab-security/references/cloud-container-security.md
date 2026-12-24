# Cloud and Container Security Reference

Read this when configuring cloud accounts, identity policies, storage, containers, or Kubernetes.

Ownership: this reference covers cloud and container security controls; day-to-day container and cloud operations are owned by the naab-infrastructure-devops Skill (containers and cloud reference).

## Cloud Security Foundation

### Identity and access

- Use separate accounts, projects, or subscriptions per environment (development, staging, production).
- Never create long-lived access keys for workloads. Use workload identity roles or short-lived credentials.
- Restrict human administrator accounts: require MFA, limit who holds owner or admin roles, and use just-in-time elevation where available.
- Grant least privilege per resource and action. Avoid wildcard actions and resources. Review unused permissions.
- Centralize identity with an identity provider and enforce single sign-on for console access.
- Separate the accounts or roles that manage billing and organization policy from day-to-day workloads.

### Storage and data

- Block public access at the account or bucket level unless a verified need exists.
- Encrypt storage and databases at rest with managed keys. Require TLS for access.
- Set lifecycle and retention rules. Back up critical data to a separate account or region with restricted access.
- Enable versioning or object lock where deletion or tampering is a risk.
- Audit access logs for sensitive buckets or tables.

### Network

- Use private subnets for internal services and databases. Use load balancers or gateways for public entry.
- Security groups or network policies default deny. Allow specific sources, ports, and protocols.
- Restrict egress where practical. Use private endpoints or gateways for cloud services.
- Keep management and debug access behind a bastion, VPN, or session manager with logging.

### Logging and monitoring

- Enable control-plane audit logging in every account or project and ship it to a protected log store.
- Alert on root or admin login, key creation, security group changes, public bucket changes, and IAM policy edits.
- Enable threat detection or security posture management where available. Review findings regularly.

### Infrastructure as code

- Manage cloud resources with versioned infrastructure as code. Review changes like code.
- Avoid state files with secrets in shared or public storage. Encrypt state and restrict access.
- Use policy checks or plan review to catch public exposure, wildcard permissions, and unencrypted storage before apply.

## Container Security

### Images and build

- Use minimal, trusted base images and pin by digest or exact version.
- Run builds in a controlled environment. Keep secrets out of build arguments, layers, and image history.
- Multi-stage builds reduce final image contents. Do not include compilers, package managers, or test secrets in runtime images.
- Scan images for vulnerabilities before publishing and on a schedule. Rebuild to pick up base image patches.
- Sign images or store provenance where supported by the registry.

### Runtime

- Run as a non-root user with a read-only root filesystem where possible.
- Drop Linux capabilities and avoid privileged mode, host networking, and host path mounts.
- Do not mount the container runtime socket into containers.
- Set resource limits and probes for CPU, memory, and health.
- Inject secrets at runtime from a secret store, not from environment files committed to source.
- Keep runtime and orchestrator versions patched.

### Registry

- Restrict who can push to production image repositories. Require authentication and image scanning.
- Use immutable tags or digests for deployments. Do not deploy mutable latest tags in production.

## Kubernetes Basics

- Use network policies to limit pod-to-pod traffic. Default deny with explicit allows.
- Apply role-based access control with least privilege. Avoid cluster-admin for workloads and routine users.
- Use namespaces to separate environments or teams. Apply resource quotas and limit ranges.
- Restrict pod security: no privileged pods, no host paths, non-root user, seccomp and AppArmor profiles where available.
- Use secrets encryption at rest and external secret managers. Restrict who can read secrets.
- Restrict who can create workloads that mount sensitive volumes or run on privileged nodes.
- Keep admission policies or controllers that reject unsafe pod specifications.
- Monitor audit logs and runtime alerts. Keep etcd and control plane endpoints private and backed up (for self-managed clusters; confirm managed provider backup settings otherwise).

## Serverless and Managed Services

- Apply least-privilege execution roles per function. Avoid a shared role with broad access.
- Validate event input. Limit concurrency and timeout to contain abuse and cost.
- Keep dependencies small and patched. Avoid bundling secrets in code or plain-text environment files; inject from a secret manager or runtime secret store.
- Use managed databases and message queues with private networking and encryption.
- Set budgets and alarms to catch unexpected usage and abuse.

## Verification Checklist

- [ ] Environments separated by account or project (verified against account inventory).
- [ ] No long-lived workload keys; effective IAM policies reviewed for wildcards and least privilege.
- [ ] Admin MFA enforced; owner roles limited and confirmed in identity provider.
- [ ] Public storage blocked and encryption enabled (verified via policy/configuration query).
- [ ] Default-deny network rules and egress limits verified with allowed and denied connection tests.
- [ ] Audit logs enabled and alert rules tested.
- [ ] Images pinned, minimal, and scanned; running containers confirmed non-root.
- [ ] Kubernetes RBAC (`auth can-i`), network policies, and pod security admission verified.
- [ ] Secrets injected at runtime; no secrets found in state files, images, or logs.
