# Document Types and Templates Reference

Read this when starting a new document and you need a proven structure.

## README Template

```markdown
# Project Name

One-sentence description of what it does and who it is for. Applies to `<version>`.

## Features
- ...

## Requirements
- ...

## Installation
1. Step with exact commands
2. ...

## Quick Start
Minimal working example with expected output.

## Configuration
| Option | Default | Description |
|---|---|---|

## Usage
Common tasks with examples.

## Troubleshooting
Common problems and fixes, or link to a guide.

## Contributing / Security / License
Short links or notes.
```

Keep the README short. Link to deeper documents.

## Installation Guide Template

```markdown
# Installation

**Applies to:** `<version>`

## Prerequisites
- Supported OS and versions
- Required tools and permissions

## Steps
1. Exact command or action
   - Expected result: ...

## Verify the Installation
Command and expected output.

## Configuration
Required and optional settings, with safe example values.

## Upgrade
Steps to upgrade an existing install and preserve data.

## Troubleshooting
Common failures and fixes.
```

## How-To Guide Template

```markdown
# How to <task>

**Goal:** one line.
**Audience and prerequisites:** ...
**Time needed:** ...

## Steps
1. ...
2. ...

## Verify
How the reader knows it worked.

## Rollback or Undo
If relevant.

## Related
Links to next steps or reference.
```

## Architecture Decision Record Template

```markdown
# ADR-NNN: <Decision title>

- Status: proposed | accepted | superseded by ADR-NNN
- Date: YYYY-MM-DD
- Owner: <name or team>

## Context
Problem, constraints, and forces.

## Options Considered
1. Option A — pros, cons
2. Option B — pros, cons

## Decision
What was decided and the main reasons.

## Consequences
- Positive:
- Negative:
- Follow-up work:

## References
- ...
```

## Changelog Entry Template

```markdown
## [X.Y.Z] - YYYY-MM-DD

### Added
- New capability.

### Changed
- Behavior change users should know.

### Deprecated
- Feature scheduled for removal, with the planned removal version or date.

### Fixed
- Defect fixed.

### Removed
- Removed capability.

### Security
- Security fix or advisory reference.
```

Group changes by type, write for users, and link to issues or pull requests where the project does that.

## Release Notes Template

```markdown
# Release X.Y.Z

## Highlights
- Main user-visible changes.

## Upgrade Notes
- Required actions and breaking changes.

## Other Changes
- Short list or link to changelog.

## Known Issues
- Issue and workaround.
```

## Knowledge Base Article Template

```markdown
# <Title>

**Who this is for:** ...
**Last reviewed:** YYYY-MM-DD
**Owner:** ...

## Summary
One paragraph answer.

## Details
Steps, concept, or explanation.

## Related Articles
- ...
```

## Choosing the Right Type

- A README is the front door: what and how to start.
- A guide teaches a task from start to finish.
- A reference describes options and interfaces completely.
- A runbook is for operations under time pressure.
- An ADR records why a choice was made.
- A changelog records all notable changes; release notes highlight what matters now.

Do not turn a README into a full manual. Do not put decision history inside an API reference. Keep each type focused and link between them.

## Verification Checklist

- [ ] Document type matches the reader's task and audience.
- [ ] Template placeholders are replaced with verified details (no leftovers).
- [ ] Version, owner, and review date are populated for volatile documents.
- [ ] Links resolve and secrets are replaced with placeholders.
