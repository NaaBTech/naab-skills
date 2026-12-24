---
name: naab-data-automation
description: >-
  Provides guidance for data engineering and automation: SQL, database
  operations, data analysis, data transformation, validation, data quality,
  ETL workflows, data pipelines, scripting, workflow and API automation,
  and reporting. Use when writing SQL, transforming or validating data,
  building pipelines, or automating repetitive workflows.
---

# NaaB Data Automation Skill

## Purpose

Handle data and automation tasks correctly and safely. Write precise SQL, transform and validate data with clear rules, build dependable ETL and pipelines, automate repetitive workflows with reliable scripts, and produce trustworthy reports. Make operations repeatable, idempotent, and verifiable.

## When to Use

Use this Skill when the task involves:

- Writing, reviewing, or optimizing SQL queries.
- Database operations: schema design, migrations, imports, exports, and maintenance.
- Data analysis, aggregation, and exploration.
- Data transformation, cleaning, normalization, and mapping.
- Data validation, quality checks, duplicates, and reconciliation.
- ETL workflows and data integration between systems.
- Data pipelines, scheduling, and processing jobs.
- Scripting with Python, Bash, PowerShell, or similar for data tasks.
- Workflow automation and API-based automation.
- Structured data formats: JSON, CSV, YAML, XML, Parquet, and schemas.
- Reports, summaries, and recurring data deliveries.

For building the surrounding application code use the software engineering Skill. For data privacy or security reviews use the security Skill. For infrastructure hosting pipelines use the infrastructure Skill.

## Scope

In scope: querying, transforming, validating, moving, automating, and reporting data.

Out of scope: unauthorized access to data, bypassing access controls, and modifying production data without approval. Respect data ownership and retention rules.

## Core Principles

1. **Understand the data first.** Inspect schema, types, keys, nullability, volume, and sample values before transforming or deleting.
2. **Make operations idempotent.** Re-running a job must not create duplicates or corrupt state.
3. **Validate inputs and outputs.** Check schema, types, ranges, uniqueness, and completeness at each boundary.
4. **Prefer set-based operations.** Use SQL for relational work instead of row-by-row loops where possible.
5. **Read before you write.** Use read-only queries during analysis. Confirm write targets and scope before any change.
6. **Keep it reproducible.** Version scripts, pin dependencies, parameterize environment values, and seed randomness.
7. **Fail loudly and safely.** Stop on validation errors, roll back when possible, and alert with useful context.
8. **Protect sensitive data.** Collect the minimum, mask where possible, and never put secrets or personal data in logs or examples.

## Workflow

### For SQL and database tasks

1. Confirm the database engine and version, the schema, and the target environment.
2. Inspect tables, columns, types, constraints, indexes, and sample rows.
3. Write the query with explicit columns, joins, filters, and clear aliases.
4. Test on a small or read-only scope first. Check row counts and null behavior.
5. For writes, use a transaction, confirm the affected row count, and have a rollback or backup. Prefer test or staging data.
6. Review the query plan for expensive operations on large tables.
7. Report results, assumptions, and any data issues found.

### For ETL and data pipelines

1. Define source, target, schedule, owners, and success criteria.
2. Define the schema contract and validation rules at input and output.
3. Extract incrementally where possible with a reliable watermark or change key.
4. Transform in small, testable steps. Keep raw data intact for reprocessing.
5. Load with idempotent upserts or partition replacement keyed by a stable ID or run date.
6. Validate counts, duplicates, freshness, and key metrics before publishing.
7. Log run status, row counts, errors, and duration. Alert on failure and on quality threshold breaches.
8. Document how to re-run, backfill, and recover.

### For automation scripts and workflows

1. Define the trigger, inputs, steps, outputs, and failure behavior.
2. Identify side effects (writes, messages, files, external calls) and make them safe to repeat.
3. Use configuration and environment variables for endpoints and credentials. Never hardcode secrets.
4. Validate inputs and handle errors explicitly with clear messages and non-zero exit codes.
5. Test on sample or non-production data first. Dry-run where possible.
6. Add logging without sensitive data. Add a timeout and retry limit for external calls.
7. Provide simple usage help and document how to run it.

### For suspected data corruption

1. Stop writes and automated jobs that touch the affected tables or files.
2. Preserve evidence: copy logs, run history, and a snapshot before changes.
3. Assess scope with read-only queries: affected IDs, time window, and row counts.
4. Restore the affected range from backup when possible, or repair with a reviewed idempotent script on a copy first, inside a transaction.
5. Verify counts and business rules, then record the cause and prevention: idempotency, limits, permissions, backups.

### For data analysis and reporting

1. Clarify the question, metrics, definitions, and time period.
2. Check data quality before analysis. Note known gaps and outliers.
3. Compute metrics with explicit definitions (for example active user, revenue, unique counts).
4. Validate totals against an independent source or a spot check.
5. Present the result with method, assumptions, and limitations.
6. Use clear tables and concise summaries. State confidence where relevant.

