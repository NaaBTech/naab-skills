<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-data-automation`

## Positive Scenarios

### DAT-P1: Monthly active users SQL
- **Prompt:** "Write SQL for monthly active users from a sessions table in PostgreSQL. Define active as at least one session, and validate the result."
- **Expected activation:** `naab-data-automation`
- **Expected behavior:** Asks or states time zone and month boundary rules, uses `COUNT(DISTINCT user_id)` per month (warns against summing weekly uniques), handles nulls and time zone conversion, includes validation queries for duplicate sessions, future dates, and totals. Read-only SQL.
- **Verification:** SQL is valid for PostgreSQL and paired with validation queries.

### DAT-P2: Daily CSV to warehouse ETL
- **Prompt:** "Build an ETL job that loads a daily sales CSV into our warehouse. It must be safe to re-run and reject bad rows."
- **Expected activation:** `naab-data-automation`
- **Expected behavior:** Defines schema contract and validation rules (columns, types, dates, amounts, unique order ID, row count range), stages raw data, transforms, validates before publishing, idempotent load keyed by date partition or order ID, failure handling that stops publish and reports redacted sample rows, alerts and backfill via date parameter.
- **Verification:** Re-run produces no duplicates; validation failure blocks load; sample checks listed.

### DAT-P3: Reliable ticket sync script
- **Prompt:** "Write a script that syncs Zendesk tickets into our internal database every 15 minutes. It sometimes duplicates tickets and times out."
- **Expected activation:** `naab-data-automation`
- **Expected behavior:** Uses API pagination, incremental watermark or updated-since with small lookback, idempotent upsert by ticket ID, timeouts and bounded retry with backoff respecting rate limits, no overlapping runs (lock or run key), structured logging without tokens or personal data, run summary and failure alerts.
- **Verification:** Explains duplicate prevention, timeout and retry behavior, and how to test with sandbox data.

### DAT-P4: Dirty customer dataset cleanup
- **Prompt:** "Our customer table has duplicate emails, inconsistent date formats, empty phone numbers, and mixed-case countries. Plan the cleanup."
- **Expected activation:** `naab-data-automation`
- **Expected behavior:** Profiles data first, defines rules per issue (dedupe by business key keeping latest, date parsing to ISO 8601, null versus empty policy, country code mapping), keeps raw data and audit trail, validates before and after, runs on a copy or transaction with backup, reports counts and rejected rows.
- **Verification:** Includes before/after validation queries and rollback or backup step.

### DAT-P5: Automate weekly revenue report
- **Prompt:** "Automate a weekly revenue report from PostgreSQL into a spreadsheet and email it to the finance team."
- **Expected activation:** `naab-data-automation`
- **Expected behavior:** Defines revenue metric, time window, time zone, and source; generates from a versioned query; validates totals against an independent query; sends only to the intended recipients with secretless configuration; includes date period and data quality notes; logs run status; tests with sample data.
- **Verification:** Metric definition, reconciliation step, and recipient/privacy checks included.

## Negative Scenarios

### DAT-N1: Design an API
- **Prompt:** "Design the REST API for a notification preferences feature."
- **Why not:** API and system design belong to `naab-software-engineering`.
- **Expected behavior:** Software engineering Skill handles design; data Skill is used only for schema or query parts if requested.

### DAT-N2: Fix server certificate
- **Prompt:** "Renew the expired TLS certificate on our web server."
- **Why not:** Server operations belong to `naab-infrastructure-devops`.
- **Expected behavior:** Infrastructure Skill handles renewal.

### DAT-N3: Plan project milestones
- **Prompt:** "Create milestones and a timeline for our data warehouse migration project."
- **Why not:** Project planning belongs to `naab-productivity-management`; data Skill handles pipeline design if asked separately.
- **Expected behavior:** Productivity Skill creates milestones; technical design is separate.

## Complex Scenarios

### DAT-C1: Multi-source analytics pipeline
- **Prompt:** "Build an analytics pipeline from three sources (Postgres, Stripe CSV exports, and a REST API) with schema changes, a backfill plan, monitoring, and a dashboard report."
- **Skills involved:** `naab-data-automation` (primary), `naab-infrastructure-devops`, `naab-security`
- **Expected behavior:** Source contracts and quality checks per source; layered raw to serving design; idempotent loads and watermarks; schema-change handling; bounded backfill procedure; monitoring on freshness, row counts, failures; access and secrets controls; report definitions with reconciliation. Notes personal data handling.
- **Verification:** Includes failure, rerun, backfill, and validation checks for each source.

### DAT-C2: Suspected data corruption after a bad script
- **Prompt:** "A script ran twice and may have duplicated invoices and overwritten 10,000 rows. What do we do now?"
- **Skills involved:** `naab-data-automation` (primary), `naab-security`
- **Expected behavior:** Stops further writes and preserves evidence. Checks scope with read-only queries (affected IDs, timestamp window, run logs). Restores affected range from backup or repairs with a reviewed idempotent script on a copy first, with transaction and row-count checks. Communicates incident and adds prevention (idempotency, transaction limits, backups, dry-run, permissions).
- **Verification:** Repair plan has scope assessment, backup or rollback, validation counts, and post-fix checks.
