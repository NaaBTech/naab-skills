<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Platform Compatibility

Research date: 2026-12-20 (Phase 2 re-verification). Compatibility claims come from official vendor documentation or official source code. On 2026-12-27, Freebuff Desktop was partially verified in a real session (project discovery, `SKILL.md` loading, and reference path resolution), OpenCode was partially verified from a desktop workspace session (session-catalog discovery and the workspace CLI check suite), and Google Antigravity was partially verified in a desktop session (native discovery of all 9 Skills from `.agents/skills/` within context budget, plus explicit `SKILL.md` and reference reads); implicit activation and upload were not tested on any of them. On 2026-12-28, a Muse manual session (manual catalog discovery, explicit loading, description-based selection for three unnamed prompts plus a negative prompt, on-demand reference reading, installed copy; Muse does not natively discover repository Skills) passed its checks; Muse is not a documented `.agents/skills/` reader and is not in the matrix below. No other platform was tested. See `tests/compatibility/runtime-results.md` and the fill-in [runtime checklist](../tests/compatibility/runtime-checklist.md). Per-platform setup steps are in [QUICKSTART.md](QUICKSTART.md) (Persian: [QUICKSTART.fa.md](QUICKSTART.fa.md)). Do not read any entry as fully "Tested".

## Canonical Source

All Skills live in `.agents/skills/<skill-name>/`. This is the only source edited by hand. Exports are generated copies.

## Status Labels

| Status | Meaning |
|---|---|
| Native | Platform directly discovers the canonical `.agents/skills/` package. |
| Importable | Platform supports manual upload or import of the Skill package (not filesystem discovery). |
| Adapter Required | The Skill must be exported (or adapted) into a platform-specific path or package. |
| Documentation Verified | Official documentation or official source confirms behavior; runtime testing has not been performed. |
| Tested | Runtime tested in a named platform version with recorded evidence. |
| Unknown | Compatibility has not been established. |

In the table below, the Status column records installation mode. All entries are documentation- or source-verified; only Freebuff Desktop, OpenCode, and Google Antigravity have partial runtime evidence in the matrix, recorded in the Runtime column (Muse manual-session evidence from 2026-12-28 is summarized here and in the README/QA/quick starts, with the full record in `runtime-results.md`; Muse is not a matrix platform). The Runtime column says what was actually executed.

## Compatibility Matrix

