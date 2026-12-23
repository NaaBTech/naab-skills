# Pipelines and Reporting Reference

Read this for pipeline architecture, monitoring, backfills, and report design.

## Pipeline Design

### Components

A pipeline typically has four parts, each testable on its own:

1. **Extract:** pull data from source with a bounded scope and record the source and time.
2. **Transform:** clean, validate, and shape data in documented steps.
3. **Validate:** run quality checks and stop on threshold breach.
4. **Load or publish:** write to target idempotently and make results available.

Keep orchestration config thin and readable. Keep transformation logic in version-controlled code.

### Batch or incremental

| Approach | Use when | Notes |
|---|---|---|
| Full refresh | Small or simple data; no reliable change key | Simple, may be slower and costlier |
| Incremental by watermark | Large tables with a reliable updated timestamp or sequence | Handle late data with a lookback window |
| Change data capture | High volume, near real-time need | More complex to operate |
| Partition replace | Data naturally grouped by date or key | Good for reprocessing bounded ranges |

### Failure design

- Fail fast on invalid input or failed checks; do not publish bad data.
- Make each stage restartable and idempotent.
- Retry transient source or network errors with limits and backoff.
- Quarantine bad rows with reasons where partial processing is acceptable and approved.
- Keep raw input so a failed run can be reprocessed after a fix.

## Pipeline Reliability

### Monitoring

Track per run:

- Status, duration, and start time.
- Row counts at each stage and differences between stages.
- Failed validation checks and sample failures.
- Freshness of the target data.

Alert on failure, on no run when expected, on duration much longer than usual, and on row counts far outside normal range.

### Scheduling safety

- Prevent overlapping runs where shared data is written.
- Detect missed schedules.
- Use isolated environments for development runs. Never let a test run write to production targets by mistake.

### Backfills

- Parameterize by date range or partition key.
- Bound concurrency and rate to protect sources.
- Validate totals and quality after backfill against the source or previous result.
- Record the range completed and the result.

### Access and secrets

- Store connection strings and tokens in a secret manager or environment injection.
- Grant the pipeline only the permissions it needs on source and target.
- Restrict who can read and rerun production jobs.
- Do not include personal data or secrets in logs and alert messages.

### Change data capture (CDC) and streaming architectures

Choose the simplest ingestion mode that matches freshness and complexity needs:

| Pattern | Use when | Key operational rules |
| --- | --- | --- |
| **Batch / watermark** | Minutes-to-hours latency acceptable; reliable updated key. | Idempotent partition/upsert load; lookback window for late rows. |
| **CDC (log-based)** | Deletes and exact row history must be captured without polling source queries. | Monitor replication slot/lag, handle initial snapshot + stream handoff atomically, apply tombstones idempotently. |
| **Event streaming** | Low-latency multi-consumer workflows (for example Kafka-style logs). | Key events for ordering, use explicit schema registry/contracts, design dead-letter queues (DLQ) for poison-pill records, track consumer lag. |

For streaming pipelines: define event-time vs processing-time watermarks, bound late-data windows, keep handlers idempotent (at-least-once delivery is common), and alert on consumer lag and DLQ depth.

### Data governance and lineage

- **Ownership and stewardship:** assign one dataset owner (schema/business rules) and record it in a lightweight data catalog or metadata registry.
- **Data lineage (provenance):** record upstream sources, transformation code version/commit, run timestamp, and downstream consumers so impact analysis and corruption tracing are fast.
- **Classification and lifecycle:** tag sensitive fields (PII, confidential, financial), enforce access policies consistently on derived tables, and propagate retention/deletion rules downstream.
- **Pipeline observability:** expose structured run events (run ID, code SHA, input/output row counts, schema version, duration, lag, DLQ count) tied to actionable alerts.

## Reporting Design

### Start from the decision

Ask what action the reader takes from the report. Include only data that supports that decision.

### Structure

1. **Headline:** the main result in one or two sentences.
2. **Key metrics:** a small table with current value, previous value, and change.
3. **Definitions:** metric names and exact rules, date range, time zone, and source.
4. **Breakdowns:** by period, segment, or category where useful.
5. **Data quality notes:** known gaps, late data, or partial periods.
6. **Details:** appendix or link for raw tables.

### Metric quality

- Define each metric precisely: what is counted, filters, deduplication, time window, and time zone.
- Be careful with unique counts across periods; unique users over a month is not the sum of weekly uniques.
- Reconcile at least one key metric against an independent query or source before publishing.
- State the extraction time and when data may be revised.

### Formatting

- Round to sensible precision and label units and currency.
- Use tables for comparisons. Label every column clearly.
- Highlight deltas, anomalies, and missing data without exaggerating.
- Keep charts simple with clear titles, axis labels, and time ranges.

## Recurring Report Automation

- Generate from a repeatable query or pipeline, not manual copy steps.
- Version report definitions. Validate the output before delivery.
- Send to the intended recipients only. Do not include sensitive personal data.
- Include the data period, generation time, and any known data issues.
- Provide a clear owner for the report and its definitions.

## Verification Checklist

- [ ] Pipeline stages are separate and testable
- [ ] Runs are idempotent and safe to retry
- [ ] Validation gates block bad data from publishing
- [ ] Row counts, freshness, and failures are monitored and alerted
- [ ] Dev/test runs are isolated from production targets; overlap prevented where required
- [ ] Secrets and personal data are redacted from logs/alerts; least-privilege access applied
- [ ] Backfill procedure bounded and documented
- [ ] Report metrics defined with date range, time zone, and source
- [ ] At least one metric reconciled against an independent source
