<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Distribution and Directory Publishing

NaaB Skills keeps one canonical source in `.agents/skills/` (conforming to the [Agent Skills open standard](https://agentskills.io)). Because every directory and marketplace uses a different discovery or submission model, this document records the verified status and exact publishing procedure for each supported channel.

## Channel Overview

| Channel | Technical Compatibility | Registration Method | Current Status |
| --- | --- | --- | --- |
| `skills.sh` | Listed at https://www.skills.sh/naabtech/naab-skills (owner-confirmed 2026-12-28; listing page not independently fetched) | Automatic via public GitHub repo and install telemetry (`npx skills add NaaBTech/naab-skills`) | Installed via CLI on 2026-12-27 (`npx skills add --list` reported finding all 9 Skills); directory listing updates automatically via telemetry |
| `agentskills.io` | Aligned (`name`, `description`, `references/`, `LICENSE`) | Open specification site, not a submission marketplace | Specification only |
| Claude Code plugin marketplace | Manifest added (`.claude-plugin/marketplace.json`) | Users run `claude plugin marketplace add NaaBTech/naab-skills` | Manifest validated locally; Claude Code runtime not yet tested |
| GitHub CLI (`gh skill`) | `gh skill publish .agents --dry-run` reported exiting `0` (9 Skills valid) in a 2026-12-27 maintainer session; unverified (no transcript stored; owner could not confirm on 2026-12-28, believes it was run) | Preview CLI; root discovery expects `skills/*/SKILL.md`, not `.agents/skills/*/SKILL.md` | Re-run the dry-run before relying on it; no duplicate `skills/` copy maintained |
| `clawhub.ai` (OpenClaw) | Compatible (`SKILL.md` + `references/`) | Manual CLI login and per-Skill publish (`clawhub login` + `clawhub skill publish`) | Requires user account login (`clawhub` CLI not installed in this environment) |
| `skillsmp.com` | Compatible | Automatic aggregator indexing public GitHub repos with valid `SKILL.md` files | Automatic (no manual submission required) |
| `agenticskills.io` | Compatible | Curated third-party directory | Optional manual submission |
| `officialskills.sh` | Format compatible | Curated frontend highlighting official major-vendor teams (via open-source lists) | Optional PR to backing list; independent repos may not qualify |
| Official Anthropic Directory | Format compatible | Web portal (`claude.ai/directory/manage`) | Requires maintainer account login |

Evidence note: the repository https://github.com/NaaBTech/naab-skills is public (verified 2026-12-28, current release then v0.2.0) and private vulnerability reporting is enabled (owner-confirmed 2026-12-28, not independently verified). The `skills.sh` listing https://www.skills.sh/naabtech/naab-skills is owner-confirmed as of 2026-12-28; the listing page itself was not independently fetched. The `skills.sh` CLI install and the `gh skill` dry-run were reported from a maintainer session on 2026-12-27 with no transcript stored in this repository, and on 2026-12-28 the owner could not confirm the `gh skill` dry-run (believes it was run), so treat it as unverified and re-run it before relying on it for a release. The Claude Code marketplace manifest is validated locally by the check suite, but the Claude Code runtime itself has not been tested (owner could not confirm any runtime test on 2026-12-28), so it remains Not Tested.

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
