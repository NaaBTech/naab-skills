# Scripting and Automation Reference

Read this for writing reliable automation scripts, API automation, and scheduled workflows.

## Script Design

### Basics

- Write scripts to a file and run the file. Avoid long inline one-liners for anything that changes data.
- Use clear argument parsing with help text and usage examples. Validate inputs before work starts.
- Read secrets and environment-specific values from environment variables or a secret store. Never hardcode them.
- Make the script safe to run twice. Use idempotency keys or check-before-write.
- Return exit code 0 on success and non-zero on failure. Print clear error messages to standard error.
- Use a timeout for external calls and a bounded retry count with backoff.

### Structure

A practical structure for any language:

1. Parse and validate configuration and inputs.
2. Check prerequisites (connectivity, permissions, required files).
3. Support a dry-run mode for changes.
4. Run the main work in small steps with logging.
5. Validate outputs and summarize results.
6. Report errors with context and leave partial state recoverable.

### Logging

- Log start, key steps, counts, and finish with timestamps.
- Log errors with enough context to debug (IDs, HTTP status, response code) but redact tokens, secrets, and personal data.
- Do not print full request headers or full response bodies with sensitive data.

## API Automation

### Before writing

- Read the API documentation for the current version: authentication, rate limits, pagination, idempotency, error format.
- Confirm what data will be sent and whether that is authorized.

### Practice

- Use a client with sensible timeouts and TLS verification enabled.
- Handle pagination with a cursor or page loop and a safety cap on pages.
- Retry only safe or idempotent requests on transient errors (timeouts, 429, and transient 5xx such as 500, 502, 503, 504) with exponential backoff plus jitter and respect for `Retry-After`.
- Do not retry validation errors (4xx) blindly.
- Check response status and body shape before acting on them.
- Send an idempotency key on create operations when the API supports it.
- Validate the payload before sending; never echo tokens in logs.
- Test against a sandbox or read-only endpoint first.

### Webhooks and event-driven automation

- Verify signatures and timestamps before processing.
- Make handlers idempotent by event ID.
- Return quickly and process long work asynchronously.

## Scheduling and Workflow Automation

- Run one instance at a time where required using a lock, unique run ID, or scheduler setting.
- Check for overlapping or missed runs.
- Record each run's result: start, end, status, row or item counts, and errors.
- Alert on failure and on unexpected results such as zero processed items.
- Store run state so interrupted jobs can resume safely.
- Keep schedules in version control when the platform allows.

## Shell Script Care

- Quote variables to handle spaces and special characters.
- Use strict error handling: in Bash use `set -euo pipefail`; in POSIX sh use `set -eu` (no `pipefail`); in PowerShell use `Set-StrictMode -Version Latest`, `$ErrorActionPreference = 'Stop'`, and check `$LASTEXITCODE` for native commands. Add explicit checks where cleanup is needed.
- Avoid constructing commands from untrusted input. Pass arguments as arrays or parameters.
- Before destructive file commands, verify path variables are non-empty and resolved to the intended target (prefer dry-run first).

## Handling Partial Failure

- Process in batches with checkpoints so a failure does not force a full restart.
- Record processed item IDs so retries skip completed work.
- Distinguish retryable and permanent errors.
- Produce a summary of succeeded, skipped, and failed items with reasons.

## Testing Automation

1. Run against sample or sandbox data.
2. Use dry-run mode where available and inspect planned actions.
3. Simulate failure: bad input, timeout, permission denied, empty result.
4. Re-run to confirm idempotency.
5. Verify logs contain no secrets.

## Verification Checklist

- [ ] Inputs and configuration validated with clear messages
- [ ] Secrets from environment or secret store, not source
- [ ] External calls have timeouts and bounded retries
- [ ] Script is idempotent and safe to re-run
- [ ] Logs are useful and redact sensitive data
- [ ] Exit codes are correct
- [ ] Dry-run or sandbox test completed before production use
