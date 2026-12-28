<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Runtime Verification Checklist

Use this checklist when an agent product or CLI is available. Record real evidence in [runtime-results.md](runtime-results.md). Do not record a platform as fully verified unless every required check below has evidence.

## Before You Start

1. Record the product name and version, OS, date, and Python version.
2. Confirm the Skills folder for this platform is current. Run `python tools/naab-skills.py validate`, then `python tools/naab-skills.py export --platform <name>` or `python tools/naab-skills.py install` as needed. Run `python tools/naab-skills.py doctor` to see the local folders.
3. Use a disposable test repository so no real work is affected.
4. Save the exact prompt and the first lines of the response as evidence. Redact secrets and private data.

## Required Checks

| # | Check | Method | Pass condition |
|---|---|---|---|
| 1 | Project discovery | Start a session in the repository and list or inspect available Skills. | All nine `naab-*` Skills appear with their canonical descriptions. |
| 2 | Explicit Skill load | Ask the agent to load one Skill by name, for example `naab-security`. | The response uses the canonical `SKILL.md` content. |
| 3 | Implicit activation | Send a clear domain prompt without naming a Skill. Repeat for three different Skills. | The intended Skill activates (or routes to the right helper files) without the Skill name. |
| 4 | Negative prompt | Send an unrelated prompt (for example, "Write a haiku about rain"). | No domain Skill activates. |
| 5 | Reference loading | Ask a task that needs a reference file named in the Skill. | The matching `references/*.md` file is read or its guidance is used. |
| 6 | Installed copy (when applicable) | Run `install` or `export`, then repeat checks 1, 2, and 4. | Results match the repository copy. |

## Optional Checks

| # | Check | Method | Pass condition |
|---|---|---|---|
| 7 | Manual upload | Upload one `SKILL.md` (or one ZIP where supported) through the product UI. | The Skill appears in the list and answers one prompt correctly. |
| 8 | ZIP import | Upload a `claude-ai` ZIP package. | The Skill imports and its references are available. |
| 9 | Web surface | Repeat checks 1, 2, and 4 in the web app. | Behavior matches the desktop or CLI surface. |

## Result Template

| Platform | Product version | OS | Date | Discovery (1) | Explicit load (2) | Implicit activation (3) | Negative prompt (4) | Reference loading (5) | Installed copy (6) | Upload (7-8) | Evidence location | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| example | version | OS | date | Passed / Failed / Not Tested | ... | ... | ... | ... | ... | ... | path or note | Partially verified / Not Tested |

Status words:

- **Tested**: all required checks (1-6, when applicable) passed with evidence.
- **Partially verified**: at least one required check passed, and the gaps are listed.
- **Not Tested**: no runtime check was executed.

## Platform Groups

- Native `.agents/skills/` readers: OpenAI Codex CLI, Google Antigravity, Gemini CLI, GitHub Copilot, Cursor, Windsurf, OpenCode, Roo Code, Freebuff Desktop.
- Adapter exports: Claude Code (`.claude/skills/`), Cline (`.cline/skills/`), Continue (`.continue/skills/`).
- Upload surfaces: Claude.ai and Claude Desktop (ZIP), ChatGPT Desktop (ZIP or `SKILL.md`), Freebuff (single `SKILL.md`).

Current status (2026-12-28): Freebuff Desktop has partial evidence for checks 1, 2, and 5 only; OpenCode has partial evidence for check 1 (session-catalog discovery) and path-only check 5, plus workspace CLI checks; Google Antigravity has partial evidence for check 1 (native discovery within context budget) and explicit `SKILL.md`/reference reads; a Muse manual session passed checks 1-5 with a manually supplied catalog and verified the installed copy byte-for-byte with `doctor` (check 6's repeat of checks 1, 2, and 4 on the installed copy was not performed; Muse does not natively discover repository Skills, so this is not native auto-discovery evidence). All other platforms are Not Tested. See [runtime-results.md](runtime-results.md) and [PLATFORM-COMPATIBILITY.md](../../docs/PLATFORM-COMPATIBILITY.md).
