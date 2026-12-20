# API, Database, and Performance Reference

Read this for API design and integration, database schema and migrations, and performance work.

## API Design

### Resources and operations

- Use clear nouns for resources and standard methods (list, get, create, update, delete) for CRUD.
- Use actions only for operations that do not fit CRUD (for example send, approve, cancel), named clearly.
- Keep URLs and payloads consistent across endpoints.
- Return useful status codes and a consistent error shape with a stable error code, message, and optional field details.

### Requests and responses

- Validate all input: required fields, types, ranges, enums, and reject (or explicitly handle) unknown fields.
- Use explicit response fields instead of leaking database rows directly.
- Paginate list endpoints with a stable sort and cursor or page parameters. Set maximum page sizes.
- Provide idempotency keys for create or payment style operations that may be retried.
- Use ISO 8601 timestamps with time zone, explicit units, and documented null and default behavior.
- Version public APIs. Add fields compatibly; deprecate before removal and document timelines.

### Backend behavior

- Authenticate and authorize at the boundary and on each object.
- Enforce timeouts on incoming requests and outbound calls.
- Retry only idempotent outbound calls (or those guarded by an idempotency key) with backoff, jitter, and a limit.
- Use transactions or compensating actions for multi-step writes.
- Validate webhook signatures and process idempotently.
- Keep handlers thin; put rules in testable functions or services.

### Integration tests

- Test against a real database or faithful stand-in for query and serialization behavior.
- Cover validation errors, unauthorized access, not found, and conflicting writes.
- Test retries and duplicate delivery for idempotent endpoints.

## Database Design and Operations

### Schema

- Model from access patterns and invariants. Use primary keys, foreign keys, unique constraints, and not-null constraints.
- Choose column types that match data (exact types for money, timestamps with time zone, bounded text).
- Normalize to remove duplication; denormalize deliberately for read performance with a refresh strategy.
- Index foreign keys and frequent filter or sort columns. Avoid unused indexes.
- Add audit timestamps and, where required, soft delete fields with clear retention.

### Migrations

- Keep migrations small, versioned, and reviewed.
- Use expand-and-contract for zero-downtime changes: add new column or table, deploy code writing both, backfill, switch reads, stop writing to the old structure, and remove the old structure later.
- Test migrations on production-shaped data for lock time and duration.
- Avoid destructive changes without backup and explicit approval. Provide rollback or forward fix steps.

### Query performance

1. Identify the slow query and its real execution plan.
2. Check indexes, filters, joins, and row estimates.
3. Fix the query first (select only needed columns, filter early, avoid N+1), then add or adjust indexes.
4. Measure again with realistic data volume.

Avoid `SELECT *`, functions on indexed columns in filters where they prevent index use, and unbounded queries.

## Performance Optimization

### Measure first

- Define the target metric: latency percentile, throughput, memory, CPU, or cost.
- Profile or time the real workload. Find the dominant cost before changing code.
- Record a baseline and environment details.

### Common bottlenecks and fixes

| Bottleneck | Typical fix |
|---|---|
| Repeated network or database calls (N+1) | Batch, join, or preload data |
| Slow queries | Query rewrite, index, pagination, caching |
| Large payloads | Select fewer fields, compress, paginate, stream |
| CPU-heavy repeated work | Cache results, better algorithm, precompute |
| Memory growth | Fix leaks, bound caches and queues, stream data |
| Serial blocking work | Move to background jobs or parallelize safe work |
| Too many round trips | Batch calls or move logic closer to data |

### Caching

- Cache only after measuring. Identify the key, expiration, and invalidation path.
- Never cache user-specific or private data without strict per-user keys and access control.
- Handle cache failure gracefully; the source of truth remains correct.
- Measure hit rate and effect. Remove caches that do not help.

### Concurrency and scaling

- Keep services stateless for horizontal scaling; externalize session and shared state.
- Use connection pools with sensible limits and timeouts.
- Bound every queue and worker pool. Apply backpressure instead of unbounded growth.
- Make background work idempotent and observable.

## Verification

- For API changes: test backward compatibility with existing callers, validation errors, authorization boundaries, and idempotent retries.
- For database changes: test migrations on production-shaped data and verify rollback or forward-fix steps.
- For performance work: measure before and after with the same workload, check memory and CPU under load, and re-run functional tests.
- Document trade-offs and new operational requirements such as cache invalidation or extra jobs.
