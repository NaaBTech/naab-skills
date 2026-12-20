<!-- SPDX-FileCopyrightText: 2026 NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Runtime Compatibility Test Record

Date: 2026-12-20. Phase 2 validation.

## Result Summary

**No agent platform runtime tests were performed. No platform is marked Tested.**

Reason: the validation machine had no agent runtimes installed (see environment inventory). Static export and packaging checks passed, but those do not prove discovery, activation, or reference loading in any product.

## Environment Inventory (Actual)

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

## Platform Test Record

| Platform | Product version | OS | Discovery | Activation | Reference loading | Upload / import | Status |
|---|---|---|---|---|---|---|---|
| Google Antigravity | Not tested | — | Blocked: CLI not installed | Blocked | Blocked | — | Not Tested |
| OpenCode | Not tested | — | Blocked: CLI not installed | Blocked | Blocked | — | Not Tested |
| Freebuff Desktop | This session (version not shown) | Windows | Static only: `.agents/skills/` contains 9 valid Skills | Not Tested: the session skill list was captured before the Skills existed and did not include them | Not Tested | Not performed | Partially Passed (location only) |
| Freebuff manual upload | — | — | — | — | — | Not performed | Not Tested |
| Claude Code | Not tested | — | Blocked: CLI not installed; export to `.claude/skills/` verified statically | Blocked | Blocked | — | Not Tested |
| Claude.ai / Claude Desktop | Not tested | — | Import flow only | — | — | ZIP structure verified statically; upload not performed | Not Tested |
| OpenAI Codex CLI | Not tested | — | Blocked: CLI not installed | Blocked | Blocked | — | Not Tested |
| ChatGPT Desktop | Not tested | — | Upload flow only | — | — | Not performed; account eligibility and plan not checked | Not Tested (Blocked by account/UI access) |
| Cursor | Not tested | — | Blocked: CLI not installed | Blocked | Blocked | — | Not Tested |
| Gemini CLI | Not tested | — | Blocked: CLI not installed | Blocked | Blocked | — | Not Tested |
| GitHub Copilot | Not tested | — | Copilot runtime not installed; `gh` 2.106.0 is available | Blocked | Blocked | — | Not Tested |
| Windsurf / Devin | Not tested | — | App not available in this session | Blocked | Blocked | — | Not Tested |
| Cline | Not tested | — | Blocked: not installed; export to `.cline/skills/` verified statically | Blocked | Blocked | — | Not Tested |
| Roo Code | Not tested | — | Blocked: not installed | Blocked | Blocked | — | Not Tested |
| Continue | Not tested | — | Blocked: CLI not installed; export to `.continue/skills/` verified statically | Blocked | Blocked | — | Not Tested |

## What Was Verified (Static, Not Runtime)

- All 9 canonical Skills exist at `.agents/skills/<name>/SKILL.md` and pass validation.
- All 39 references exist at relative paths and resolve from their parent Skill folder (`tests/validation/check_references.py` passed).
- Export to `.opencode/skills/`, `.cursor/skills/`, `.claude/skills/`, `.github/skills/`, `.gemini/skills/`, `.cline/skills/`, `.roo/skills/`, `.devin/skills/`, and `.continue/skills/` produced byte-identical copies.
- `claude-ai` packaging produced 9 ZIPs with the Skill folder as ZIP root and identical `SKILL.md` content.
- Native platforms (Antigravity, Codex, Freebuff Desktop) require no export because `.agents/skills/` is their documented project path.

Static checks prove file layout and export integrity only. They do not prove that a product discovers, activates, or loads the Skills.

## Freebuff Desktop Note

This session runs in Freebuff Desktop on the project workspace. The `.agents/skills/` directory was created during the session. The available-skill list for this session was built before those files existed, so it does not show the NaaB Skills. A fresh session was not available for testing, and manual upload was not performed. The user can check this later by starting a new conversation in this workspace and looking for the Skills or invoking `/naab-security`.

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

- No platform is runtime verified.
- Reference loading behavior may differ by platform (some load files via tools, some may not expose files after single-file upload).
- Claude.ai upload description-length guidance differs between the Help Center (200 characters) and the Agent Skills specification (1,024). Not tested on the platform.
- Codex CLI behavior in versions before 0.176.0 shows descriptions in the initial skill list; not tested.
