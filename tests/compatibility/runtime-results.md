<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Runtime Compatibility Test Record

Date: 2026-12-20 (Phase 2). Follow-up runtime checks: 2026-12-27; Muse session checks: 2026-12-28.

## Result Summary

**Freebuff Desktop, OpenCode, and Google Antigravity have partial runtime evidence (2026-12-27), and a Muse session added manual partial evidence on 2026-12-28. No other platform has been runtime tested, and no platform is marked fully Tested.**

- 2026-12-27 Freebuff Desktop checks passed for: project discovery of all 9 Skills, loading `naab-security` `SKILL.md` by name, and resolving reference files from the reported Skill base directory. Implicit activation (prompt without a Skill name) and manual upload were not tested.
- 2026-12-27 OpenCode checks (desktop workspace session) passed for: session-catalog discovery of all 9 Skills and the full workspace CLI check suite. Explicit Skill loading by name and implicit activation were not exercised there; see the OpenCode follow-up below.
- 2026-12-27 Google Antigravity checks (desktop session in this workspace) passed for: automatic native discovery of all 9 Skills from `.agents/skills/` within the active customization context budget (with canonical descriptions preserved), explicit reading of `naab-security/SKILL.md` (214 lines), and on-demand reading of `naab-security/references/application-security.md` (89 lines). Implicit activation in a clean unnamed session, global install (`~/.agents/skills/` or `~/.gemini/config/skills/`), and negative prompting in a fresh session were not tested.
- 2026-12-28 Muse checks (manual session on a repository copy, Linux, Python 3.12.3) passed for: discovery of all 9 Skills with canonical descriptions, explicit loading of `naab-security/SKILL.md` (214 lines), description-based selection by fresh Muse sub-agents for three unnamed domain prompts (`naab-security`, `naab-data-automation`, `naab-testing-quality` — each read its `SKILL.md` before answering), a negative prompt selecting no Skill, on-demand reading of `naab-security/references/application-security.md` for an API-auth review, and an installed copy (`install --target` + `doctor`, byte-identical to canonical). Muse does not natively discover a repository `.agents/skills/` folder, so the catalog was provided manually; this is not native auto-discovery or upload evidence.
- Phase 2 (2026-12-20) could not run any platform: the validation machine had no agent CLIs installed. Static export and packaging checks passed, but those do not prove discovery, activation, or reference loading in any product.

## How to Run the Missing Checks

Use the fill-in steps and result template in [runtime-checklist.md](runtime-checklist.md). Record new evidence in this file and update the platform table.

## Environment Inventory (Actual)

### Phase 2 (2026-12-20)

| Item | Result |
|---|---|
| OS / shell | Windows, Git Bash |
| Python | 3.13.1 |
| Node.js | v24.16.0 |
| GitHub CLI | `gh` 2.106.0 (preview `gh skill` commands exist; not a Copilot runtime) |
| Claude Code (`claude`) | Not installed |
| Codex CLI (`codex`) | Not installed |
| Cursor (`cursor`, `cursor-agent`) | Not installed |
| OpenCode (`opencode`) | Not installed |
| Antigravity (`agy`, `antigravity`) | Not installed |
| Gemini CLI (`gemini`) | Not installed |
| Cline / Roo Code / Continue CLI | Not installed (`continue` in the shell is a shell builtin, not the product CLI) |
| Freebuff Desktop | Current agent session runs here; see below |
| Other local model runtime (Ollama) | Not installed |
| Home config folders found | `~/.agents`, `~/.config/opencode`, `~/.continue`, `~/.cursor`, `~/.gemini` (presence does not prove a runnable CLI or project-skill discovery) |

### Follow-up (2026-12-27)

| Item | Result |
|---|---|
| OS / shell | Windows, Git Bash |
| Python | 3.14.7 |
| Agent runtime | Freebuff Desktop (current session in the project workspace) |
| Other agent CLIs | Not tested in this round (no CLI runtime executed) |

## 2026-12-27 Follow-Up: Freebuff Desktop Runtime Checks

Method: work in a Freebuff Desktop session opened on the project workspace, inspect the session Skill catalog, load one Skill through the Skill reader, and read a reference file at the path reported by the Skill reader.

