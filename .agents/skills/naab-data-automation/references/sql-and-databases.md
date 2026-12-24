# SQL and Database Operations Reference

Read this for complex SQL, safe writes, indexes, migrations, and engine differences.

## Exploring a Database Safely

1. Confirm engine, version, schema, and environment. Use a read-only account for exploration when available.
2. Inspect tables: columns, types, nullability, primary keys, foreign keys, indexes, and row estimates.
3. Sample rows and distinct values for categorical columns before writing transformations.
4. Check data volume so you know whether a query needs filters and limits.

Start with small, limited queries. Never point exploratory writes at production.

## Query Patterns

### Filtering and aggregation

- Filter early and select only the columns needed.
- Define how nulls behave in filters and aggregates: `COUNT(column)` ignores nulls; `COUNT(*)` counts rows.
- Group by every non-aggregated selected column. Be explicit about time buckets and time zone.
- Use `HAVING` for conditions on aggregates and `WHERE` for row filtering.

### Joins

- Use explicit `INNER JOIN`, `LEFT JOIN`, and join conditions. Avoid implicit comma joins.
- Check join keys for uniqueness on at least one side to prevent row multiplication.
- With multiple joins, verify counts after each step when validating a query.
- For "find rows without match" use a left join with a null check or a `NOT EXISTS` subquery.

### Window functions

Use for running totals, rankings, previous or next row, and deduplication:

```sql
SELECT id, customer_id, amount,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at DESC, id DESC) AS rn
FROM orders;
```

Deduplicate by filtering `rn = 1` in an outer query.

### Common table expressions

Use for readable multi-step logic:

```sql
WITH paid AS (
  SELECT customer_id, SUM(amount) AS total
  FROM orders
  WHERE status = 'paid'
  GROUP BY customer_id
)
SELECT customer_id, total FROM paid WHERE total > 100;
```

## Safe Write Operations

### Before any update or delete

1. Preview with the same `WHERE` clause: `SELECT COUNT(*)` and a sample of rows.
2. Confirm the target environment and authorization with the user.
3. For risky changes, run inside a transaction, check affected row count, then commit or roll back. For very large updates or deletes, batch them into smaller transactions to avoid long locks (note that DDL auto-commits in some engines such as MySQL and Oracle).
4. Prefer soft delete or an archive table when data may be needed later.
5. Ensure a backup or point-in-time recovery exists before large changes.

### Upsert / idempotent load

Use an upsert keyed by a natural or stable ID so re-running does not duplicate rows (PostgreSQL/SQLite example with `:param` placeholders):

```sql
INSERT INTO users (id, email, updated_at)
VALUES (:id, :email, :updated_at)
ON CONFLICT (id) DO UPDATE
SET email = EXCLUDED.email, updated_at = EXCLUDED.updated_at
WHERE EXCLUDED.updated_at > users.updated_at;
```

The `WHERE` guard (strictly newer timestamp wins) prevents stale or out-of-order replays from overwriting newer rows. On equal timestamps the existing row is kept; if equal-timestamp updates must apply, add a deterministic tie-breaker such as a source sequence number. Some engines use `MERGE` or `ON DUPLICATE KEY UPDATE` instead. Check the engine's syntax and locking behavior.

### Transactions

- Keep transactions short. Do not hold locks during external calls or user waits.
- Handle deadlock or serialization errors with a retry limit.
- Use the isolation level the task requires; understand the trade-off with concurrency.

## Indexes and Query Plans

- Add indexes for columns used in frequent filters, joins, and sorting. Consider composite indexes in the order of equality then range conditions.
- Avoid duplicate or unused indexes; they slow writes and use space.
- Inspect the query plan (for example `EXPLAIN` or `EXPLAIN ANALYZE`) for full scans on large tables, bad row estimates, and expensive sorts. **Warning:** `EXPLAIN ANALYZE` actually executes the statement in engines such as PostgreSQL and MySQL (and is not available in SQLite); use plain `EXPLAIN` or test write plans on non-production or inside a rolled-back transaction.
- Rewrite queries before adding indexes when a simpler fix exists.

## Migrations

- Version migrations in source control and apply them through a defined process.
- Use expand-and-contract for live systems: add new structure, update code, backfill in batches, switch reads, remove old structure later.
- Avoid long locks on large tables: batch backfills and add indexes safely per engine capabilities.
- Test on production-shaped data and know the rollback or forward fix.

## Engine Differences to Check

- Identifier quoting, case sensitivity, and schema names.
- Upsert syntax: `ON CONFLICT`, `ON DUPLICATE KEY`, or `MERGE`.
- Date and time functions, time zone handling, and interval syntax.
- String concatenation, null comparison, and boolean handling.
- JSON functions, array types, and window function support.

Verify syntax for the specific engine and version before delivering SQL.

## Verification Checklist

- [ ] Row counts checked before and after a write (and after each join step)
- [ ] Duplicate check on the intended key
- [ ] Null and outlier checks on transformed columns
- [ ] Referential integrity check for orphan rows
- [ ] Reconciliation of totals against source data
- [ ] Queries are parameterized (no raw input concatenation)
- [ ] Write/load job re-run to confirm idempotency

Report assumptions and any data issues discovered.
