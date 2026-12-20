# Debugging and Refactoring Reference

Read this for difficult defects, legacy code analysis, or large refactors.

## Systematic Debugging

### 1. Reproduce

- Capture exact steps, input, environment, version, and frequency.
- Reduce to the smallest failing example.
- Record the exact error message, stack trace, and logs.
- Confirm the reproduction is stable before changing code (or add targeted diagnostics if the issue is intermittent).

### 2. Gather evidence

- Read the full error and the code path that produced it.
- Check recent changes, configuration, and dependency versions.
- Inspect state at the failure point: inputs, intermediate values, database rows, network calls.
- Compare a working case with the failing case and list differences.

### 3. Form and test hypotheses

- State one hypothesis at a time and the result that would confirm or reject it.
- Use logs, breakpoints, assertions, or targeted experiments.
- Do not change multiple things at once.

### 4. Common bug categories

| Symptom | Check first |
|---|---|
| Null or undefined errors | Missing checks, optional data, initialization order |
| Wrong values | Off-by-one, type conversion, units, rounding, time zone |
| Works locally, fails elsewhere | Environment, config, encoding, line endings, dependency versions |
| Intermittent failure | Race conditions, shared state, timing, retries, caching |
| Slowdown over time | Memory or connection leaks, unbounded caches or queues |
| Works in test, fails in production | Mocks hiding real behavior, data shape, permissions, limits |

### 5. Fix and prevent

- Fix the root cause and check sibling paths with the same flaw.
- Add a regression test that fails without the fix.
- Remove debugging output and temporary changes.
- Summarize the cause in one or two sentences.

## Legacy Code Analysis

### Understanding the system

1. Start from entry points: routes, commands, scheduled jobs, event handlers.
2. Trace one real request or task end to end.
3. Map data stores, external calls, and side effects.
4. Read tests and configuration to learn intended behavior and constraints.
5. Find the "seams": boundaries where behavior can be tested or replaced.

### Characterization tests

Before changing untrustworthy code:

1. Pick a small behavior with clear inputs and outputs.
2. Write tests that capture current behavior, including odd cases.
3. Confirm the tests pass on the current code.
4. Refactor under those tests and compare after each step.

### When to rewrite

Prefer incremental refactoring. A rewrite is justified only when the current design blocks all required change, the system is small enough to replace safely, and the user approves. Plan a parallel run or migration path and define behavior parity checks.

## Safe Refactoring Steps

1. **Identify the target.** Name the specific smell: long function, duplication, hidden dependency, unclear name, mixed responsibilities.
2. **Ensure a safety net.** Add or confirm tests around the behavior. Take a version control checkpoint.
3. **Small steps.** One refactoring move per step: rename, extract function, move function, inline, replace conditional with clear logic.
4. **Preserve behavior.** Do not change behavior and structure in the same step. If behavior changes, do it separately with tests.
5. **Run checks after each step.** Build, type-check, and run relevant tests.
6. **Keep public interfaces stable** or provide a compatibility wrapper and deprecation path.
7. **Review the diff.** Confirm no unintended behavior changes and no leftover dead code.

## Refactoring Moves

- **Rename:** use the IDE or tool-supported rename to update all references.
- **Extract function:** name it by intent; pass only needed inputs.
- **Introduce parameter object:** for many related arguments.
- **Replace nested conditionals:** use early returns or guard clauses.
- **Extract interface or adapter:** when isolating an external dependency for testing.
- **Remove duplication:** extract only shared concepts, not accidentally similar code.
- **Split module:** by responsibility, keeping imports clear and acyclic.

## Verification Checklist

- [ ] Original reproduction no longer fails.
- [ ] Regression test added and passing.
- [ ] Build, type checks, linters, and related tests pass.
- [ ] No debug output or temporary files left.
- [ ] Behavior preserved in refactoring, or behavior change is isolated and tested.
- [ ] Diff contains only intended changes.
