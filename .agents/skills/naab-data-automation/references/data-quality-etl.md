# Data Quality and ETL Reference

Read this for data validation, transformation design, and idempotent loading.

## Data Quality Dimensions

| Dimension | Question | Example check |
|---|---|---|
| Completeness | Are required values present? | Null count on required columns |
| Uniqueness | Are keys unique where required? | Duplicate count by business key |
| Validity | Values match allowed type, format, or range | Email format, enum membership, positive amounts |
| Consistency | Related values agree | Order total equals sum of lines; status in allowed set |
| Timeliness | Data is fresh enough | Latest record timestamp within expected window |
| Accuracy | Values match reality or source | Reconciliation against source system |
| Referential integrity | References point to existing records | No orphan foreign keys |

## Schema Contracts

Define the expected shape of each dataset at input and output:

- Column names, types, nullability, and allowed values.
- Primary or business key and uniqueness rule.
- Expected row count range or freshness window.
- How schema changes are handled (fail, warn, or evolve).

Validate the contract at ingestion. Reject or quarantine bad rows with reasons instead of letting them flow through. Fail the run when quality thresholds are breached.

## Schema Evolution Rules

Choose a compatibility policy explicitly before evolving shared datasets or event schemas:

| Policy | Allowed changes | Breaking examples |
| --- | --- | --- |
| **Backward compatible** | New consumers read old data (add optional field with default, delete unused field). | Adding required field without default; changing field type. |
| **Forward compatible** | Old consumers read new data (add optional field old readers ignore, drop optional field). | Removing field old readers require; renaming field in place. |
| **Full compatible** | Both backward and forward (add/remove optional fields with defaults only). | Any required-field change or semantic redefinition. |

For breaking changes, publish a new schema version (for example `v2`), dual-write during transition, backfill/migrate consumers, and retire the old version only after all readers confirm migration.

## Data Quality Monitoring and Drift Detection

Beyond static pass/fail gates, track trends over time per critical dataset:

- **Freshness SLA:** alert when arrival lag exceeds the agreed window.
- **Volume anomaly:** compare row counts against rolling baselines (catch silent zero-row or duplicate-spike runs).
- **Distribution drift:** monitor null rate, cardinality, min/max, and categorical value shifts for unexpected changes.
- **Quarantine growth:** alert when rejected/quarantined row ratio rises above threshold even if the pipeline stays green.

## Transformation Stages

Organize transforms in clear layers:

1. **Raw / landing:** data as received, immutable, with ingestion timestamp and source metadata.
2. **Cleaned:** types normalized, text trimmed, duplicates resolved by rule, invalid rows flagged.
3. **Conformed:** consistent naming, units, currencies, dates, and categorical mappings across sources.
4. **Serving:** aggregated or shaped for reports and applications.

Keep raw data so you can reprocess after fixing a transformation bug.

## Cleaning Rules

- Standardize text encoding (UTF-8), trim whitespace, and handle empty strings consistently per rule.
- Normalize dates to ISO 8601 and handle time zones explicitly. Store UTC and convert for reporting where needed.
- Normalize numbers: decimal separators, currency codes, units, and rounding.
- Map categories with an explicit mapping table. Record unmapped values instead of dropping silently.
- Handle duplicates with a documented rule (keep latest by timestamp, or merge) based on a stable key.
- Keep an audit column for transformations applied where practical.

## Idempotent Load Patterns

Choose based on data size and source:

- **Full replace by partition:** delete and reload a day or key range inside one transaction, or atomically swap partitions.
- **Upsert by key:** insert or update rows by stable ID with a modified timestamp, and only overwrite when the incoming timestamp is strictly newer; on equal timestamps keep the existing row or use a deterministic tie-breaker such as a source sequence number, so replays stay idempotent (unless full replay is intended).
- **Append with deduplication key:** append immutable events; deduplicate downstream by event ID.
- **Watermark incremental load:** track the last processed timestamp or sequence; handle late-arriving data with a lookback window or separate repair job.

Never rely on "run once" behavior. Every job must be safe to re-run.

## Validation Checks During a Pipeline

Place checks at key points:

1. **After extract:** file exists, size reasonable, schema matches contract, expected column count.
2. **After transform:** row count change within expected range, no unexpected nulls, keys unique.
3. **Before publish:** freshness, reconciliation totals, referential integrity, no quality threshold breach.

On failure: stop, keep raw input, write a clear error with sample failing rows (redacted), and alert. Do not publish partial bad data silently.

## Reprocessing and Backfill

- Design jobs to accept a date range or partition parameter.
- Keep raw data and transformation logic versioned so past periods can be reprocessed.
- Apply backfills to a bounded range and monitor load on the source and target.
- Verify results against totals before marking backfill complete.

## Handling Personal Data

- Validate and process only required fields. Mask or exclude identifiers from logs and downstream analytics where possible.
- Apply retention and deletion rules to raw and derived data.
- Use synthetic data in examples and tests.

## Verification Checklist

- [ ] Schema contract validated at input and output
- [ ] Duplicate, null, range, and referential checks implemented
- [ ] Job re-run on sample data to confirm idempotency (no duplicates or stale overwrites)
- [ ] Failure handling tested with bad input: stops publish and reports sample rows without secrets
- [ ] Totals reconciled against source data
- [ ] Raw data retained for reprocessing
- [ ] Backfill procedure documented and bounded