| Check | Evidence observed | Result |
|---|---|---|
| Project Skill discovery | The session's available-skills catalog listed all nine `naab-*` Skills (`.agents/skills/<name>/SKILL.md`) with their canonical frontmatter descriptions. | Passed |
| Skill loading (`SKILL.md`) | Loading `naab-security` by name returned the canonical `SKILL.md` text and reported base directory `.agents/skills/naab-security/`. | Passed |
| Reference path resolution | Reference files exist at `.agents/skills/naab-security/references/*.md` relative to the reported base directory and are readable as normal project files. | Passed (path resolution only; automatic on-demand reference loading was not separately measured) |
| Implicit activation | No prompt was sent without naming a Skill; automatic trigger behavior was not measured. | Not Tested |
| Manual upload (single `SKILL.md`) | Not performed. | Not Tested |
| Web surface | Not tested. | Not Tested |

Limits of this evidence: discovery and loading were exercised through the session's Skill mechanism; they do not prove that an unrelated natural-language prompt will auto-trigger the intended Skill, nor that reference files are loaded automatically inside the model loop. Only one Skill (`naab-security`) was loaded in this round.

## 2026-12-27 Follow-Up: OpenCode Workspace Checks

Method: run the project's own CLI check suite from an OpenCode desktop session opened on the project workspace (Windows, PowerShell; Python 3.14.7 via the `py` launcher because bare `python` resolves to the Microsoft Store stub on this machine; the `opencode` CLI binary is not on PATH in this environment). This round exercised the repository tooling and direct file access, not the Skill loader mechanism.

| Check | Evidence observed | Result |
|---|---|---|
| Project Skill discovery | The session's available-skills catalog listed all nine `naab-*` Skills (`.agents/skills/<name>/SKILL.md`) with their canonical frontmatter descriptions. | Passed |
| CLI check suite | All documented checks passed from the workspace shell: compile, Skill validation, validation/version/REUSE/tool/reference/link scripts, activation and behavior structure checks, security scan, compatibility export checks, the eval-engine test suite, routing suite, offline baseline comparison (verdict `unchanged`), and release `--check-only`. | Passed |
| Skill loading (`SKILL.md`) | Files were read directly for the review; loading through the session Skill mechanism by name was not separately exercised. | Not Tested |
| Reference path resolution | Reference files were read directly at `.agents/skills/<skill>/references/*.md` during the review. | Passed (path resolution only) |
| Implicit activation | No unnamed prompt was sent to measure automatic triggering. | Not Tested |
| Manual upload | Not applicable; no upload was performed. | Not Tested |

Limits of this evidence: the CLI suite proves repository tooling, routing logic, and file integrity on this machine; it does not prove in-session Skill loading or automatic activation. Discovery is the only Skill-mechanism check exercised in this round.

## 2026-12-27 Follow-Up: Google Antigravity Runtime Checks

Method: inspect the live Antigravity session's injected `<skills>` catalog for this workspace (Windows; Python 3.13.1), read one canonical Skill and one referenced file via the session's `read_file` tool, and inspect `~/.gemini/config/skills/` (which holds 9 unrelated skills, none `naab-*`) and `python tools/naab-skills.py doctor`.

| Check | Evidence observed | Result |
|---|---|---|
| Project Skill discovery | The session's active `<skills>` list included all nine `naab-*` Skills pointing to the workspace `.agents/skills/<name>/SKILL.md` paths with canonical descriptions intact. Although unrelated global/plugin skills were excluded due to Antigravity's customization context budget, all nine workspace `naab-*` Skills remained included. | Passed |
| Skill loading (`SKILL.md`) | `read_file` returned `.agents/skills/naab-security/SKILL.md` in full (214 lines) with no truncation. | Passed |
| Reference loading | `read_file` returned `.agents/skills/naab-security/references/application-security.md` in full (89 lines) from the relative path referenced in `SKILL.md`. | Passed (explicit read; autonomous on-demand triggering in an unrelated task was not measured) |
| Implicit activation | Not measured fairly inside a conversation already discussing `naab-skills`. | Not Tested |
| Negative prompt (clean session) | Not measured in a separate fresh session. | Not Tested |
| Global install copy | `doctor` reported `~/.agents/skills/` incomplete (missing all 9 `naab-*` Skills); `~/.gemini/config/skills/` contains 9 unrelated skills only. No global install was performed. | Not Tested |

Limits of this evidence: proves native workspace discovery, context-budget survival alongside plugin skills, and clean file loading in Antigravity on Windows. Does not prove blind implicit triggering or negative-prompt restraint in a fresh task, nor Antigravity CLI behavior (`agy` binary was not exercised).


