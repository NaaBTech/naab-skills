# Linux and Windows Administration Reference

Read this for host-level configuration, service management, patching, and troubleshooting.

## Linux Administration

### Inspecting the host

- OS and kernel version, uptime, and load.
- CPU, memory, disk usage, and inode usage.
- Running services and listening ports.
- Recent logs and failed units.
- Users, groups, and scheduled jobs.

Prefer reading system state with standard tools before changing anything.

### Services with systemd

- Keep unit files under version control and install them in the system unit directory.
- Set `Restart`, `User`, `WorkingDirectory`, and resource limits (`MemoryMax`, `TasksMax`, `LimitNOFILE`).
- Use `systemctl status`, `journalctl -u <service>`, and `systemctl --failed` to diagnose.
- Validate unit changes with `systemd-analyze verify` and reload the daemon before restarting.
- Avoid editing vendor unit files directly; use drop-in overrides when possible.

### Packages and updates

- Use the distribution package manager. Avoid mixing package sources without a reason.
- Apply security updates on a schedule. Test major updates in staging for critical hosts.
- Track manual package installs; they cause configuration drift.
- Keep service restarts after updates in a maintenance window.

### Users and permissions

- Use non-root users for services. Grant privilege only through deliberate, audited mechanisms.
- Keep SSH authorized keys reviewed. Remove keys for departed users.
- Set restrictive permissions on configuration with sensitive values.
- Avoid world-writable files and directories in system paths.

### Logs and diagnostics

- Use the journal and log files for service errors. Check timestamps against the incident window.
- Check disk space first for unexplained failures: full disks break logging and services.
- Use per-process resource views to find memory or CPU hogs.
- Keep time synchronized; clock skew hides causes across hosts.

### Files and backups

- Back up configuration and data before changes. Use version control for config where possible.
- Test restores, not just backup completion.
- Keep backups encrypted and access-controlled, in a separate failure domain.

## Windows Server Administration

### Inspecting the host

- OS version and patch level, uptime, and pending reboot status.
- Services and their startup state; recent service changes.
- Event logs for system, application, and security.
- Disk space, memory, and CPU trends.
- Scheduled tasks and local users or administrators.

### PowerShell practice

- Write scripts to a file for anything beyond a short command. Use `-NoProfile` for controlled runs.
- Use `-ErrorAction Stop` with try/catch for critical steps.
- Log actions and verify preconditions before changing settings.
- Test scripts in a lab or staging system first. Prefer what-if or dry-run options where available.

### Services and updates

- Document required services and their dependencies.
- Use a defined patch window. Reboot as required to complete updates.
- Avoid disabling endpoint protection or update settings for troubleshooting without restoring them.
- Keep service accounts least privilege; prefer managed service accounts where supported.

### Remote access

- Restrict Remote Desktop and WinRM by firewall rules and source. Require MFA where available.
- Use separate administrative accounts for administration.
- Enable audit logging and forward security events to a central store.
- Disable legacy protocols not in use.

### Event log troubleshooting

- Filter by time window, source, and event ID.
- Correlate with application logs and recent deployments or configuration changes.
- Check for service crashes and unexpected restarts.

## Patching and Maintenance Checklist

- [ ] Patch status and pending updates known
- [ ] Maintenance window and rollback or snapshot ready
- [ ] Backups verified before disruptive changes
- [ ] Services checked after patch and reboot
- [ ] Alerts silenced only for the planned window and restored
- [ ] Change recorded with result and any issues

## Verification

- Service state and health check after restart.
- Listening ports match expected services.
- Configuration test mode output before reload.
- Logs show no new errors after the change.
- Disk, memory, and load remain normal.
- On Windows, pending reboot state is cleared; remote access and firewall rules still allow authorized access.
- Backups have a verified restore test where data or configuration changed.
