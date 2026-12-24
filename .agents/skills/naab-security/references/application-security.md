# Application and API Security Reference

Read this when reviewing application code, designing APIs, or fixing authentication and input-handling issues. It expands the "Application and API security" section of the main Skill.

## Secure Coding Checklist

### Input and output

- Validate input at the boundary with allow-lists: type, length, range, format, and allowed values.
- Reject unknown or extra fields in JSON and form payloads on write endpoints, unless the API contract explicitly specifies ignoring them safely; never mass-assign privileged fields.
- Encode output for its exact context: HTML body, HTML attribute, URL, JavaScript, and CSS (parameterize SQL instead of encoding).
- Use framework auto-escaping. Do not disable it with raw output helpers unless content is sanitized with a maintained library.
- Never pass raw input to shell commands, dynamic code evaluation, file paths, redirects, or template strings.
- Normalize and canonicalize paths before checking that they stay inside an allowed directory.

### SQL and data access

- Use parameterized queries or prepared statements for every value.
- For dynamic identifiers (table or column names), map input to a fixed allow-list; do not concatenate.
- Apply least privilege to database users. The application user should not own the schema or have admin rights.
- Avoid detailed database errors in responses. Log them server-side without secrets.

### Authorization

Check authorization on the server for every request that touches an object or action:

1. Who is the caller? Authenticated identity and session state.
2. What are they allowed to do? Role, ownership, tenant, and attribute rules.
3. Does the target belong to the caller's scope? Reject other tenants' or other users' object IDs.
4. Is the action allowed for this state? For example, cannot approve their own request.

Common failures: checking only the UI, trusting a client-sent role or user ID, missing checks on one endpoint, and overly broad roles.

### Authentication and sessions

- Store passwords with a current adaptive hash (Argon2id or bcrypt with a safe cost) and per-password salt. Rehash on login when parameters change.
- Enforce password or passkey policy that resists guessing without harming usability. Block common passwords.
- Use multi-factor authentication for admin and sensitive accounts.
- Sessions: random high-entropy IDs, secure cookie attributes (HttpOnly, Secure, SameSite), CSRF protections (anti-CSRF tokens or Origin/Referer checks) for cookie-authenticated state-changing requests, short idle and absolute timeouts, rotation after login and privilege change, invalidation on logout.
- Reset and recovery flows: single-use expiring tokens, no account enumeration, notify the user of changes.

### API protections

- Authenticate every endpoint except explicitly public ones (health, login, password reset). Verify tokens server-side: signature, issuer, audience, expiry, and revocation where relevant.
- Use scopes or permissions per endpoint and per object.
- Set limits: request body size, pagination limits, query depth, rate limits, and timeouts.
- CORS: allow only known origins with the needed methods and headers. Do not reflect arbitrary origins with credentials.
- Webhooks: verify signatures or shared secrets with constant-time comparison; reject stale timestamps; make handlers idempotent.
- Return generic errors to clients and detailed errors only to logs with a correlation ID.

### Security headers (web)

- Content-Security-Policy to limit script and resource sources.
- Strict-Transport-Security on HTTPS sites.
- X-Content-Type-Options: nosniff.
- Frame embedding controls using Content-Security-Policy `frame-ancestors` (and `X-Frame-Options` for legacy clients) to reduce clickjacking.
- Referrer-Policy set to a conservative value.

## OWASP-Aligned Review Areas

Use the current OWASP Top 10 edition and ASVS as the primary reference (verify current category numbering against the official publication). Practical review areas:

1. Access control failures, including missing checks, privilege escalation, and server-side request forgery (SSRF).
2. Cryptographic failures: weak algorithms, plaintext sensitive data, and bad key handling.
3. Injection: SQL, command, template, LDAP, log, and expression injection.
4. Insecure design: missing threat model, missing limits, and unsafe business logic.
5. Security misconfiguration: defaults, debug mode, exposed admin tools, and verbose errors.
6. Software supply chain and vulnerable components: outdated dependencies, unverified builds, and compromised packages.
7. Authentication and session failures.
8. Software and data integrity failures: unsigned updates and untrusted deserialization.
9. Logging, alerting, and monitoring failures.
10. Mishandling of exceptional conditions: failing open, swallowed errors, or unsafe error recovery.

## Review Procedure

1. Identify the entry points and data flow of the changed code.
2. Check authentication, authorization, input validation, output encoding, and error handling on each path.
3. Search for risky patterns: raw queries, shell execution, path joins with user input, deserialization, dangerous file upload, open redirects, and missing rate limits.
4. Check secrets handling and logs.
5. Write a small test or command that demonstrates the issue where safe to do so.
6. Report findings with a fix and a test to prove the fix.

## Verification Examples

- Send the same request as another user and confirm access is denied.
- Send an extra or unknown field and confirm it is rejected (unless the API contract explicitly specifies ignoring it safely).
- Send an input with quote, script, and control characters and confirm correct storage and display.
- Call an endpoint without a token, with an expired token, and with the wrong role; all must fail closed.
- Inspect response headers and error bodies for leaks.