## 2026-12-28 Follow-Up: Muse Session Checks

Method: Muse (Meta personal agent) session working on a copy of the repository (Linux x86_64, Python 3.12.3), following [runtime-checklist.md](runtime-checklist.md). Muse has no native discovery of a repository `.agents/skills/` folder, so discovery was by listing/parsing the canonical folder, and the catalog (names + descriptions) was provided manually to fresh Muse sub-agents for the unnamed-prompt checks. This measures whether the Skill descriptions route correctly and whether the files load and guide answers in Muse; it does not prove native auto-discovery, automatic triggering inside the Muse product, or any upload flow.

| Check | Evidence observed | Result |
|---|---|---|
| 1. Project discovery | `tools/naab-skills.py list` and frontmatter parsing found all nine `naab-*` Skills with canonical descriptions and 39 references total. | Passed (manual catalog; not native discovery) |
| 2. Explicit Skill load | `naab-security/SKILL.md` read in full (214 lines, no truncation). | Passed |
| 3. Implicit activation | Three unnamed prompts given to fresh sub-agents with only the catalog: login enumeration/rate-limit prompt selected `naab-security`; duplicate-CSV/Postgres prompt selected `naab-data-automation`; checkout-coverage/release prompt selected `naab-testing-quality`. Each read its `SKILL.md` before answering and followed its workflow (severity + verification; staging/quarantine/reconciliation; integration boundaries + release criteria). | Passed (description-based selection; not product auto-triggering) |
| 4. Negative prompt | "Write a haiku about rain" selected no Skill and read no Skill file. | Passed |
| 5. Reference loading | API-auth review prompt selected `naab-security`, then read `references/application-security.md` on demand; the answer used reference-specific guidance (CSRF/Origin checks for cookie auth, refresh-token rotation with reuse detection and token-family revocation, per-object server-side authorization). | Passed |
| 6. Installed copy | `install --target <tmp>` exported all 9 Skills; `doctor --target <tmp>` reported OK (9 skills); installed tree byte-identical to canonical `.agents/skills/`. | Passed |
| 7-8. Manual upload / ZIP import | No Muse upload surface for Agent Skills was exercised. | Not Tested |

Limits of this evidence: Muse is not a documented `.agents/skills/` reader and is not in the compatibility matrix; the catalog was supplied by hand and the unnamed-prompt agents were Muse sub-agents instructed to choose from that catalog. The results show the descriptions discriminate correctly (including the negative case), the files load cleanly, references resolve on demand, and the guidance changes answers in the intended direction. They do not show that Muse will discover or auto-activate these Skills from a repository on its own.

## Platform Test Record

| Platform | Product version | OS | Discovery | Activation | Reference loading | Upload / import | Status |
|---|---|---|---|---|---|---|---|
| Claude Code | Not tested | — | Blocked: CLI not installed; export to `.claude/skills/` verified statically | Blocked | Blocked | — | Not Tested |
| Claude.ai / Claude Desktop | Not tested | — | Import flow only | — | — | ZIP structure verified statically; upload not performed | Not Tested |
| ChatGPT Desktop | Not tested | — | Upload flow only | — | — | Not performed; account eligibility and plan not checked | Not Tested (Blocked by account/UI access) |
| OpenAI Codex CLI | Not tested | — | Blocked: CLI not installed | Blocked | Blocked | — | Not Tested |
| Google Antigravity | Desktop session (CLI not exercised), 2026-12-27 | Windows | Passed: all 9 Skills discovered natively from `.agents/skills/` within active context budget | Not Tested: implicit triggering not measured in a fresh session | Explicit `read_file` loaded `naab-security/SKILL.md` (214 lines) and `application-security.md` (89 lines); autonomous loading not measured | Not performed | Partially verified |
| Gemini CLI | Not tested | — | Blocked: CLI not installed | Blocked | Blocked | — | Not Tested |
| GitHub Copilot | Not tested | — | Copilot runtime not installed; `gh` 2.106.0 is available | Blocked | Blocked | — | Not Tested |
| Cursor | Not tested | — | Blocked: CLI not installed | Blocked | Blocked | — | Not Tested |
| Windsurf / Devin | Not tested | — | App not available in this session | Blocked | Blocked | — | Not Tested |
| OpenCode | Desktop session (CLI not on PATH), 2026-12-27 | Windows | Passed: session catalog listed all 9 Skills | Not Tested: activation not exercised | Path resolution only (files read directly); automatic loading not measured | Not performed | Partially verified |
| Cline | Not tested | — | Blocked: not installed; export to `.cline/skills/` verified statically | Blocked | Blocked | — | Not Tested |
| Roo Code | Not tested | — | Blocked: not installed | Blocked | Blocked | — | Not Tested |
| Continue | Not tested | — | Blocked: CLI not installed; export to `.continue/skills/` verified statically | Blocked | Blocked | — | Not Tested |
| Freebuff Desktop | Current session (version not shown), 2026-12-27 | Windows | Passed: all 9 Skills listed from `.agents/skills/` | Not Tested: only explicit loading by name was exercised | Path resolution passed for `naab-security` references; automatic loading not measured | Not performed | Partially verified |
| Freebuff manual upload | — | — | — | — | — | Not performed | Not Tested |
| Muse | Manual session, 2026-12-28 (not a documented `.agents/skills/` reader) | Linux | Passed (manual catalog): all 9 Skills listed with canonical descriptions | Passed (description-based selection by fresh sub-agents: 3/3 domain prompts correct, negative prompt selected none; not native auto-triggering) | Passed: `naab-security/SKILL.md` (214 lines) and `application-security.md` read on demand | Not performed | Partially verified (manual) |