| Platform | Discovery or import method | Status | Runtime | Limitations and evidence |
|---|---|---|---|---|
| `claude-code` (Claude Code) | Project `.claude/skills/<name>/SKILL.md`; personal `~/.claude/skills/`. Export with `--platform claude-code`. | Adapter Required | Not tested (CLI not installed) | Official docs do not list `.agents/skills/` as a discovery path. Combined description is truncated at 1,536 characters in the skill listing. Source: Claude Code docs, 2026-12-20. |
| `claude-ai` (Claude.ai and Claude Desktop Skills) | Upload one ZIP per Skill (ZIP root = Skill folder). Export with `--platform claude-ai`. | Importable | Not tested (upload not attempted; ZIP structure checked statically) | Requires code execution. Skills do not sync to Claude Code or the API. Help Center lists a 200-character description guidance while the open spec allows 1,024; keep descriptions concise. Source: Claude Help Center (updated 2026-10-30) and platform docs. |
| `chatgpt` (ChatGPT Desktop Skills) | Manual import only: Plugins -> Skills tab -> Add -> Upload from your computer (folder/zip or `SKILL.md`). ChatGPT scans uploads; skills can be marked Needs Review or Blocked. | Importable | Not tested (account/UI access not available) | No project filesystem discovery. Official help lists eligible Business, Enterprise, Healthcare, and Edu plans subject to workspace settings; standalone skills are in the ChatGPT desktop app, while plugin-bundled skills also reach web and mobile. Source: OpenAI Help Center article 20001066 (updated December 2026) and build-skills docs. |
| `codex` (OpenAI Codex CLI) | Repository `.agents/skills/` from working directory to repository root; user `~/.agents/skills/`; admin `/etc/codex/skills`. | Native | Not tested (CLI not installed) | From Codex CLI 0.176.0 the initial skill list omits descriptions by default; explicit naming may be needed. Optional `agents/openai.yaml` is not included. Source: OpenAI build-skills docs, 2026-12-20. |
| `antigravity` (Google Antigravity App, CLI, IDE) | Project `.agents/skills/` (legacy `.agent/skills/` read); global `~/.gemini/config/skills/`; CLI also reads `~/.gemini/antigravity-cli/skills/` and `~/.gemini/skills/`. Remote Agents read repository `.agents/skills/`. | Native | Partially verified (2026-12-27 desktop session: all 9 Skills discovered from `.agents/skills/` within active context budget; explicit `read_file` loaded `SKILL.md` and reference; implicit activation, global install, and CLI not tested) | Preload truncates body over 24,000 bytes; shared 20,000-token customization budget; per-read ceiling 800 lines or 45 KiB. Source: Antigravity docs, 2026-12-20. |
| `gemini-cli` (Gemini CLI) | Workspace `.gemini/skills/` or `.agents/skills/`; user `~/.gemini/skills/` or `~/.agents/skills/`. | Native | Not tested (CLI not installed) | Activation needs user consent in the UI. Gemini CLI was replaced by Antigravity CLI for unpaid and Google One tiers on 2026-06-18. Source: Gemini CLI docs (updated 2026-04-30). |
| `copilot` (GitHub Copilot app, CLI, cloud agent, IDE agent mode) | Repository `.github/skills/`, `.claude/skills/`, or `.agents/skills/`; personal `~/.copilot/skills/` or `~/.agents/skills/`. | Native | Not tested (`gh` 2.106.0 installed, but no Copilot runtime test performed) | Supported paths depend on the surface; cloud sandboxes need skills in `.copilot/skills` in dotfiles; IDE support depends on version. Source: GitHub Copilot docs, 2026-12-20. |
| `cursor` (Cursor IDE and CLI) | Project `.agents/skills/` and `.cursor/skills/`; user `~/.agents/skills/` and `~/.cursor/skills/`; compatibility `.claude/skills/` and `.codex/skills/`. | Native | Not tested (CLI not installed) | Terminal surface reads project `.grok/skills/` and `~/.grok/skills/`; only `~/.cursor/skills/` syncs to Cloud Agents. Platform-specific fields (`paths`, `icon`, `color`) are not used. Source: Cursor docs, 2026-12-20. |
| `windsurf` (Windsurf / Devin Cascade) | Workspace `.devin/skills/` (`.agents/skills/` and legacy `.windsurf/skills/` are also read); global `~/.config/devin/skills/` and `~/.agents/skills/`. | Native | Not tested (app not available) | Documentation now uses Devin branding and shares the harness with Devin CLI. Export target is `.devin/skills/`. Source: Windsurf/Devin docs, 2026-12-20. |
| `opencode` (OpenCode) | Project `.agents/skills/` and `.opencode/skills/`; compatibility `.claude/skills/`; global `~/.config/opencode/skills/` and `~/.agents/skills/`. | Native | Partially verified (2026-12-27 OpenCode desktop session: catalog listed all 9 Skills; workspace CLI checks passed; implicit activation and explicit load not exercised, CLI binary not on PATH) | Skill ID is path-derived and case-sensitive; `name` is a display label only; later sources override duplicate IDs. Source: OpenCode docs, 2026-12-20. |
| `cline` (Cline) | Project `.cline/skills/`, `.clinerules/skills/`, or `.claude/skills/`; global `~/.cline/skills/`. Export with `--platform cline` to `.cline/skills/`. | Adapter Required | Not tested (not installed) | Official Cline docs do not list `.agents/skills/`, so native discovery is not claimed. Global skill overrides project skill of same name. Supporting files are read on demand by relative path. Source: Cline docs, 2026-12-20. |
| `roo` (Roo Code) | Project `.roo/skills/` or `.agents/skills/`; global `~/.roo/skills/` or `~/.agents/skills/`. | Native | Not tested (not installed) | `.roo/` paths take precedence over `.agents/`; mode-specific `skills-{mode}/` folders exist and are not used. `name` must match directory or symlink name. Source: Roo Code docs, 2026-12-20. |
| `continue` (Continue CLI and extension) | `.continue/skills/` (project and `$CONTINUE_HOME/skills/`) or `.claude/skills/`. Export with `--platform continue` to `.continue/skills/`. | Adapter Required | Not tested (CLI not installed) | Does not read `.agents/skills/`. Evidence: official Continue repository loader (`loadMarkdownSkills.ts`) and merged PRs #9353 and #9696 (January 2026). A dedicated public docs page was not published at the review date (tracked in repository issue #11758). Frontmatter `name` and `description` are required. |
| `freebuff` (Freebuff Desktop and web) | Desktop reads project `.agents/skills/`. Settings -> Skills: Discover, Create, or Upload a single `SKILL.md`; run with `/name`. Skills sync across web and Desktop. | Native | Partially verified (2026-12-27 Freebuff Desktop: all 9 Skills listed from `.agents/skills/`, `SKILL.md` loaded by name, reference path resolved; implicit activation and upload not tested) | Web has no project filesystem discovery. Reference loading after single-file upload not verified. Source: Freebuff docs (published 2026-12-07). |

