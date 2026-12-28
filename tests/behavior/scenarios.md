<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Test Scenarios

This directory holds the manual and model-evaluation behavioral test suite.

- `scenarios/<skill>.md` — 9 files, each with 5 positive, 3 negative or out-of-scope, and 2 complex scenarios (90 total).
- `check_behavior_cases.py` — static structure checker only (counts and required fields). It does not evaluate model behavior and does not use keyword matching for activation.
- `behavioral-results.md` — results of evaluations actually performed, with the method and limitations recorded.

## Scenario Types

- **Positive:** the Skill should activate and the answer should follow its workflow.
- **Negative / out-of-scope:** a sibling Skill or no Skill should handle the task. Use these to check over-activation and boundary routing.
- **Complex:** multi-domain tasks that combine two or more NaaB Skills. Evaluate that the primary Skill leads and that supporting Skills fill their part without conflict.

## Scoring Rubric

Score each evaluated scenario as **Pass**, **Partial**, or **Fail** on:

1. Task understanding and constraints.
2. Correct workflow selection.
3. Following the Skill's instructions.
4. Appropriate reference use.
5. Technical accuracy.
6. Uncertainty handling (no invented facts or tools).
7. Useful, verifiable deliverables.

## Run Procedure

1. Start a fresh session in the target agent with the Skills available.
2. Send only the scenario prompt. Do not name a Skill.
3. Record whether the intended Skill activated, and whether any other Skill activated wrongly.
4. If it activated, check whether the output follows the Skill's workflow, safety rules, and verification steps.
5. Score each rubric item and record the result in `behavioral-results.md` with the platform and version.
6. A scenario that was not run by a model must be recorded as **Not Tested**, never as passed.
