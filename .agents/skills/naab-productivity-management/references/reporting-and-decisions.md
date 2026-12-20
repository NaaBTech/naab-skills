# Reporting and Decisions Reference

Read this for status reports, decision logs, and action item tracking.

## Status Report

### Template

```markdown
# Status: <Project> — <period or date>

**Overall:** On track | At risk | Off track | Blocked
**One-line summary:** ...

## Done this period
- Outcome and evidence

## Planned next period
- Outcome and owner

## Blockers and issues
- Issue, impact, owner, action needed, date

## Risks and changes
- New or changed risks, schedule or scope changes with reason

## Decisions needed
- Decision, options, owner needed from, deadline

## Upcoming milestones
- Milestone, date, status, confidence
```

### Rules

- Use the same structure every period so changes are easy to see.
- Report outcomes, not a list of activity. "Checkout API merged and tested" is better than "worked on API".
- Compare against the plan: ahead, on track, or behind, with the reason.
- Raise schedule, scope, and risk changes immediately, not only at reporting time.
- Be honest about misses. Hidden delays get worse.
- Keep it short. Link to details instead of pasting everything.

### Overall status definitions

- **On track:** expected to meet milestones with current plan.
- **At risk:** may miss if a risk or issue is not resolved; mitigation exists.
- **Off track:** expected to miss without intervention.
- **Blocked:** no progress possible until an external or upstream dependency, decision, or issue is resolved.

## Decision Log

### Format

```markdown
### DEC-001: <Decision title>
- Date: YYYY-MM-DD
- Status: proposed | decided | reversed | superseded
- Owner: <who decides>
- Context: the problem or question
- Options:
  1. ... pros and cons
  2. ... pros and cons
- Decision: chosen option
- Reasons: why
- Consequences: impacts, follow-up actions
- Linked items: tasks, documents
```

### Rules

- Record significant decisions when they are made, not reconstructed later.
- Name the actual decision owner. Clearly separate a recommendation from a decision.
- Record rejected options briefly so future readers know they were considered.
- Mark reversals and supersessions with a link to the new decision instead of deleting history.

## Action Item Tracking

Each action item has:

- Description starting with a verb.
- One owner (a person).
- Due date.
- Source (meeting, incident, decision).
- Status: open, in progress, done, cancelled.

Rules:

- Review open items at each meeting or reporting period.
- Close completed items with evidence.
- Update due dates explicitly with the owner; do not silently extend.
- Keep one list, not separate lists per meeting.
- Report overdue items and let the owner explain or re-plan.

## Meetings That Produce Decisions

Before: share an agenda with the desired outcome and pre-reads. Invite only needed decision makers and contributors.

During:

- State the purpose and time limit.
- Confirm decisions with the decision owner, not the loudest voice.
- Capture action items with owner and date as you go.
- Park off-topic issues in a separate list.

After:

- Send notes within a day: decisions, actions, open questions.
- Add decisions to the decision log and actions to the action list.

For facilitation guidance and meeting formats, see `delivery-and-meetings.md` (read directly from the parent Skill's References). Notes format:

```markdown
# <Meeting>: <topic> — YYYY-MM-DD
Attendees:
Purpose:

## Discussion summary
- ...

## Decisions
- ...

## Action items
- [ ] Action — owner — due date

## Open questions
- ...

## Next steps
- ...
```

## Stakeholder Communication

- Match detail to the audience: executives need status, risks, and decisions; the team needs task-level blockers.
- Share bad news early with options, not just problems.
- State what you need from the reader: a decision, an approval, or information only.
- Use consistent formats and terms so progress is easy to compare.

## Verification Checklist

- [ ] Status claims match the task list and counts
- [ ] Facts are clearly separated from forecasts and estimates
- [ ] No credentials, private data, or confidential details appear in shared reports
- [ ] Every action item has an owner and due date
- [ ] Decisions record the owner, options, and consequences
- [ ] Open decisions needed from stakeholders are listed with deadlines
- [ ] Schedule, scope, and risk changes are reported with reasons