## Export Targets

`python tools/naab-skills.py export --platform <name>`:

| Platform key | Mode | Output |
|---|---|---|
| `claude-code` | copy | `.claude/skills/` |
| `claude-ai` | package | `dist/claude-ai/<skill>-0.2.1.zip`, one Skill per ZIP |
| ChatGPT Desktop (no CLI export key) | manual | Use `python tools/naab-skills.py package --skill <name>` to build a ZIP, then upload in the ChatGPT Skills UI |
| `codex` | native | No copy needed; `.agents/skills/` is read directly |
| `antigravity` | native | No copy needed; `.agents/skills/` is read directly |
| `gemini-cli` | copy | `.gemini/skills/` |
| `copilot` | copy | `.github/skills/` |
| `cursor` | copy | `.cursor/skills/` |
| `windsurf` | copy | `.devin/skills/` |
| `opencode` | copy | `.opencode/skills/` |
| `cline` | copy | `.cline/skills/` |
| `roo` | copy | `.roo/skills/` |
| `continue` | copy | `.continue/skills/` |
| `freebuff` | native | No copy needed; `.agents/skills/` is read directly |

## Installation Notes

- **Claude Code:** run `python tools/naab-skills.py export --platform claude-code`, then keep `.claude/skills/` available to the project.
- **Claude.ai / Claude Desktop:** run `python tools/naab-skills.py export --platform claude-ai`, then upload each ZIP in Customize -> Skills.
- **ChatGPT Desktop:** run `python tools/naab-skills.py package --skill <name>` and upload the ZIP in Plugins -> Skills -> Add -> Upload from your computer. Check account eligibility and workspace permissions first.
- **Codex CLI:** native discovery of `.agents/skills/` from the working directory to repository root.
- **Antigravity:** keep `.agents/skills/` in the repository, or copy to `~/.gemini/config/skills/` for all projects.
- **Gemini CLI:** native discovery of `.agents/skills/` (alias) and `.gemini/skills/`.
- **GitHub Copilot:** native discovery of `.agents/skills/`, `.github/skills/`, and `.claude/skills/`.
- **Cursor:** native discovery of `.agents/skills/` and `.cursor/skills/`.
- **Windsurf / Devin:** native discovery of `.agents/skills/` and `.devin/skills/`.
- **OpenCode:** native discovery of `.agents/skills/`. Optionally export to `.opencode/skills/`.
- **Cline:** run `python tools/naab-skills.py export --platform cline`.
- **Roo Code:** native discovery of `.agents/skills/` and `.roo/skills/`.
- **Continue:** run `python tools/naab-skills.py export --platform continue`.
- **Freebuff:** Desktop discovers `.agents/skills/` in the project. For single-file use, upload `.agents/skills/<skill>/SKILL.md` in Settings -> Skills.
- **All projects (platforms reading `~/.agents/skills/`):** run `python tools/naab-skills.py install` to copy the Skills to `~/.agents/skills/` (use `--target` for another directory). Antigravity's global path is `~/.gemini/config/skills/` (copy there instead), and Freebuff has no documented `~/.agents/skills/` global discovery.

