# Planning and Decomposition Reference

Read this for work breakdown, estimation, milestones, and roadmap structure.

## Work Breakdown Structure

### Steps

1. **State the outcome.** A clear goal with acceptance criteria and a deadline if known.
2. **Identify deliverables.** The concrete outputs that show the goal is reached.
3. **Break down by phase or component.** For example: discovery, design, build, test, rollout. Or by system component for technical work.
4. **Break into tasks.** A task is small enough to finish in roughly one to three days, has one owner, and has a verifiable completion.
5. **Add supporting tasks.** Include reviews, testing, documentation, migration, training, and communication, not only building.
6. **Check completeness.** Walk the plan from start to finish and look for missing hand-offs or prerequisites.
7. **Add owners, estimates, dependencies, and done criteria.**

### Task format

```markdown
- [ ] Task name (owner)
  - Output: what exists when done
  - Done when: verifiable check
  - Estimate: range or size
  - Depends on: task IDs or external items
```

### Good task qualities

- Starts with a verb and has a clear result.
- Small enough to complete and track.
- Independently verifiable.
- Not a vague area of work ("improve performance") without a target.

## Estimation

- Give ranges (optimistic, likely, pessimistic) with assumptions.
- Include integration, testing, review, and rollout time, not only implementation.
- For unknown technical work, add a short timeboxed investigation (spike) and re-estimate after it.
- Use historical speed or team capacity when available. Do not assume full-time availability if meetings and support work take time.
- Track actual versus estimated at milestones and adjust future estimates.

## Milestones

A milestone is a checkpoint with objective evidence. Good examples:

- "API contract reviewed and signed by client and server owners."
- "Staging passes acceptance tests for checkout."
- "Migration dry run completes with zero data loss on a production copy."

Weak milestones are calendar dates without exit criteria. Each milestone should show what is complete, what is next, and whether it is on track.

## Roadmaps

For multi-phase work:

- Organize by outcome or phase with approximate timing, not a list of every task.
- Show dependencies between phases and external commitments.
- Mark confidence: committed, planned, or exploratory.
- Keep detailed tasks in the plan; keep the roadmap at outcome level.

```markdown
| Phase | Outcome | Target | Dependencies | Status |
|---|---|---|---|---|
| 1 | ... | ... | ... | ... |
```

## Critical Path

- Build the dependency graph of tasks.
- Find the longest chain to completion; this is the critical path.
- Shorten or add buffer for high-risk items on the critical path first.
- Tasks outside the critical path have slack; do not over-optimize them at the cost of the critical path.

## Capacity Planning

- List people or roles, available time, and other commitments.
- Compare required effort per period with available capacity.
- Include review, support, and coordination overhead.
- If demand exceeds capacity, make the trade-off explicit: reduce scope, extend time, add capacity, or accept lower quality. Present options to the owner.

## Plan Review Questions

- Is the goal measurable and are boundaries clear?
- Does every task have an owner, output, and done criterion?
- Are reviews, tests, rollout, and communication included?
- Are the riskiest and unknown items scheduled early?
- Is the critical path realistic with buffer?
- Are assumptions and exclusions stated?
