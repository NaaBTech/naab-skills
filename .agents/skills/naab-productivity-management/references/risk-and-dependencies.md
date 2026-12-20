# Risk and Dependencies Reference

Read this for risk registers, dependency tracking, and escalation in cross-team delivery.

## Risk Register

### Fields

| Field | Meaning |
|---|---|
| ID | Short unique reference |
| Risk | What could happen and cause impact (cause -> event -> effect) |
| Likelihood | High, medium, low |
| Impact | High, medium, low on schedule, scope, quality, or cost |
| Score | Combined priority (for example 1–3 × 1–3 = 1–9, or a simple High/Medium/Low matrix) |
| Owner | One person responsible for the response |
| Response | Avoid, reduce, transfer, or accept |
| Mitigation | Concrete actions and dates |
| Status | Open, monitoring, closed |
| Review date | When to check again |

### Writing good risks

- Use cause, event, effect: "Because the vendor API has no sandbox, integration testing may slip by a week, delaying launch."
- Avoid vague worries ("the project is risky").
- Assign one owner, not a team.
- Keep the register short. Focus on the top risks; close stale ones.

### Risk response types

- **Avoid:** change the plan to remove the risk (for example drop a dependency).
- **Reduce:** take action to lower likelihood or impact (prototype, buffer, extra review).
- **Transfer:** move the risk to another party or contract (requires the owner's agreement).
- **Accept:** proceed knowingly with a named owner and a trigger for action.

### Early-warning triggers

For each major risk, define a signal that shows it is becoming real (for example "staging deploy takes over 30 minutes twice in a row"). When the trigger fires, act on the mitigation instead of waiting.

## Dependency Tracking

### Types

- **Internal:** another team, component, or person must deliver something.
- **External:** vendor, third party, approval, or legal review.
- **Technical:** a library, API, or data source must be ready.
- **Decision:** an approval or choice is needed before work can start.

### Tracking format

```markdown
| ID | Need | Provider | Needed by | Status | Contact | Fallback / impact | Next check |
|---|---|---|---|---|---|---|---|
```

Rules:

- Every dependency has a provider contact and a needed-by date.
- Confirm the date with the provider; do not assume it.
- Check status at each milestone and before it becomes urgent.
- Record what happens if the dependency is late (fallback or scope change).

### Removing or reducing dependency risk

- Schedule work that uses the dependency early so problems surface soon.
- Create stand-ins or contracts so work can progress independently.
- Split delivery into small increments with confirmed interfaces.
- Have a fallback plan for critical external dependencies.

## Blocker and Escalation Process

When something blocks progress:

1. State the blocker, impact, owner, and date first seen.
2. Identify what is needed to unblock and from whom.
3. Try direct resolution with the responsible contact.
4. If unresolved past its needed date, escalate to the next level with:
   - the blocker and business impact,
   - actions already taken,
   - options with trade-offs,
   - the decision or action needed by a date.
5. Record the escalation and outcome.

Escalate early enough that the issue can still be fixed. Do not wait until the deadline passes.

## Risk Review Cadence

- Review top risks and open dependencies at each milestone and before release.
- Update likelihood, impact, and status based on new evidence.
- Close risks that are no longer relevant and add new ones as they appear.
- Report changes in top risks in status updates.

## Verification Checklist

- [ ] Top risks have cause-event-effect statements and owners
- [ ] Each risk has a response and mitigation action
- [ ] Critical risks have early-warning triggers
- [ ] Dependencies have provider contact, confirmed needed-by date, fallback/impact, and status
- [ ] No circular dependencies exist
- [ ] Blocker escalation path is clear and used early
- [ ] Register reviewed and cleaned at the latest milestone