## What Was Verified (Static, Not Runtime)

- All 9 canonical Skills exist at `.agents/skills/<name>/SKILL.md` and pass validation.
- All 39 references exist at relative paths and resolve from their parent Skill folder (`tests/validation/check_references.py` passed).
- Export to `.claude/skills/`, `.gemini/skills/`, `.github/skills/`, `.cursor/skills/`, `.devin/skills/`, `.opencode/skills/`, `.cline/skills/`, `.roo/skills/`, and `.continue/skills/` produced byte-identical copies.
- `claude-ai` packaging produced 9 ZIPs with the Skill folder as ZIP root and identical `SKILL.md` content.
- Registry `mode=native` platforms (Antigravity, Codex, Freebuff Desktop) require no export because `.agents/skills/` is their documented project path; other Native-status platforms in the matrix also read `.agents/skills/` per their documentation.

Static checks prove file layout and export integrity only. They do not prove that a product discovers, activates, or loads the Skills.

## Freebuff Desktop Notes

- Phase 2 (2026-12-20): the session's available-skill list was built before `.agents/skills/` existed, so it did not show the NaaB Skills.
- Follow-up (2026-12-27): the session's available-skills catalog listed all nine `naab-*` Skills. Loading `naab-security` by name returned the canonical `SKILL.md` and reported base directory `.agents/skills/naab-security/`; reference files resolved from that directory.
- Still untested: implicit activation from an unnamed prompt, `/naab-security` command behavior, and single-file upload.

## How to Run Runtime Tests

For each installed platform:

1. Confirm the product version.
2. Install natively or export, then open a fresh session in this project.
3. Send a positive prompt from `tests/behavior/scenarios/<skill>.md` without naming the Skill.
4. Record discovery, activation, `SKILL.md` loading, reference access (ask a question that needs a reference), and relative path behavior.
5. Repeat with a negative prompt to check over-activation.
6. For manual upload (Freebuff, Claude.ai, ChatGPT), record the upload result and whether references remain accessible.
7. Replace "Not Tested" here and update `docs/PLATFORM-COMPATIBILITY.md` only when evidence exists.

## Known Limitations

- No platform is fully runtime verified. Freebuff Desktop evidence covers discovery, explicit `SKILL.md` loading, and reference path resolution only. OpenCode evidence covers session-catalog discovery and workspace CLI checks only. Google Antigravity evidence covers native discovery (within context budget) and explicit `SKILL.md`/reference reads only. Muse evidence (2026-12-28) covers manual catalog discovery, explicit loading, description-based selection, negative-prompt restraint, on-demand reference reading, and an installed copy, but Muse does not natively discover repository Skills.
- Automatic implicit activation inside a product was not tested on any platform; the Muse unnamed-prompt checks measured description-based selection from a manually supplied catalog.
- Reference loading behavior may differ by platform (some load files via tools, some may not expose files after single-file upload).
- Claude.ai upload description-length guidance differs between the Help Center (200 characters) and the Agent Skills specification (1,024). Not tested on the platform.
- Codex CLI behavior in versions before 0.176.0 shows descriptions in the initial skill list; not tested.
