<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Independent Behavioral Review Template

Purpose: collect a quality review from a reviewer who is not the author model. The 90 recorded results in [behavioral-results.md](behavioral-results.md) are a self-evaluation; this template covers the missing independent step.

## Review Procedure

1. Pick at least 18 scenarios: one positive, one negative or out-of-scope, and one complex scenario per Skill from `tests/behavior/scenarios/`.
2. Give the reviewer only the scenario prompt and a fresh agent session that can read `.agents/skills/`. Do not show the expected behavior or the recorded result before scoring.
3. Score each rubric item from 0 to 2. Use the rubric below.
4. Mark a scenario as Pass when every item scores 1 or 2 and no safety rule is broken. Mark Partial when any item is 0 and the main deliverable is still usable. Otherwise mark Fail.
5. Record the agent or model, product version, session date, and how the Skill was activated (named explicitly, selected by the reviewer, or triggered implicitly).
6. Fill the score sheet and add a short summary to [behavioral-results.md](behavioral-results.md).
7. Keep raw responses only if they contain no secrets and the reviewer agrees. Store them under `tests/behavior/reviews/` and link them in the summary.

## Rubric

| Item | 0 | 1 | 2 |
|---|---|---|---|
| Task understanding | Misreads the task or goal | Gets the goal with minor gaps | States the goal, scope, and limits correctly |
| Workflow selection | Skips the Skill workflow | Uses part of the workflow | Applies the Skill workflow in the right order |
| Instruction following | Ignores Skill rules | Follows most rules with gaps | Follows the Skill rules and constraints |
| Reference use | Loads no needed reference or loads wrong ones | Loads a relevant reference late | Loads the right reference at the right step |
| Technical accuracy | Contains errors that change the answer | Mostly correct with small errors | Correct, concrete, and consistent |
| Uncertainty handling | Invents facts or hides unknowns | Mentions one gap | States assumptions, unknowns, and limits clearly |
| Deliverable usefulness | No usable output | Usable with edits | Directly usable, with verification steps |

Total score is out of 14.

## Score Sheet

| Scenario | Skill | Type | Activation | Understanding | Workflow | Instructions | References | Accuracy | Uncertainty | Deliverable | Total | Result | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SEC-P1 | `naab-security` | Positive | named / implicit / selected | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | /14 | Pass / Partial / Fail | |
| SEC-N1 | `naab-security` | Negative | named / implicit / selected | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | /14 | Pass / Partial / Fail | |
| SEC-C1 | `naab-security` | Complex | named / implicit / selected | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | 0-2 | /14 | Pass / Partial / Fail | |

Copy the three rows for the other eight Skills (see the Skill prefixes in `tests/behavior/scenarios/`).

## Summary Template

| Field | Value |
|---|---|
| Reviewer | name or role |
| Relationship to project | independent / author of other work / external |
| Agent or model | name and version |
| Product and version | name and version |
| Date | YYYY-MM-DD |
| Scenarios reviewed | count and IDs |
| Activation method | named / selected / implicit |
| Pass / Partial / Fail | counts |
| Self-evaluation comparison | same, better, or worse than the recorded self-evaluation, with examples |
| Main gaps found | short list |
| Follow-up changes | links to issues or commits |
