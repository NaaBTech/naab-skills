# Architecture and Design Reference

Read this when designing a new system or component, reviewing an architecture, or recording a technical decision.

## Design Procedure

1. **Requirements.** List functional needs, quality attributes (performance, reliability, security, cost, maintainability), scale, constraints, and non-goals.
2. **Context.** Show existing systems, users, integrations, and data sources the new design must fit.
3. **Boundaries.** Identify components by responsibility and data ownership. Keep interfaces small.
4. **Data model.** Define entities, keys, relationships, and ownership. Decide where the source of truth lives.
5. **Communication.** Choose synchronous calls, asynchronous events or queues, or batch. Decide request and response contracts.
6. **Quality attributes.** Address each important attribute with a concrete mechanism (caching, replication, retries, isolation, rate limits, monitoring).
7. **Failure modes.** For each dependency and step, define timeout, retry, fallback, and recovery behavior.
8. **Operations.** Define deployment, configuration, migrations, observability, backups, and rollback.
9. **Trade-offs.** Record alternatives and why they were rejected.
10. **Decisions.** Create a short ADR for significant choices.

## Common Architecture Styles

| Style | Good for | Watch for |
|---|---|---|
| Modular monolith | Small to medium systems, startup speed | Enforce module boundaries, avoid shared mutable state |
| Microservices | Independent scaling and ownership, large teams | Distributed complexity, network failures, operational cost |
| Event-driven | Decoupled, bursty, or multi-consumer workflows | Duplicate delivery, ordering, observability, retries |
| Serverless | Infrequent or variable loads, glue tasks | Cold starts, vendor limits, local testing, cost at steady load |
| Batch pipeline | Scheduled bulk processing | Latency, reprocessing, partial failures |
| Layered or hexagonal | Clear separation of business logic and I/O | Over-abstraction and boilerplate |

Choose the simplest style that meets the requirements. Do not split services before a clear boundary, separate data ownership, and operational readiness exist.

## Quality Attribute Tactics

- **Performance:** avoid unnecessary work, batch and cache, index data, paginate, compress, choose efficient data structures.
- **Scalability:** stateless services, horizontal scaling, partitioned data, asynchronous work for spikes.
- **Reliability:** timeouts, retries with backoff and jitter, idempotency, health checks, graceful degradation, redundancy.
- **Consistency:** transactions for related writes, outbox or event pattern for cross-service updates, idempotency keys for retried operations.
- **Security:** authentication and authorization at boundaries, least privilege, input validation, encryption, audit logs.
- **Maintainability:** small modules, clear interfaces, conventions, automated checks.
- **Operability:** structured logs, metrics, traces, feature flags, deployment automation, runbooks.

## Data Ownership Rules

- Each piece of data has one owning component that enforces its rules.
- Other components access it through an API, events, or a read model, not by writing to the same tables.
- Caches are derived data with explicit invalidation and a clear source of truth.
- Cross-service workflows use idempotent steps and a recovery path instead of distributed transactions where possible.

## API and Contract Decisions

- Prefer simple request/response for short operations and events for fan-out or long work.
- Make contracts explicit and versioned. Add fields compatibly; do not silently change meanings.
- Validate inputs at the boundary and return consistent error shapes.
- Design for retries: idempotent writes or idempotency keys.

## Scaling Decisions

- Vertical scaling is simpler; use it until cost or limits require horizontal scaling.
- Keep services stateless where possible and move state to databases or caches.
- Read replicas and caching help reads; partitioning or sharding helps writes and large data. Both add consistency and operational complexity.
- Measure before scaling. Identify the real bottleneck first.

## Recording a Decision (ADR)

```markdown
# ADR-001: <short decision title>

- Status: proposed | accepted | superseded
- Date: YYYY-MM-DD

## Context
Problem, constraints, forces.

## Options
1. Option A — summary, pros, cons
2. Option B — summary, pros, cons

## Decision
Chosen option and main reasons.

## Consequences
Positive, negative, follow-up work, risks.
```

## Design Review Questions

- What are the boundaries and who owns each data set?
- What happens when each dependency is slow or down?
- How does a retry or duplicate request behave?
- How is the system deployed, observed, backed up, and rolled back?
- What is the expected load, and how does the design scale?
- What is the simplest option that meets the requirements?

## Distributed Systems Decision Tree

Use the simplest coordination pattern that satisfies consistency and failure constraints:

- **Single database, same service:** use a local ACID transaction.
- **One service writes DB + emits event:** use the **transactional outbox** pattern (persist state and event atomically, publish asynchronously, consumers deduplicate by event ID).
- **Multi-service workflow that can fail midway:** use a **saga** (choreographed for 2–3 simple steps, orchestrated when branching/compensation gets complex) with explicit idempotent compensating actions.
- **Unreliable remote dependency:** apply bounded timeouts, **circuit breakers** (open on sustained failure, half-open probe), and **bulkheads** (separate pools/queues so one slow dependency cannot exhaust the whole service).
- **Concurrent duplicate calls:** enforce idempotency keys persisted with a unique constraint and return the stored outcome on replay.

## Cohesion, Coupling, and Technical Debt

- Favor high cohesion (change-together logic in one module) and low coupling (narrow interfaces, no hidden shared globals).
- Record deliberate technical debt in the issue tracker or ADR with: impact, interest cost (what slows down every sprint), risk, and trigger for paying it down.
- Do not bundle speculative rewrites into feature changes; pay down debt incrementally on the path you already need to modify.

## Verification

- Prototype or benchmark the riskiest seam, integration, or performance assumption before full build.
- Walk through failure modes (dependency timeout, outage, duplicate message) and confirm each has an explicit handling path.
- Confirm ADRs for major decisions are reviewed and accepted by the relevant owners.