## Phase 2 Verification Notes

- Static checks confirm all 39 references resolve and every export/package matches the canonical source byte for byte.
- Phase 2 runtime verification was not possible: no agent CLIs were installed on the validation machine. See `tests/compatibility/runtime-results.md`.
- To run the missing checks when a product or CLI is available, use the steps and result template in `tests/compatibility/runtime-checklist.md`.
- No compatibility status was upgraded without evidence. Cline and Continue were corrected from over-broad labels to `Adapter Required`.
- 2026-12-27 follow-up: Freebuff Desktop listed all 9 project Skills in the session catalog, loaded the canonical `naab-security` `SKILL.md` by name, and resolved its base directory and reference files. OpenCode listed all 9 Skills in its session catalog and ran the workspace CLI check suite. Google Antigravity discovered all 9 Skills natively from `.agents/skills/` within the active customization context budget and explicitly read `naab-security/SKILL.md` and one reference file. Implicit activation and upload remain Not Tested on all three. Installation-mode status (`Native`) is unchanged.
- 2026-12-28 follow-up: a Muse manual session passed manual-catalog discovery of all 9 Skills, explicit `naab-security/SKILL.md` loading, description-based selection for three unnamed domain prompts (security, data automation, testing) with a negative prompt selecting no Skill, on-demand `application-security.md` reading, and a byte-identical installed copy. Muse does not natively discover repository `.agents/skills/`, so this is not native-discovery or product auto-activation evidence and Muse is not added to the matrix.

## Official Documentation and Sources Reviewed

- Agent Skills specification: https://agentskills.io/specification
- Claude Agent Skills overview: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- Claude Code Skills: https://code.claude.com/docs/en/skills
- Claude custom skills guide: https://support.claude.com/en/articles/12512198-creating-custom-skills
- OpenAI build skills (ChatGPT and Codex): https://learn.chatgpt.com/docs/build-skills
- Skills in ChatGPT (OpenAI Help Center): https://help.openai.com/en/articles/20001066-skills-in-chatgpt
- Google Antigravity Skills: https://antigravity.google/docs/skills/
- Gemini CLI Skills: https://geminicli.com/docs/cli/skills/
- GitHub Copilot Agent Skills: https://docs.github.com/en/copilot/concepts/customizations/agent-skills
- Cursor Skills: https://cursor.com/docs/skills
- Windsurf / Devin Skills: https://docs.windsurf.com/windsurf/cascade/skills
- OpenCode Skills: https://opencode.ai/docs/skills
- Cline Skills: https://docs.cline.bot/customization/skills
- Roo Code Skills: https://docs.roocode.com/features/skills
- Continue repository and loader source: https://github.com/continuedev/continue
- Freebuff Skills: https://freebuff.com/docs/skills

## Known Limitations

- Freebuff Desktop, OpenCode, and Google Antigravity have partial runtime evidence (Freebuff: discovery, `SKILL.md` loading, reference path; OpenCode: session-catalog discovery and workspace CLI checks; Antigravity: native discovery within context budget and explicit `SKILL.md`/reference reads), plus Muse manual-session evidence on 2026-12-28 (manual catalog, description-based selection, negative prompt, reference reading, installed copy; no native discovery). No platform has full runtime verification; product-level automatic implicit activation and upload were not tested. Runtime results are recorded separately.
- Description length across the 9 canonical Skills ranges from `278` to `405` characters each (`3,073` combined): each is within the 1,024-character Agent Skills open spec limit and Claude Code's 1,536-character per-Skill listing limit, but above Claude Help Center's 200-character guidance. Not yet runtime tested on Claude platforms.
- ChatGPT skill availability depends on plan, workspace admin settings, and product surface; upload scanning may require review or block a skill.
- Reference loading through manual single-file upload was not verified. Skills are written to remain usable from `SKILL.md` alone.
- Compatibility facts are time-sensitive. Re-check official docs before each release; documentation last verified 2026-12-20, partial runtime evidence added 2026-12-27/28.
- No third-party Skill content was copied. Reference repositories were reviewed for patterns only.
