<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Distribution and Directory Publishing

NaaB Skills keeps one canonical source in `.agents/skills/` (conforming to the [Agent Skills open standard](https://agentskills.io)). Because every directory and marketplace uses a different discovery or submission model, this document records the verified status and exact publishing procedure for each supported channel.

## Channel Overview

| Channel | Technical Compatibility | Registration Method | Current Status |
| --- | --- | --- | --- |
| `skills.sh` | Listed at https://www.skills.sh/naabtech/naab-skills (all 9 Skill pages inspected 2026-12-28) | Automatic via public GitHub repo and install telemetry (`npx skills add NaaBTech/naab-skills`) | Installed via CLI on 2026-12-27; Socket 9/9 Pass, Gen Agent Trust Hub 8/8 Pass (`SAFE`, missing on `naab-security`), Snyk 3 Pass / 5 Warn (`MEDIUM`) / missing on `naab-security` |
| `agentskills.io` | Aligned (`name`, `description`, `references/`, `LICENSE`) | Open specification site, not a submission marketplace | Specification only |
| Claude Code plugin marketplace | Manifest added (`.claude-plugin/marketplace.json`) | Users run `claude plugin marketplace add NaaBTech/naab-skills` | Manifest validated locally; Claude Code runtime not yet tested |
| GitHub CLI (`gh skill`) | `gh skill publish .agents --dry-run` exited `0` (9 Skills valid; non-blocking optional `license` warning) | Preview CLI; root discovery expects `skills/*/SKILL.md`, not `.agents/skills/*/SKILL.md` | Dry-run validated on `.agents` only; no duplicate `skills/` copy maintained |
| `clawhub.ai` (OpenClaw) | Compatible (`SKILL.md` + `references/`) | Manual CLI login and per-Skill publish (`clawhub login` + `clawhub skill publish`) | Requires user account login (`clawhub` CLI not installed in this environment) |
| `skillsmp.com` | Compatible | Automatic aggregator indexing public GitHub repos with valid `SKILL.md` files | Automatic (no manual submission required) |
| `agenticskills.io` | Compatible | Curated third-party directory | Optional manual submission |
| `officialskills.sh` | Format compatible | Curated frontend highlighting official major-vendor teams (via open-source lists) | Optional PR to backing list; independent repos may not qualify |
| Official Anthropic Directory | Format compatible | Web portal (`claude.ai/directory/manage`) | Requires maintainer account login |

Evidence note: the repository https://github.com/NaaBTech/naab-skills is public and private vulnerability reporting is enabled (both verified via GitHub API on 2026-12-29). The `skills.sh` listing https://www.skills.sh/naabtech/naab-skills and all 9 Skill audit pages were inspected on 2026-12-28 (`naab-security` showed Socket `Pass` while Gen Agent Trust Hub and Snyk routes returned HTTP 404 — no failure or pending notice). The Claude Code marketplace manifest is validated locally by the check suite, but the Claude Code runtime itself has not been tested, so it remains Not Tested.

## Notes on Frontmatter and Single Source of Truth

- Canonical `SKILL.md` files intentionally limit YAML frontmatter to `name` and `description` (enforced by `tools/naab-skills.py`).
- Authoritative license metadata lives in `LICENSE`, `LICENSES/`, and `REUSE.toml` (`CC-BY-4.0` for `.agents/skills/**`, `Apache-2.0` for tooling/tests/config). As a result, `gh skill publish .agents --dry-run` prints a non-blocking warning about the optional `license` frontmatter field while still exiting `0`.
- Do not duplicate `.agents/skills/` into a root `skills/` folder solely for preview tooling; keep one canonical source.

## Publishing Commands

### `skills.sh`

```bash
# Discover available Skills without installing
npx skills add NaaBTech/naab-skills --list

# Install all nine Skills globally
npx skills add NaaBTech/naab-skills -g -s '*' --copy -y
```

### Claude Code Plugin Marketplace

```bash
claude plugin marketplace add NaaBTech/naab-skills
```

`.claude-plugin/marketplace.json` references `./.agents/skills/<skill>` directly with `"strict": false` and is kept synchronized with `VERSION` by `tests/validation/check_version.py`.

### ClawHub (`clawhub.ai`)

Install the ClawHub CLI, authenticate with your own account, and publish each Skill separately:

```bash
clawhub login
clawhub whoami

for skill in \
  naab-ai-agent-engineering \
  naab-data-automation \
  naab-documentation \
  naab-infrastructure-devops \
  naab-productivity-management \
  naab-research-analysis \
  naab-security \
  naab-software-engineering \
  naab-testing-quality
do
  clawhub skill publish "./.agents/skills/${skill}" \
    --slug "${skill}" \
    --version "$(tr -d ' \t\r\n' < VERSION)"
done
```

Add `--owner <org-handle>` if publishing under an organization handle instead of your personal account.

### GitHub CLI Preview (`gh skill`)

```bash
# Validate canonical Skills (read-only)
gh skill publish .agents --dry-run
```

## Immutable Release Tags

After finalizing a release tag, consider enabling a GitHub tag protection ruleset (**Settings → Rules → Rulesets**) matching `v*` to block accidental deletion or force-push of published release tags.
