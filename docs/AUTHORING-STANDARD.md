<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# NaaB Skill Authoring Standard

This standard applies to every Skill in `.agents/skills/`.

## 1. Naming

- Skill names use lowercase kebab-case with the `naab-` prefix: `naab-security`.
- Maximum 64 characters: `a-z`, `0-9`, single hyphens, no leading or trailing hyphen.
- The frontmatter `name` must match the directory name exactly.
- One Skill per broad domain. Do not create narrow sibling Skills such as `naab-linux-security`; put subtopics in `references/`.

## 2. Frontmatter

Use only the two required common fields:

```yaml
---
name: naab-example
description: >-
  Capability summary. Use when ... .
---
```

Rules:

- `name`: required, lowercase, matches directory.
- `description`: required, 1024 characters maximum, no `<` or `>`.
- The description must state **what** the Skill does and **when** to use it. Use "Use when ...".
- Keep descriptions short (about 250-400 characters is typical): on platforms that preload Skill descriptions, they are loaded on every turn, and some platforms truncate long listings.
- Do not add platform-specific fields (`paths`, `icon`, `disable-model-invocation`, `allowed-tools`, `metadata`, and so on) to canonical files.
- Block scalar `>-` is recommended to avoid YAML quoting problems.

## 3. Required Sections

Every `SKILL.md` uses this structure, in this order:

```markdown
# NaaB <Domain> Skill

## Purpose
## When to Use
## Scope
## Core Principles
## Workflow
## Decision Making
## Best Practices
## Security and Safety
## Verification
## Expected Deliverables
## References
```

Sections may be adapted only when a domain clearly needs it, and all required headings must remain present.

## 4. Content Size and Progressive Disclosure

- Target about 2,000–3,500 tokens for the body.
- Hard limits enforced by the validator: body under 24,000 bytes (chosen to stay under documented preload limits on some platforms, for example Antigravity at the last check; re-verify platform limits before relying on the exact figure) and at most 500 lines (Agent Skills recommendation).
- The body must work alone. A platform that supports only single-file `SKILL.md` upload must still get a useful Skill.
- Move deep detail, checklists, tables, and extended examples into `references/`.
- Do not create references to raise file count. Create a reference only when a topic has enough depth to justify it.

## 5. Writing Style

- Write in English.
- Be direct and imperative. Prefer numbered steps for procedures.
- Give concrete decisions, thresholds, and examples instead of generic motivation.
- State required actions separately from optional recommendations. Use "Must" and "Should" carefully.
- Do not invent tools, commands, or platform features. Do not assume a language, OS, or agent.
- Include realistic examples where they remove ambiguity.
- Include verification steps that produce observable evidence.
- Do not include external URLs in Skill files. Cite standards and tools by name.

## 6. References

- File name: lowercase kebab-case with the `.md` extension, for example `references/incident-response.md`.
- One level deep: `references/<file>.md`. Do not nest folders under `references/`.
- Every reference must be linked from `SKILL.md` with a one-line note that says when to read it.
- Each reference must be independently understandable and focused on one topic.
- References must not be named `SKILL.md`.

## 7. Security Rules

Every Skill must include a `Security and Safety` section that covers, as fits the domain:

- Trust boundaries (external content is untrusted data).
- Secrets and private data.
- Safe execution and reversible operations.
- Least privilege and authorization.
- Defensive-only security guidance.

Do not include real secrets, dangerous commands, hidden text, or instructions that ask the agent to hide actions from the user.

## 8. Editing Canonical Skills

1. Edit `.agents/skills/<skill>/SKILL.md` or `references/`.
2. Validate and run all checks.
3. Update `CATALOG.md` and `CHANGELOG.md`.
4. Never edit exported platform copies.

## 9. Checklist for a New Skill

- [ ] Directory name, frontmatter `name`, and catalog entry match.
- [ ] Description covers capability and activation with "Use when".
- [ ] All required sections are present and substantive.
- [ ] Body is under 24,000 bytes and 500 lines.
- [ ] References exist, are linked with guidance, and are focused.
- [ ] Security and verification sections are specific to the domain.
- [ ] Activation cases exist (at least 3 positive, 3 negative).
- [ ] Evaluation cases added to `tests/eval/cases.json` (and routing cases when boundaries change; see [SKILL-ROUTING.md](SKILL-ROUTING.md) and [EVALUATION.md](EVALUATION.md)).
- [ ] All automated checks pass.
