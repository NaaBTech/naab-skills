# Reporting Templates Reference

Read this when producing a formal research, comparison, feasibility, or root cause report.

## General Rules

- Put the answer or recommendation first.
- Keep facts, analysis, assumptions, and recommendations separate.
- Cite the source for each important claim; include the date checked for time-sensitive facts.
- State confidence and limitations.
- Keep the length proportional to the decision. A quick question needs a short answer.

## Language for Findings and Uncertainty

| Confidence | Use when |
|---|---|
| High | Multiple strong consistent sources or direct measurement |
| Medium | One credible source or partial evidence |
| Low | Indirect, preliminary, or disputed evidence |

Useful phrases:

- "Official documentation for version X states..."
- "This is based on documentation; I did not run it."
- "Sources disagree: A states... (date), while B states... (date)."
- "Not verified: no current source was available."
- "Assumption: ... If this is wrong, the recommendation changes to..."

Avoid presenting estimates as facts or hiding gaps.

## Research Answer Template

```markdown
# <Question>

## Answer
<Direct answer in 2–5 sentences. Include confidence.>

## Evidence
1. <Claim> — <source, date, key quote or summary>
2. ...

## Analysis
<How the evidence leads to the answer. Note alternatives considered.>

## Assumptions and Limitations
- ...

## Next Steps
- ...
```

## Comparison Report Template

```markdown
# <Topic> Comparison

## Recommendation
<Chosen option and main reasons. Confidence level.>

## Criteria and Weights
| Criterion | Weight | Why it matters |
|---|---|---|

## Comparison
| Criterion | Weight | Option A | Option B | Option C |
|---|---|---|---|---|

## Key Trade-offs
- ...

## Evidence and Sources
- <Source, version or date, what it supports>

## Missing Data and Conditions
- ...

## When to Reconsider
- ...
```

## Fact-Check Template

```markdown
# Fact Check: <claim>

| Part of claim | Verdict | Evidence | Source and date |
|---|---|---|---|

## Notes
<Context, nuance, or corrections.>
```

Verdicts: supported, partly supported, misleading, unsupported, contradicted, unverifiable (cannot verify).

## Feasibility Report Template

```markdown
# Feasibility: <proposal>

## Verdict
Feasible | Feasible with conditions | Not feasible now — <one line reason>

## Scope and Requirements

## Findings
- Technical:
- Operational:
- Economic (cost and effort):
- Schedule and risk:

## Conditions and Next Steps

## Assumptions and Limitations
```

## Root Cause Report Template

```markdown
# Root Cause Analysis: <incident or problem>

## Summary
<Confirmed / Probable / Inconclusive cause in 1–3 sentences.>

## Impact and Timeline
- Started:
- Detected:
- Resolved or mitigated:

## Evidence
- ...

## Causes Examined
| Hypothesis | Evidence | Result |
|---|---|---|

## Confirmed Cause and Contributing Factors

## Corrective and Preventive Actions
| Action | Owner | Verification |
|---|---|---|
```

## Synthesis Report Template

```markdown
# <Topic> Synthesis

## Summary

## Findings by Theme
### Theme 1
<Findings with sources.>

## Disagreements Between Sources
<Conflict, sources, and which is more credible and why.>

## Gaps and Open Questions

## Sources
- <Title, publisher, version or date, accessed date>
```

## Final Quality Check

- Every key claim has a source or is labeled as inference, assumption, or unverified.
- Dates and versions are included for time-sensitive facts.
- The recommendation follows from the criteria and evidence shown.
- Limitations and uncertainty are visible.
- No fabricated sources, numbers, or quotes.
- Calculations and weighted totals were recomputed with a tool.
- Claims resting on memory without current verification are explicitly labeled.
- Secrets and personal data are redacted from quoted evidence and outputs.
