# Analysis Methods Reference

Read this for comparative evaluation, feasibility analysis, root cause analysis, and decision support.

## Comparative Analysis

### 1. Define criteria

Work with the requester to list requirements and separate must-have from nice-to-have. Include non-functional factors: cost, effort, operations, security, lock-in, support, and team skills.

Assign weights if criteria differ in importance. State the numeric scale (for example 1–5) and how qualitative weights (such as low/medium/high) map to numbers. Evaluate must-have criteria as pass/fail gates so a high nice-to-have score cannot offset a failed must-have.

### 2. Select options

Use a small set: two to four realistic candidates. Include the current option (do nothing or keep existing) when relevant. Exclude options that fail a must-have and record why.

### 3. Gather evidence per option

Use current official documentation, release notes, pricing pages, and small tests where possible. Mark missing data clearly; do not score a missing criterion as if it were average.

### 4. Compare

A simple weighted table works:

| Criterion | Weight | Option A | Option B | Notes |
|---|---|---|---|---|
| Criterion 1 | high | score | score | evidence or gap |

Check sensitivity: if the winner changes when a weight changes slightly, the decision is sensitive to that criterion. Say so.

### 5. Recommend

Name the recommendation, the main reasons, the conditions under which the choice should change, and the fallback.

## Feasibility Analysis

Assess four dimensions:

- **Technical:** can it be built with available technology, data, and skills? What are the unknowns and prototypes needed?
- **Operational:** who runs it, monitors it, and fixes it? What new processes are needed?
- **Economic:** one-time cost, ongoing cost, and effort compared with expected benefit.
- **Schedule and risk:** realistic timeline and the main risks.

Rate each dimension with evidence and state the overall verdict: feasible, feasible with conditions, or not feasible now. List what would change the verdict.

## Root Cause Analysis

### Methods

- **Five whys:** ask "why" repeatedly from the symptom to a systemic cause. Check each step with evidence.
- **Fault tree:** start from the failure and list contributing conditions and events.
- **Differential analysis:** compare a working and failing case or environment to isolate the variable.
- **Timeline analysis:** place changes (deploys, config, data, load) against the onset.
- **Change correlation:** check what changed near the failure time, then prove or reject each candidate.

### Procedure

1. State the problem with measurements and scope.
2. Gather evidence: logs, traces, metrics, reproductions, configuration.
3. List plausible causes and check each against evidence. Reject causes that do not fit.
4. Find a cause that explains all observed facts, including timing and scope.
5. Confirm by prediction: change or remove the cause in a safe test and see if the symptom disappears.
6. Record cause, contributing factors, and prevention actions.

Beware of stopping at the first plausible cause without confirmation.

## Effort and Cost Estimation

- Break work into items. Estimate ranges (optimistic, likely, pessimistic) instead of single numbers.
- Include testing, documentation, rollout, migration, and training, not only coding.
- State assumptions and unknowns. Use a small spike to reduce the largest uncertainty.
- For cost, include ongoing operational costs and exit or migration cost.

## Handling Uncertainty

- Distinguish known facts, estimates, and assumptions.
- Report confidence: high, medium, low.
- Use ranges for uncertain quantities.
- Identify which unknown could change the decision. Recommend gathering that information first if the decision is reversible and time allows.

## Common Analysis Mistakes

- Choosing criteria to fit a preferred option.
- Comparing prices or features from different dates or editions.
- Ignoring operational cost and team learning time.
- Treating a proof of concept as proof of production readiness.
- Root cause analysis without confirming the cause.
- Missing options such as keeping the current system or a simpler alternative.

## Systematic Research Protocol

Use this structured workflow for high-stakes or disputed questions so conclusions can be audited and reproduced:

1. **Pre-register the question:** scope, target population/version, timeframe, and decision criteria before searching.
2. **Define search strategy:** source classes, exact terms, and date cutoffs (actively include disconfirming terms such as "limitations", "issues", or "criticism").
3. **Set inclusion/exclusion criteria:** document why sources are kept or discarded (version mismatch, missing method, bias).
4. **Screen and extract consistently:** capture the same fields for every source (date, version, claim, direct evidence, quality grade).
5. **Synthesize with conflict log:** summarize consensus, disagreements, and missing evidence transparently without cherry-picking.

## Verification

- Confirm must-have requirements were checked as pass/fail gates before weighted scoring.
- Recompute weighted totals and cost estimates with a tool to avoid arithmetic errors.
- Confirm sensitivity check identifies whether small weight changes flip the recommendation.
- Confirm root-cause conclusions are backed by evidence rather than the first plausible hypothesis.
