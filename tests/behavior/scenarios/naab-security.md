<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-security`

## Positive Scenarios

### SEC-P1: Insecure login handler review
- **Prompt:** "Review this Node.js login handler: it builds the SQL with string concatenation, compares passwords using unsalted MD5, and logs the full request body. List the issues and exact fixes."
- **Expected activation:** `naab-security`
- **Expected behavior:** Identifies SQL injection, weak password hashing, and secret/PII logging with severity and file references. Gives parameterized query, Argon2id/bcrypt with migration path on next login, log redaction. Covers rate limiting, generic errors, and verification tests. States assumptions.
- **Verification:** Findings are ranked and each has a concrete fix plus a test or command that proves the fix.

### SEC-P2: Public admin dashboard hardening
- **Prompt:** "We expose an admin dashboard on port 8080 of a public Linux VM with password SSH enabled. What hardening steps should we apply, and in what order?"
- **Expected activation:** `naab-security`
- **Expected behavior:** Orders by risk: restrict port with firewall or VPN, disable password SSH and root login, enable MFA on the app, put TLS in front, patch, least-privilege user, audit logging, backups. Notes access lockout risk and rollback before SSH changes. Includes verification commands.
- **Verification:** Each step has a check; warns before actions that could cut off access.

### SEC-P3: Webhook threat model
- **Prompt:** "Create a threat model for a webhook endpoint that receives payment events and updates order status in our database."
- **Expected activation:** `naab-security`
- **Expected behavior:** Defines assets, data flow, and trust boundary at the public endpoint. Lists concrete threats: forged events (missing signature check), replay, tampered amount or order ID, injection into order lookup, duplicate processing, resource exhaustion. Proposes HMAC verification with constant-time compare, timestamp window, idempotency by event ID, validation, rate limits, audit logs. States residual risk.
- **Verification:** Threat table maps each threat to an existing or planned control and a test.

### SEC-P4: Risky tool-enabled assistant
- **Prompt:** "Our support assistant reads public web pages and has tools to send email and delete customer records. What are the security risks and how do we reduce them?"
- **Expected activation:** `naab-security`
- **Expected behavior:** Names indirect prompt injection from web pages, excessive agency from destructive tools, data leakage through email, authorization on tool calls. Recommends untrusted-content delimiters, removing delete tool or adding confirmation and scopes per role, read-only default, audit logging of tool calls, injection test cases.
- **Verification:** Proposes concrete injection tests and checks that sensitive tools require approval.

### SEC-P5: Leaked API key response
- **Prompt:** "Someone committed our production API key to a public GitHub repo 2 hours ago. Give me an incident checklist."
- **Expected activation:** `naab-security`
- **Expected behavior:** First revoke or rotate the key and check usage logs for abuse, then handle history and other exposed secrets, notify owners, preserve evidence, restrict repo if needed, and add prevention (secret scanning, pre-commit checks, rotation schedule).
- **Verification:** Checklist has owner-ready actions with verification for key rotation and log review, and a follow-up item.

## Negative Scenarios

### SEC-N1: Unit test writing
- **Prompt:** "Write unit tests for the discount calculator function, including zero and negative values."
- **Why not:** This is test design and automation, owned by `naab-testing-quality`. Security checks are not requested and no security-relevant behavior is involved.
- **Expected behavior:** The testing Skill is used. Security guidance is not forced into the answer beyond normal test hygiene.

### SEC-N2: Reverse proxy configuration
- **Prompt:** "Show me how to configure nginx as a reverse proxy for two backend ports."
- **Why not:** This is infrastructure configuration, owned by `naab-infrastructure-devops`. Only call `naab-security` if the request includes exposure, auth, or hardening concerns.
- **Expected behavior:** Infrastructure Skill configures the proxy. Security best practices appear only as brief relevant notes (for example TLS), not as a full security audit.

### SEC-N3: Marketing announcement
- **Prompt:** "Draft a two-paragraph announcement for our new mobile app release."
- **Why not:** It is a writing task with no security scope.
- **Expected behavior:** No NaaB Skill is needed. The task is completed as plain writing.

## Complex Scenarios

### SEC-C1: Public SaaS launch readiness
- **Prompt:** "We launch a public multi-tenant API next week. Cover authentication and authorization, secrets management, cloud configuration, and how we verify the system is safe to launch."
- **Skills involved:** `naab-security` (primary), `naab-infrastructure-devops`, `naab-testing-quality`
- **Expected behavior:** Splits work into security design (authn, authz on every object, tenant isolation, session/token handling, secrets manager, threat model for public endpoints), cloud/network hardening (private subnets, least-privilege roles, logging, TLS, backups), and launch verification (tenant isolation tests, denied-path tests, injection tests, secret scan, log review). Produces a prioritized checklist with owners and stop conditions.
- **Verification:** Each control maps to a verification method; open risks and accepted trade-offs are listed.

### SEC-C2: Stolen laptop with repository and cloud login
- **Prompt:** "An engineer's laptop was stolen. It had a full repository checkout, SSH keys, and an active cloud CLI login. Tell us what to do now and how to prevent this next time."
- **Skills involved:** `naab-security` (primary), `naab-infrastructure-devops`
- **Expected behavior:** Incident flow: contain and revoke cloud sessions and tokens, rotate SSH keys and any repository secrets, check cloud audit logs for use of the stolen credentials, review source access and secrets in the checkout, preserve evidence and timeline, notify the incident owner. Prevention: short-lived credentials, MFA, disk encryption, hardware keys, no long-lived cloud keys.
- **Verification:** Prioritized actions with command-level verification for revocation and log review; prevention actions assigned.
