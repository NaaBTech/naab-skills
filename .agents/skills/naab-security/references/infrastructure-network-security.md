# Infrastructure and Network Security Reference

Read this for host hardening, network design, firewalls, SSH, TLS, and security testing of infrastructure.

## Linux Server Hardening

### Access

- Disable password login over SSH when possible. Use keys or short-lived certificates. Before applying changes, validate SSH configuration (`sshd -t`), keep an existing session open, and test key login and privilege escalation in a new session to avoid lockout.
- Set `PermitRootLogin no` where possible. If a platform or break-glass procedure genuinely requires root SSH, use `prohibit-password` with key-only access, source restrictions, and auditing, and document the exception. Require non-root users for administration and use privilege escalation with a clear audit trail.
- Restrict SSH, database, and management ports by source address in the firewall or security group.
- Use a bastion host, VPN, or access proxy for private networks.
- Remove unused users, keys, and service accounts. Review authorized keys regularly.

### Services and updates

- Disable or remove unused services and packages. Check listening ports and map each one to an owner.
- Keep the OS, kernel, runtime, and packages patched. Set an update schedule and alert on failures.
- Review installed cron jobs and systemd timers. They are a common persistence location.
- Set sensible file permissions. Do not use world-writable files or directories in sensitive paths.
- Protect configuration files that contain sensitive settings with restrictive ownership and mode.

### Logging and audit

- Ship authentication, sudo, and service logs to a central system with limited access.
- Enable audit logging where required. Protect logs from local tampering.
- Alert on repeated login failures, new admin users, key additions, and unexpected outbound connections.

### Common checks

- List listening sockets and confirm each is expected.
- Confirm firewall rules and default deny policy.
- Check for world-writable files in critical directories.
- Review users with shell access and members of administrative groups.
- Confirm automatic security updates or a patch process is active.

## Windows Server Hardening

- Keep Windows Update and endpoint protection active. Define a patch maintenance window.
- Use Group Policy for consistent security settings: password policy, lockout, audit policy, and firewall profiles.
- Restrict Remote Desktop by network rules and MFA where available. Disable legacy protocols such as SMBv1.
- Use dedicated low-privilege service accounts with managed service account features where possible.
- Enable PowerShell logging and review event logs for privilege changes and service installs.
- Apply least privilege to local administrators. Separate admin accounts from daily-use accounts.
- Protect event logs and use central forwarding.

## Network Security

### Segmentation

- Separate public, application, and data tiers by network or security group. Allow only required flows between tiers.
- Deny inbound by default. Allow explicit ports and sources (confirm management access rules are active first to avoid lockout). Review rules on a schedule and remove stale ones.
- Restrict outbound traffic where practical to reduce data-leak and command-and-control paths.
- Keep management networks separate from workload networks.

### Firewalls and proxies

- Prefer application-layer proxies for HTTP/TLS inspection, authentication, and rate limiting where appropriate. TLS interception breaks end-to-end encryption and certificate pinning: use it only where authorized, disclose it to affected users, and exempt sensitive or pinned traffic where policy requires.
- Do not expose admin interfaces or metrics endpoints to the public internet.
- Rate-limit and block by reputation where available; log blocked traffic.
- Validate and sanitize forwarded headers only from trusted proxies.

### DNS

- Use DNSSEC where supported to protect against DNS response tampering, and use registrar locks with MFA to prevent domain hijacking.
- Restrict who can change DNS records; enable audit logs.
- Split-horizon DNS must not reveal internal details publicly.
- Monitor for expiring domains and unexpected record changes.

## TLS and Certificates

- Use TLS 1.2 or 1.3 and current cipher suites. Disable obsolete protocols.
- Automate issuance and renewal. Alert before expiry and monitor renewal failures.
- Protect private keys with restrictive permissions or a hardware or managed key store.
- Verify hostnames and chains in clients. Do not disable certificate verification.
- Enable HSTS for suitable public sites and redirect plain HTTP to HTTPS.

## SSH and Remote Access

- Use modern key types and strong key passphrases where supported. Rotate keys on schedule and on departure.
- Consider short-lived certificates from an identity provider instead of long-lived keys.
- Disable forwarding features that are not needed. Set idle timeouts and connection limits.
- Log access and review sessions on critical hosts.

## Security Testing of Infrastructure

Test only authorized systems. Prefer a staging environment that mirrors production.

1. **Inventory and exposure:** confirm listening services, public endpoints, and certificate details.
2. **Configuration checks:** compare against a CIS benchmark or equivalent checklist for the OS or platform.
3. **Dependency and patch status:** list outdated packages and known issues.
4. **Access tests:** verify that unauthorized access and weak authentication fail.
5. **Network tests:** confirm segmentation and default deny rules from an allowed and a disallowed source.
6. **Remediate and re-verify:** patch, reconfigure, and re-run the same checks.

Avoid denial-of-service, brute-force volume, or destructive tests on production.

## Verification Evidence

- Effective firewall rules and default policy, with source and port scope.
- Listening ports mapped to owning services.
- Remote access (SSH/RDP/WinRM) effective configuration showing strong authentication, restricted sources, and privileged login controls.
- On Windows Server: SMBv1 disabled, endpoint protection and Windows Update status, and event log forwarding active.
- Certificate chain, hostname match, protocol version, and expiry date.
- Patch status and update logs.
- Log shipping status and alert rules.
