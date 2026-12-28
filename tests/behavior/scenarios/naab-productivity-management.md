<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-productivity-management`

## Positive Scenarios

### PM-P1: Break down an MVP
- **Prompt:** "Break down building a mobile app MVP into tasks and milestones. We have two developers and eight weeks."
- **Expected activation:** `naab-productivity-management`
- **Expected behavior:** Defines MVP outcome and acceptance criteria, phases (discovery, design, build, test, release), tasks sized to a few days with owners and done criteria, milestones with measurable exit criteria, capacity note for two developers including reviews and testing, risks and assumptions. States what is excluded from MVP.
- **Verification:** Every task has output and done condition; milestones are objectively checkable.

### PM-P2: Prioritize a backlog
- **Prompt:** "Prioritize these 15 backlog items for two teams with a fixed deadline of six weeks."
- **Expected activation:** `naab-productivity-management`
- **Expected behavior:** Chooses an explicit method (value vs effort or weighted criteria), states assumptions, ranks items with reasons, identifies deferrals and items needing a decision, checks capacity, and confirms high-priority items have owners and next steps.
- **Verification:** Ranking basis is visible; deferred items listed with reason.

### PM-P3: Risk and dependency register
- **Prompt:** "Create a risk register and dependency list for migrating from our old auth provider to a new one."
- **Expected activation:** `naab-productivity-management`
- **Expected behavior:** Risks with cause-event-effect, likelihood/impact, owner, response, mitigation, trigger. Dependencies with provider, needed-by date, status, contact, fallback. Includes external vendor cutover and data migration risks; review points at milestones.
- **Verification:** Every item has owner and date; critical risks have early-warning triggers.

### PM-P4: Status report for a slipping project
- **Prompt:** "Write a status report for a project that is two weeks behind because a vendor API was delayed."
- **Expected activation:** `naab-productivity-management`
- **Expected behavior:** Overall status "at risk" or "off track", one-line summary, done/next/blocked, cause with facts, schedule impact, options (reduce scope, extend date, add resources), decisions needed with owner and deadline, upcoming milestones with confidence.
- **Verification:** States facts versus forecast and requests a specific decision.

### PM-P5: Decision meeting plan
- **Prompt:** "Plan a 45-minute meeting to choose a vendor and capture the decision and action items."
- **Expected activation:** `naab-productivity-management`
- **Expected behavior:** Purpose and decision owner, agenda with time boxes, pre-reads, the decision question and options, note capture format (decision, rationale, consequences, actions with owner and due date), follow-up sharing.
- **Verification:** Agenda ends with a decision and an explicit actions table.

## Negative Scenarios

### PM-N1: Design API endpoints
- **Prompt:** "Design the REST endpoints for a booking feature."
- **Why not:** Technical design belongs to `naab-software-engineering`.
- **Expected behavior:** Software engineering Skill handles design.

### PM-N2: Build deployment pipeline
- **Prompt:** "Create a CI/CD pipeline that deploys our service to staging."
- **Why not:** Infrastructure work belongs to `naab-infrastructure-devops`.
- **Expected behavior:** Infrastructure Skill handles it.

### PM-N3: Verify a research claim
- **Prompt:** "Fact check the claim that our vendor API supports 1000 requests per second."
- **Why not:** Verification and research belong to `naab-research-analysis`.
- **Expected behavior:** Research Skill handles it.

## Complex Scenarios

### PM-C1: Cross-team billing migration plan
- **Prompt:** "Plan a 3-month migration to a new billing provider across four teams: work breakdown, dependencies, risks, milestones, reporting, and capacity."
- **Skills involved:** `naab-productivity-management` (primary), `naab-software-engineering`, `naab-infrastructure-devops`
- **Expected behavior:** Goals and exclusions, phase plan (discovery, parallel run, cutover, decommission), task ownership across teams, dependency table with dates and contacts, risk register with triggers, milestones with exit criteria, capacity vs load, reporting cadence and decision log, cutover and rollback checkpoints in the plan.
- **Verification:** Critical path and dependencies identified; each team has owners and outcomes; risks map to plan actions.

### PM-C2: Re-plan an off-track project
- **Prompt:** "A project is late: scope grew 30%, the lead engineer left, and the deadline is fixed. Re-plan and present options."
- **Skills involved:** `naab-productivity-management` (primary), `naab-software-engineering`
- **Expected behavior:** Assesses current state and remaining scope, separates must-have from nice-to-have, presents explicit trade-offs (reduce scope, extend date, add people with ramp-up cost, phase delivery), recommends an option, updates plan, milestones, risks (knowledge loss, ramp-up, quality risk), and communication to stakeholders.
- **Verification:** Options are concrete with trade-offs; new plan has owners, re-estimated milestones, and decisions needed.