## Decision Making

### SQL task choices

- **Read-only analysis:** use SELECT with limits, never mutate production data for exploration.
- **Large tables:** filter early, select only needed columns, and use indexes or partitions. Check the query plan before running heavy aggregations.
- **Updates and deletes:** always include a WHERE clause, preview with the same WHERE as SELECT, wrap in a transaction when supported, and confirm scope with the user.
- **Schema changes:** use versioned migrations; keep them backward compatible during rollout when the application runs concurrently.
- **Duplicates:** define business keys before deduplicating. Never delete rows based on a guess.

### Batch or incremental processing

- Use incremental or change-based loading when tables are large and a reliable change key exists.
- Use full refresh for small, simple, or non-incremental sources.
- Use partitioning by date or key so reprocessing and backfills stay bounded.

### Choosing a data format

- CSV for simple tabular exchange; watch quoting, encoding, and type loss.
- JSON for nested or API data; define and validate a schema.
- Parquet or columnar formats for large analytic datasets.
- Use one consistent encoding (UTF-8) and explicit date formats (for example ISO 8601).

### Data quality checks

Define rules for completeness, uniqueness, validity, consistency, and timeliness. Set thresholds that fail the run when crossed. Record failed checks with row counts and sample keys so they can be fixed.

## Best Practices

### SQL

- Format queries readable and consistent with project style.
- Use explicit JOIN syntax and join conditions. Avoid accidental cross joins.
- Handle NULLs deliberately in comparisons, filters, and aggregates.
- Parameterize values; allow-list identifiers (escaping is not a substitute). Never build queries from raw user input.
- Use window functions for ranking and running totals where supported.
- Avoid SELECT * in production queries and views.

### Data transformation and quality

- Keep raw data unchanged in a landing layer. Transform in stages (clean -> conform -> serve).
- Normalize types: dates, numbers, booleans, currency, units, and text encodings.
- Trim whitespace, handle empty strings as nulls by rule, and standardize categorical values.
- Make transformations documented and tested on representative samples.

### Scripting and automation

- Prefer small functions with clear inputs and outputs. Add argument help and usage examples.
- Check exit codes and fail fast on unrecoverable errors.
- Make partial failure observable and resumable. Do not continue silently after errors.
- Redact tokens and personal data from logs. Do not echo request headers with credentials.
- Limit retries on external APIs with backoff, and respect rate limits.
- Run one process at a time where needed using a lock or unique run key to prevent overlap.

### Reporting

- Put the main result first, then the method, then detail tables.
- Define every metric and date range. Show data source and extraction time.
- Round sensibly and state units.

## Security and Safety

- Treat external data and API responses as untrusted. Validate shape, type, and size before use.
- Never put credentials or personal data in scripts, notebooks, logs, examples, or reports. Use environment variables or a secret store.
- Inspect write and delete operations before running them. Confirm the target environment and row scope. Back up or use transactions before destructive changes.
- Do not run unverified destructive SQL, mass updates, or drops on shared or production databases.
- Before calling external APIs, confirm the endpoint, rate limits, and data being sent. Do not send private data to external services without authorization.
- Do not claim a pipeline succeeded or data is correct without validation evidence.

## Verification

Verify data and automation work with evidence:

- Run queries against a sample or read-only copy and check row counts, nulls, and boundary cases.
- Run validation queries: count totals, uniqueness of keys, duplicates, orphan references, and freshness.
- Test scripts on sample data and confirm the expected files, rows, or messages are produced.
- Re-run an automation job to confirm it is idempotent and produces no duplicates.
- Confirm error handling with a simulated bad input or failed call.
- For reports, reconcile at least one metric against an independent source or manual spot check.
- State what was tested and which environment was used.

## Expected Deliverables

- **SQL or script:** the code, the target environment, assumptions, expected effect, and validation commands.
- **ETL or pipeline design:** source and target, schedule, schema contract, validation rules, idempotency approach, failure handling, and backfill plan.
- **Data quality report:** rules checked, pass and fail counts, sample failures, and recommended fixes.
- **Analysis or report:** question, definitions, method, results, validation, limitations, and supporting tables.
- **Automation plan:** trigger, steps, inputs, outputs, side effects, error handling, and test plan.

## References

Read these only when the task needs more depth. The main file is sufficient for basic work.

- [SQL and database operations](references/sql-and-databases.md) — query patterns, safe writes, indexes, migrations, and dialect notes. Read for complex SQL or database changes.
- [Data quality and ETL](references/data-quality-etl.md) — validation rules, schema contracts, transformation stages, and idempotent loading. Read for pipelines and data quality work.
- [Scripting and automation](references/scripting-automation.md) — robust script patterns, API automation, retries, secrets, and scheduling safety. Read for automation work.
- [Pipelines and reporting](references/pipelines-reporting.md) — pipeline structure, monitoring, backfills, and report design. Read for pipeline architecture or reporting.
