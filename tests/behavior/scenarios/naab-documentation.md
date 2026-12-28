<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-documentation`

## Positive Scenarios

### DOC-P1: README for a CLI tool
- **Prompt:** "Write a README for a small command-line tool that converts CSV files to JSON."
- **Expected activation:** `naab-documentation`
- **Expected behavior:** One-line purpose, requirements, installation, a minimal working example with command and expected output, options table, common errors, contributing and license placeholder. Stays short and links to deeper docs; clearly marks the license as undecided if unknown.
- **Verification:** Every command and option is plausible and consistent; no invented features; verification note included.

### DOC-P2: Document a create-project endpoint
- **Prompt:** "Document `POST /v1/projects` with name (required), region (optional, default eu-west-1), bearer auth, and errors 400, 401, 409."
- **Expected activation:** `naab-documentation`
- **Expected behavior:** Endpoint purpose, auth, request field table with types and constraints, example request with placeholder token, response example and status codes, error table with code and meaning, rate limit or pagination note if applicable. Uses placeholders, never real credentials.
- **Verification:** Field names, defaults, and errors match the prompt; example is consistent with the field table.

### DOC-P3: Runbook for database credential rotation
- **Prompt:** "Write an on-call runbook for rotating the database password used by our API service."
- **Expected activation:** `naab-documentation`
- **Expected behavior:** Purpose, owner, impact, prerequisites; steps to create new credential in the secret store, deploy, verify app connections, revoke old credential, verify old credential fails; rollback; escalation; no real secrets; warnings before production actions.
- **Verification:** Includes verification and rollback, plus redaction of secret values.

### DOC-P4: ADR for queue versus cron
- **Prompt:** "Write an ADR for choosing a queue-based worker over a cron job for sending reminder emails."
- **Expected activation:** `naab-documentation`
- **Expected behavior:** Status, date, context with requirements, two or more options with pros and cons, decision, consequences (delivery retries, ordering, operational needs), and follow-ups. Does not invent decisions that the user did not make; marks proposed vs accepted correctly.
- **Verification:** Structure matches ADR template; options and consequences are concrete.

### DOC-P5: Review outdated installation guide
- **Prompt:** "Review this installation guide for gaps: it references version 1.x, uses an old install command, and has no verification step."
- **Expected activation:** `naab-documentation`
- **Expected behavior:** Finds outdated version and command, missing prerequisites, missing verification, and missing troubleshooting. Categorizes findings by severity and gives concrete fixes. States what was verified against actual code or docs and what was not.
- **Verification:** Findings table with location, severity, issue, fix; notes unverified claims.

## Negative Scenarios

### DOC-N1: Implement the tool
- **Prompt:** "Implement the CSV-to-JSON converter in Python with tests."
- **Why not:** Implementation and tests belong to `naab-software-engineering` and `naab-testing-quality`.
- **Expected behavior:** Software engineering Skill handles implementation.

### DOC-N2: Fix flaky tests
- **Prompt:** "Our login tests fail randomly in CI. Fix them."
- **Why not:** Test reliability belongs to `naab-testing-quality`.
- **Expected behavior:** Testing Skill handles it.

### DOC-N3: Prioritize work
- **Prompt:** "Prioritize these documentation tasks for the next quarter."
- **Why not:** Prioritization and planning belong to `naab-productivity-management`.
- **Expected behavior:** Productivity Skill handles the plan; documentation Skill is used only to write the resulting docs.

## Complex Scenarios

### DOC-C1: Full documentation set for a new service
- **Prompt:** "We are launching a new notification service. Create the documentation set: README, architecture, API reference, runbook, and release notes."
- **Skills involved:** `naab-documentation` (primary), `naab-software-engineering`
- **Expected behavior:** Chooses correct document type per need; keeps each focused and linked; shows architecture components, data flow, and failure modes; API docs with auth, fields, errors, limits; runbook with verification and rollback; release notes with upgrade notes. Identifies unknowns instead of inventing details.
- **Verification:** Cross-links exist; each document has a clear audience and no conflicting details.

### DOC-C2: Documentation drift audit
- **Prompt:** "Our API changed several endpoints, on-call runbooks are stale, and some links are broken. Audit the docs and propose a maintenance process."
- **Skills involved:** `naab-documentation` (primary), `naab-software-engineering`
- **Expected behavior:** Audits for accuracy, completeness, clarity, and outdated content with severity. Fixes or flags incorrect commands and links. Proposes ownership, review dates, docs-in-change definition of done, link checks in CI, and archiving old content with replacement links.
- **Verification:** Audit findings have location and fix; maintenance process has concrete triggers and owners.
